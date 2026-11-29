import json
import hashlib
from datetime import datetime,timedelta,timezone
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,BackgroundTasks,UploadFile,File,Form,Request,Query
from pydantic import BaseModel,Field,ConfigDict,field_validator,ValidationError,model_validator
from sqlalchemy.orm import Session
from database import get_db,SessionLocal
from auth import get_current_user,require_roles
import extended_models as ex
from services.marketplaces import identify_url,CollectionError
from services.collection_strategy import collect_bounded as collect
from services.link_analysis import analyze
from services.purchase_support import DEFAULT_POLICY
from services.upload_analysis import analyze_files,InvalidMedia
from services.review_repository import save_collection,load_collection
from services.crawl_pipeline import crawl_to_database,analyze_from_database
from services.browser_diagnostics import public_collection

router=APIRouter(prefix='/api/product-links',tags=['Kiểm tra sản phẩm từ link và media'])


class PurchasePolicy(BaseModel):
    model_config=ConfigDict(extra='forbid')
    min_reviews:int=Field(default=30,ge=1,le=20000)
    min_joint_ratio:float=Field(default=.5,ge=0,le=1)
    min_coverage:float=Field(default=DEFAULT_POLICY['min_coverage'],ge=0,le=1)
    max_missing_id_ratio:float=Field(default=.2,ge=0,le=1)
    require_source_ids:bool=False
    consider_score:float=Field(default=60,ge=0,le=100)
    caution_below:float=Field(default=40,ge=0,le=100)
    require_reported_total:bool=True
    max_suspicious_percent:float=Field(default=40,ge=0,le=100)

    @model_validator(mode='after')
    def ordered_thresholds(self):
        if self.caution_below>self.consider_score:raise ValueError('caution_below must not exceed consider_score')
        return self


class LinkInput(BaseModel):
    url:str=Field(min_length=10,max_length=2000)
    limit:int=Field(default=1000,ge=1,le=20000)
    analysis_mode:Literal['first_1000','all']='first_1000'
    reference_threshold:float=Field(default=50,ge=0,le=100)
    purchase_policy:PurchasePolicy=Field(default_factory=PurchasePolicy)
    inspect_images:bool=False
    collection_mode:Literal['auto','browser','http']='auto'


class ReaderCaptureProgress(BaseModel):
    model_config=ConfigDict(extra='forbid')
    read_method:Literal['visible_dom','embedded_jsonld']|None=None
    capture_no:int=Field(ge=1,le=1000000)
    context:str=Field(pattern=r'^view-\d{1,6}$')
    captured_at:datetime
    visible_reviews:int=Field(ge=0,le=200)
    added:int=Field(ge=0,le=200)
    duplicate_source_ids:int=Field(ge=0,le=200)
    same_view_matches:int=Field(ge=0,le=200)
    stored_in_batch:int=Field(ge=0,le=20000)
    unsaved_due_to_limit:int=Field(ge=0,le=200)
    stop_reason:Literal['batch_limit','no_new_records','waiting_for_user_navigation','user_stopped','target_reached']


class ReaderProgress(BaseModel):
    view_basis:Literal['user_declared','source_id_set_change','content_only_context_uncertain']|None=None
    model_config=ConfigDict(extra='forbid')
    capture_log_omitted:int=Field(default=0,ge=0,le=1000000)
    unprocessed_visible_candidates:int=Field(default=0,ge=0,le=1000000)
    latest_read_method:Literal['visible_dom','embedded_jsonld']|None=None
    captures:int=Field(ge=1,le=1000000)
    declared_views:int=Field(ge=0,le=20000)
    latest_visible_reviews:int=Field(ge=0,le=200)
    usable_for_rules:int|None=Field(default=None,ge=0,le=20000)
    rating_records:int|None=Field(default=None,ge=0,le=20000)
    latest_visible_candidates:int|None=Field(default=None,ge=0,le=1000000)
    latest_new_reviews:int=Field(ge=0,le=200)
    latest_duplicate_source_ids:int=Field(ge=0,le=200)
    latest_same_view_matches:int=Field(ge=0,le=200)
    stored_in_batch:int=Field(ge=0,le=20000)
    unsaved_due_to_limit:int=Field(ge=0,le=200)
    stop_reason:Literal['batch_limit','no_new_records','waiting_for_user_navigation','user_stopped','target_reached']
    capture_log:list[ReaderCaptureProgress]=Field(default_factory=list,max_length=128)


class SourceReview(BaseModel):
    model_config=ConfigDict(extra='forbid')
    reader_batch_id:str|None=Field(default=None,pattern=r'^[A-Za-z0-9_-]{1,80}$')
    reader_record_key:str|None=Field(default=None,pattern=r'^record-\d{1,8}$')
    capture_context:str|None=Field(default=None,pattern=r'^view-\d{1,6}$')
    id:str|None=Field(default=None,max_length=150,min_length=1)
    source_review_id:str|None=Field(default=None,max_length=5000,min_length=1)
    text:str=Field(default='',max_length=5000)
    author_id:str|None=Field(default=None,max_length=150)
    rating:float|None=Field(default=None,ge=1,le=5)
    created_at:str|None=Field(default=None,max_length=100)
    images:list[str]=Field(default_factory=list,max_length=10)
    videos:list[str]=Field(default_factory=list,max_length=3)
    language:Literal['en','vi','unknown']='unknown'

    @field_validator('rating',mode='before')
    @classmethod
    def rating_is_number_not_boolean(cls,value):
        if isinstance(value,bool):raise ValueError('rating must be a number between 1 and 5, not a boolean')
        return value

    @field_validator('created_at',mode='before')
    @classmethod
    def timestamp_text(cls,value):
        return str(value) if isinstance(value,(int,float)) else value

    @field_validator('images','videos')
    @classmethod
    def valid_media(cls,values):
        from urllib.parse import urlsplit
        if any(len(v)>2000 or urlsplit(v).scheme!='https' or not urlsplit(v).hostname for v in values):
            raise ValueError('Media cần URL HTTPS hợp lệ')
        return values


class ReviewImport(LinkInput):
    reader_version:str|None=Field(default=None,max_length=20,pattern=r'^\d+\.\d+\.\d+$')
    reader_progress:ReaderProgress|None=None
    data_kind:Literal['user_supplied_unverified','synthetic']='user_supplied_unverified'
    reviews:list[SourceReview]=Field(min_length=1,max_length=20000)
    reported_total:int|None=Field(default=None,ge=0)
    product_name:str=Field(default='',max_length=300)
    input_method:Literal['file','form','browser','csv']='file'
    captured_at:datetime | None=None

    @field_validator('reported_total',mode='before')
    @classmethod
    def total_is_integer_not_boolean(cls,value):
        if isinstance(value,bool):raise ValueError('reported_total must be an integer, not a boolean')
        return value


class BatchImport(BaseModel):
    batches:list[ReviewImport]=Field(min_length=1,max_length=100)
    base_snapshot_id:int|None=Field(default=None,ge=1)
    analysis_mode:Literal['first_1000','all']='first_1000'
    reference_threshold:float=Field(default=50,ge=0,le=100)
    purchase_policy:PurchasePolicy=Field(default_factory=PurchasePolicy)

    @model_validator(mode='after')
    def bounded_batch_request(self):
        if sum(len(b.reviews) for b in self.batches)>20000:
            raise ValueError('Import at most 20000 records per request; append further batches separately')
        return self


def validated_url(value):
    try:return identify_url(value)
    except CollectionError as exc:raise HTTPException(422,exc.message) from exc


def output(row):
    created=row.created_at
    if created and created.tzinfo is None:created=created.replace(tzinfo=timezone.utc)
    result=public_collection(json.loads(row.result)) if row.result else None
    checkpoint=result if row.status in ('queued','running') and result and result.get('_job_checkpoint') else None
    return {'id':row.id,'url':row.url,'platform':row.platform,'status':row.status,
        'created_at':created,'result':None if checkpoint else result,
        'reader_sync':result.get('reader_sync') if isinstance(result,dict) else None,
        'progress':{'stage':checkpoint.get('stage','source_saved'),'snapshot_id':checkpoint['snapshot_id'],
            'review_count':checkpoint.get('review_count'),'page_batches':checkpoint.get('page_batches')} if checkpoint else None}



def expire_stalled(db,user_id):
    # Allow the bounded 300s collector plus analysis; preserve already committed evidence.
    cutoff=datetime.now(timezone.utc)-timedelta(minutes=10)
    for row in db.query(ex.ProductLinkAnalysis).filter(ex.ProductLinkAnalysis.user_id==user_id,
        ex.ProductLinkAnalysis.status.in_(['queued','running']),ex.ProductLinkAnalysis.created_at<cutoff).all():
        message={'message':'Yêu cầu đã quá thời gian xử lý hoặc server đã khởi động lại. Chưa có kết luận về sản phẩm.'}
        try:checkpoint=json.loads(row.result) if row.result else {}
        except (ValueError,TypeError):checkpoint={}
        sid=checkpoint.get('snapshot_id')
        if type(sid) is int and db.query(ex.CollectionSnapshot).filter_by(id=sid,user_id=user_id).first():
            message.update(snapshot_id=sid,message='Dữ liệu đã lưu trước khi tác vụ gián đoạn; có thể phân tích lại bản lưu mà không thu thập lại.')
        row.status='failed';row.result=json.dumps(message,ensure_ascii=False)
    db.commit()


def reserve(db,user,url,platform):
    expire_stalled(db,user.id)
    pending=db.query(ex.ProductLinkAnalysis).filter(ex.ProductLinkAnalysis.user_id==user.id,
        ex.ProductLinkAnalysis.status.in_(['queued','running']),
        ex.ProductLinkAnalysis.created_at>=datetime.now(timezone.utc)-timedelta(minutes=10)).count()
    if pending>=3:raise HTTPException(429,'Bạn đã có ba yêu cầu đang chạy. Vui lòng đợi kết quả.')
    row=ex.ProductLinkAnalysis(user_id=user.id,url=url,platform=platform,status='queued')
    db.add(row);db.commit();db.refresh(row);return row


def run_job(jid,payload,imported=None,snapshot_id=None):
    with SessionLocal() as db:
        row=db.get(ex.ProductLinkAnalysis,jid)
        if not row:return
        try:reader_sync_stats=json.loads(row.result or '{}').get('reader_sync')
        except (ValueError,TypeError):reader_sync_stats=None
        row.status='running';db.commit()
        snapshot=None
        saved_snapshot_id=None
        try:
            mode='live'
            if snapshot_id is not None:
                snapshot,data=load_collection(db,snapshot_id,row.user_id);mode='snapshot'
                saved_snapshot_id=snapshot.id
            else:
                if imported is not None:
                    mode='user_input';snapshot=save_collection(db,row.user_id,imported);db.commit()
                else:
                    def stage_checkpoint(stored):
                        # Same transaction as the page/manifest; never commit here.
                        db.refresh(row)
                        if row.status!='running':raise ValueError('Job is no longer active')
                        meta=json.loads(stored.payload)
                        row.result=json.dumps({'_job_checkpoint':True,'snapshot_id':stored.id,'stage':'page_saved',
                            'review_count':meta.get('materialized_review_count',len(meta.get('reviews',[]))),
                            'page_batches':len(meta.get('page_snapshots',[]))})
                    def page_saved(stored):
                        nonlocal saved_snapshot_id
                        saved_snapshot_id=stored.id
                    def scoped_collector(url,limit,mode='auto',on_batch=None):
                        import inspect
                        def with_policy(data):
                            return {**data,'analysis_mode':payload.analysis_mode,
                                'reference_threshold':payload.reference_threshold,
                                'purchase_policy':payload.purchase_policy.model_dump()}
                        # A worker may fail before returning final metadata: every
                        # committed page must already carry the user's policy.
                        def save_batch(data):return on_batch(with_policy(data))
                        kwargs={'on_batch':save_batch} if on_batch and 'on_batch' in inspect.signature(collect).parameters else {}
                        data=collect(url,limit,**kwargs) if mode=='auto' else collect(url,limit,mode=mode,**kwargs)
                        return with_policy(data)
                    snapshot=crawl_to_database(db,row.user_id,payload.url,payload.limit,payload.collection_mode,collector=scoped_collector,on_saved=page_saved,before_commit=stage_checkpoint)
                saved_snapshot_id=snapshot.id
            db.refresh(row)
            if row.status!='running':return
            row.result=json.dumps({'_job_checkpoint':True,'snapshot_id':snapshot.id,'stage':'source_saved','reader_sync':reader_sync_stats})
            db.commit()
            ingestion=getattr(snapshot,'_live_ingestion',None)
            snapshot,result=analyze_from_database(db,snapshot.id,row.user_id,False,analyzer=analyze)
            if ingestion is not None:result['ingestion']=ingestion
            if reader_sync_stats:result['reader_sync']=reader_sync_stats
            db.refresh(row)
            if row.status!='running':return
            captured=snapshot.created_at
            if captured and captured.tzinfo is None:captured=captured.replace(tzinfo=timezone.utc)
            result['provenance']={'mode':mode,'snapshot_id':snapshot.id,'sha256':snapshot.sha256,
                'captured_at':captured.isoformat() if captured else None,'original_source':snapshot.source,
                'source_category':result.get('source_category','legacy_unknown'),
                'fresh_collection_this_run':mode=='live',
                'snapshot_reused':bool(ingestion and ingestion.get('snapshot_reused')),
                'collector_version':'collection-1.2',
                'checksum_basis':'page_manifest_and_verified_leaf_hashes' if result.get('storage_schema')=='review-page-manifest-v1' else 'snapshot_payload'}
            row.result=json.dumps(result,ensure_ascii=False);row.status='completed'
        except Exception:
            db.rollback()
            row=db.get(ex.ProductLinkAnalysis,jid)
            if row is None:return
            # commit() may have succeeded before refresh/on_saved failed. The
            # reloaded job checkpoint is authoritative, not the in-memory ack.
            try:checkpoint=json.loads(row.result) if row.result else {}
            except (ValueError,TypeError):checkpoint={}
            if isinstance(checkpoint,dict) and checkpoint.get('_job_checkpoint') is True:
                durable_id=checkpoint.get('snapshot_id')
                if type(durable_id) is int:
                    saved_snapshot_id=durable_id
            message={'message':'Phân tích chưa hoàn tất. Vui lòng thử lại; chưa có kết luận về sản phẩm.'}
            if reader_sync_stats:message['reader_sync']=reader_sync_stats
            if saved_snapshot_id is not None:
                stored=db.query(ex.CollectionSnapshot).filter_by(id=saved_snapshot_id,user_id=row.user_id).first()
                if stored:
                    message.update({'message':'Dữ liệu nguồn đã lưu vào database, nhưng bước phân tích chưa hoàn tất. Có thể phân tích lại bản lưu mà không cào lần nữa.',
                        'snapshot_id':stored.id})
                    try:
                        _,evidence=load_collection(db,stored.id,row.user_id)
                        message['stored_review_count']=len(evidence.get('reviews',[]))
                        safe=public_collection(evidence)
                        for key in ('diagnostics','attempts'):
                            if key in safe:message[key]=safe[key]
                    except (LookupError,ValueError,TypeError,KeyError):pass
            row.status='failed';row.result=json.dumps(message,ensure_ascii=False)
        db.commit()


@router.post('',status_code=202)
def submit(body:LinkInput,tasks:BackgroundTasks,db:Session=Depends(get_db),user=Depends(get_current_user)):
    platform,url=validated_url(body.url);body.url=url
    row=reserve(db,user,url,platform);tasks.add_task(run_job,row.id,body)
    return output(row)


@router.post('/import',status_code=202)
def import_reviews(body:ReviewImport,tasks:BackgroundTasks,db:Session=Depends(get_db),user=Depends(get_current_user)):
    platform,url=validated_url(body.url);body.url=url
    row=reserve(db,user,url,platform)
    imported={'platform':platform,'url':url,'product':{'name':body.product_name},
        'reader_version':body.reader_version,'reviews':[r.model_dump(exclude_unset=True) for r in body.reviews],'reported_total':body.reported_total,'data_kind':body.data_kind,
        'analysis_mode':body.analysis_mode,'reference_threshold':body.reference_threshold,'purchase_policy':body.purchase_policy.model_dump(),
        'source':'browser_page_import' if body.input_method=='browser' else 'user_written_review' if body.input_method=='form' else 'user_supplied_csv_import' if body.input_method=='csv' else 'user_supplied_review_import',
        'collection_status':'imported','collection_message':'Review do người dùng nhập để phân tích/kiểm thử; không phải dữ liệu vừa thu thập từ sàn.','limit':len(body.reviews)}
    if body.reader_progress:imported['reader_progress']=body.reader_progress.model_dump(mode='json')
    if body.input_method=='browser':
        imported['collection_message']='Bản thu thập từ trang trình duyệt do người dùng cung cấp; chỉ gồm review đã tải. Server chưa xác minh độc lập nguồn hoặc tính thật/giả.'
        imported['client_captured_at']=body.captured_at.isoformat() if body.captured_at else None
    if body.input_method=='form':
        for review in imported['reviews']:
            review['author_id']=str(user.id)
            review['source_review_id']=None
    tasks.add_task(run_job,row.id,body,imported)
    return output(row)


@router.post('/import-batches',status_code=202)
def import_batches(body:BatchImport,tasks:BackgroundTasks,db:Session=Depends(get_db),user=Depends(get_current_user)):
    from services.review_batches import merge_batches
    base=None
    if body.base_snapshot_id is not None:
        try:_,base=load_collection(db,body.base_snapshot_id,user.id)
        except LookupError:raise HTTPException(404,'Không tìm thấy bản lưu của bạn.') from None
        except ValueError:raise HTTPException(409,'Checksum bản lưu không hợp lệ.') from None
    batches=[]
    for batch in body.batches:
        platform,url=validated_url(batch.url)
        source='browser_page_import' if batch.input_method=='browser' else 'user_supplied_csv_import' if batch.input_method=='csv' else 'user_supplied_review_import'
        batches.append({'platform':platform,'url':url,'product':{'name':batch.product_name},
            'reviews':[r.model_dump(exclude_unset=True) for r in batch.reviews],
            'source':source,'reader_version':batch.reader_version,'reported_total':batch.reported_total,'data_kind':batch.data_kind,
            'reader_progress':batch.reader_progress.model_dump(mode='json') if batch.reader_progress else None,
            'client_captured_at':batch.captured_at.isoformat() if batch.captured_at else None})
    try:
        # Validate product identity before storing any new batch.
        merge_batches(batches,base,body.analysis_mode,body.reference_threshold)
        for batch in batches:
            stored=save_collection(db,user.id,batch);batch['batch_snapshot_id']=stored.id
        data=merge_batches(batches,base,body.analysis_mode,body.reference_threshold)
    except ValueError:
        db.rollback();raise HTTPException(422,'Các batch phải cùng sản phẩm và dữ liệu hợp lệ.') from None
    data['purchase_policy']=body.purchase_policy.model_dump()
    payload=LinkInput(url=data['url'],analysis_mode=body.analysis_mode,reference_threshold=body.reference_threshold,purchase_policy=body.purchase_policy)
    row=reserve(db,user,data['url'],data['platform'])
    tasks.add_task(run_job,row.id,payload,data)
    return output(row)


@router.post('/import-csv',status_code=202)
async def import_csv(tasks:BackgroundTasks,url:str=Form(...),file:UploadFile=File(...),
                     analysis_mode:Literal['first_1000','all']=Form('first_1000'),reference_threshold:float=Form(50),
                     db:Session=Depends(get_db),user=Depends(get_current_user)):
    from services.review_csv import parse_review_csv
    raw=await file.read(2_000_001)
    try:body=ReviewImport(url=url,reviews=parse_review_csv(raw),input_method='csv',analysis_mode=analysis_mode,reference_threshold=reference_threshold)
    except (ValueError,ValidationError):
        raise HTTPException(422,'CSV không hợp lệ: dùng mẫu UTF-8, 1–20000 review, cột text, rating 1–5 và media dạng mảng URL HTTPS.') from None
    return import_reviews(body,tasks,db,user)


@router.post('/import-csv-batches',status_code=202)
async def import_csv_batches(tasks:BackgroundTasks,url:str=Form(...),files:list[UploadFile]=File(...),
        analysis_mode:Literal['first_1000','all']=Form('first_1000'),reference_threshold:float=Form(50),
        base_snapshot_id:int|None=Form(None),db:Session=Depends(get_db),user=Depends(get_current_user)):
    from services.review_csv import parse_review_csv
    if not 1<=len(files)<=100:raise HTTPException(422,'Chọn 1–100 CSV mỗi lần.')
    batches=[];total_bytes=0
    try:
        for file in files:
            raw=await file.read(2_000_001);total_bytes+=len(raw)
            if total_bytes>16_000_000:raise ValueError('Batch request exceeds size limit')
            batches.append(ReviewImport(url=url,reviews=parse_review_csv(raw),input_method='csv'))
        body=BatchImport(batches=batches,analysis_mode=analysis_mode,reference_threshold=reference_threshold,base_snapshot_id=base_snapshot_id)
    except (ValueError,ValidationError):raise HTTPException(422,'CSV batch không hợp lệ hoặc vượt giới hạn 16 MB/20000 bản ghi mỗi lần.') from None
    return import_batches(body,tasks,db,user)


@router.get('/capabilities')
def input_capabilities(user=Depends(get_current_user)):
    from services.authorized_reviews import capabilities
    return {**capabilities(),'reader_sync':{'protocol':'reader-db-v1','requires_consent':True,'persists_before_analysis':True},'url_jobs':True}


@router.post('/media')
async def upload_media(request:Request,files:list[UploadFile]=File(...),db:Session=Depends(get_db),user=Depends(get_current_user)):
    if len(files)>6:raise HTTPException(413,'Mỗi lần tối đa 6 tệp.')
    received=[];total=0
    try:
        for file in files:
            body=bytearray()
            while chunk:=await file.read(65536):
                body.extend(chunk);total+=len(chunk)
                if len(body)>40_000_000 or total>60_000_000:
                    raise HTTPException(413,'Mỗi tệp tối đa 40 MB, tổng tối đa 60 MB.')
            if not body:raise HTTPException(422,'Có tệp rỗng trong lần gửi.')
            received.append((file.filename or 'media',bytes(body)))
        # CPU decoding runs outside the async event loop.
        from starlette.concurrency import run_in_threadpool
        result=await run_in_threadpool(analyze_files,received)
    except InvalidMedia as exc:
        raise HTTPException(422,str(exc)) from exc
    finally:
        for file in files:await file.close()
    row=ex.ProductLinkAnalysis(user_id=user.id,url='',platform='upload',status='completed',result=json.dumps(result,ensure_ascii=False))
    db.add(row);db.commit();db.refresh(row);return output(row)


@router.get('')
def history(db:Session=Depends(get_db),user=Depends(get_current_user)):
    expire_stalled(db,user.id)
    return [output(x) for x in db.query(ex.ProductLinkAnalysis).filter_by(user_id=user.id).order_by(ex.ProductLinkAnalysis.id.desc()).limit(30)]


@router.get('/snapshots/{sid}')
def snapshot_data(sid:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
    row,data=owned_collection(db,sid,user.id)
    safe=public_collection(data)
    # sha256 remains the verified immutable source digest, including for old rows.
    # The export view may redact historical diagnostics without mutating storage.
    public_digest=hashlib.sha256(json.dumps(safe,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return {'snapshot_id':row.id,'source':row.source,'sha256':row.sha256,'dataset_sha256':public_digest,
        'captured_at':(row.created_at if row.created_at.tzinfo else row.created_at.replace(tzinfo=timezone.utc)).isoformat() if row.created_at else None,
        'checksum_basis':'page_manifest_and_verified_leaf_hashes' if data.get('storage_schema')=='review-page-manifest-v1' else 'snapshot_payload','dataset':safe}


def owned_collection(db,sid,user_id):
    try:return load_collection(db,sid,user_id)
    except LookupError:raise HTTPException(404,'Không tìm thấy bản dữ liệu thuộc tài khoản của bạn.')
    except (ValueError,TypeError,KeyError):raise HTTPException(409,'Bản dữ liệu không vượt kiểm tra toàn vẹn.')


@router.get('/snapshots/{sid}/reviews')
def stored_reviews(sid:int,offset:int=Query(default=0,ge=0),limit:int=Query(default=50,ge=1,le=200),
                   db:Session=Depends(get_db),user=Depends(get_current_user)):
    snapshot,data=owned_collection(db,sid,user.id)
    return {'snapshot_id':snapshot.id,'source':snapshot.source,'total':len(data['reviews']),
        'offset':offset,'limit':limit,'reviews':data['reviews'][offset:offset+limit]}


@router.post('/snapshots/{sid}/analyze',status_code=202)
def replay(sid:int,tasks:BackgroundTasks,db:Session=Depends(get_db),user=Depends(get_current_user)):
    row,dataset=owned_collection(db,sid,user.id)
    if not dataset.get('reviews'):raise HTTPException(409,'Bản lưu này chưa có review; không thể tạo kết luận khi phân tích lại.')
    body=LinkInput(url=row.canonical_url)
    job=reserve(db,user,row.canonical_url,row.platform);tasks.add_task(run_job,job.id,body,None,row.id)
    return output(job)


@router.get('/admin/summary')
def admin_summary(db:Session=Depends(get_db),user=Depends(require_roles('admin','engineer'))):
    from collections import Counter
    platform=Counter();status=Counter();sources=Counter();modes=Counter();users=set();reviews=files=0
    for row in db.query(ex.ProductLinkAnalysis).yield_per(100):
        platform[row.platform]+=1;status[row.status]+=1;users.add(row.user_id)
        data=json.loads(row.result) if row.result else {}
        sources[data.get('source','pending')]+=1
        modes[data.get('provenance',{}).get('mode','upload' if row.platform=='upload' else 'previous_version')]+=1
        reviews+=data.get('summary',{}).get('observed_reviews',0)
        files+=data.get('summary',{}).get('observed_files',0)
    return {'total_checks':sum(platform.values()),'users_with_checks':len(users),'review_observations':reviews,'files_inspected':files,
        'platforms':dict(platform),'statuses':dict(status),'sources':dict(sources),'modes':dict(modes),
        'note':'Đây là số lượt xử lý, có thể gồm lần kiểm tra lại. Không phải số sản phẩm duy nhất hoặc accuracy thực địa.'}


@router.get('/{jid}')
def detail(jid:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
    expire_stalled(db,user.id)
    row=db.query(ex.ProductLinkAnalysis).filter_by(id=jid,user_id=user.id).first()
    if not row:raise HTTPException(404,'Không tìm thấy lần kiểm tra thuộc tài khoản của bạn.')
    return output(row)


@router.post('/reader/analyze')
def analyze_reader(body:ReviewImport,user=Depends(get_current_user)):
    # No Session dependency, reservation, storage, media fetch or marketplace call.
    platform,url=validated_url(body.url)
    from services.review_identity import prepare_collection
    data=prepare_collection({'url':url,'platform':platform,'source':'browser_page_import',
        'reviews':[r.model_dump(exclude_unset=True) for r in body.reviews],
        'reported_total':body.reported_total,'data_kind':body.data_kind,
        'analysis_mode':body.analysis_mode,'reference_threshold':body.reference_threshold,
        'purchase_policy':body.purchase_policy.model_dump(),
        'collection_status':'imported','reader_version':body.reader_version})
    result=analyze(data,False)
    result['provenance']={'mode':'reader_live_ephemeral','persisted':False,'original_source':'browser_page_import'}
    return result


class ReaderSyncInput(ReviewImport):
    consent_to_store:bool=False
    base_snapshot_id:int|None=Field(default=None,ge=1)

@router.post('/reader/sync',status_code=202)
def sync_reader(body:ReaderSyncInput,tasks:BackgroundTasks,db:Session=Depends(get_db),user=Depends(get_current_user)):
    if not body.consent_to_store:raise HTTPException(403,'Cần đồng ý lưu batch Reader trước khi đồng bộ.')
    if len(body.model_dump_json().encode('utf-8'))>16_000_000:raise HTTPException(413,'Batch Reader vượt giới hạn 16 MB.')
    platform,url=validated_url(body.url)
    data={'url':url,'platform':platform,'source':'browser_page_import',
        'reviews':[r.model_dump(exclude_unset=True) for r in body.reviews],
        'reported_total':body.reported_total,'data_kind':body.data_kind,
        'reader_version':body.reader_version,'reader_progress':body.reader_progress.model_dump(mode='json') if body.reader_progress else None,'client_captured_at':body.captured_at.isoformat() if body.captured_at else None,
        'analysis_mode':body.analysis_mode,'reference_threshold':body.reference_threshold,
        'purchase_policy':body.purchase_policy.model_dump()}
    from services.reader_sync import persist_reader_batch
    try:
        snapshot,stats=persist_reader_batch(db,user.id,data,body.base_snapshot_id)
        row=ex.ProductLinkAnalysis(user_id=user.id,url=url,platform=platform,status='queued',
            result=json.dumps({'_job_checkpoint':True,'snapshot_id':snapshot.id,'stage':'source_saved',
                               'review_count':stats['stored_reviews'],'reader_sync':stats}))
        db.add(row);db.flush();db.commit();db.refresh(row)
    except LookupError:
        db.rollback();raise HTTPException(404,'Không tìm thấy bản lưu của bạn.') from None
    except (ValueError,KeyError,TypeError):
        db.rollback();raise HTTPException(409,'Batch khác sản phẩm hoặc checksum không hợp lệ; dữ liệu cũ được giữ.') from None
    tasks.add_task(run_job,row.id,body,None,snapshot.id)
    return {**output(row),'reader_sync':stats}
