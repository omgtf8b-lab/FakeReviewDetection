"""Read an explicitly approved completed provider export; never trigger collection."""
from dataclasses import dataclass,field
import hashlib,json,re
import httpx
from services.marketplaces import product_identity,CollectionError

@dataclass
class BrightDataSnapshotProvider:
    product_url:str
    snapshot_id:str
    token:str=field(repr=False)
    # Exact column names from the account's actual export, not assumed schemas.
    columns:dict=field(default_factory=dict)
    transport:object=field(default=None,repr=False)

    def fetch_reviews(self,product_id,limit):
        identity=product_identity(self.product_url)
        if identity['product_id']!=product_id or not 1<=limit<=200:
            raise CollectionError('authorization_out_of_scope','Sản phẩm/giới hạn ngoài phạm vi đã cho phép.')
        if not self.token or not re.fullmatch(r'[A-Za-z0-9_-]{1,160}',self.snapshot_id):
            raise CollectionError('provider_not_configured','Thiếu cấu hình snapshot provider đã cấp quyền.')
        if not {'product_url','text','source_review_id'}<=self.columns.keys():
            raise CollectionError('provider_schema_unverified','Cần đối chiếu tên cột trên bản xuất thật trước khi đọc.')
        try:
            with httpx.Client(transport=self.transport,timeout=30,follow_redirects=False,trust_env=False) as client:
                with client.stream('GET','https://api.brightdata.com/datasets/v3/snapshot/'+self.snapshot_id,
                    params={'format':'json'},headers={'Authorization':'Bearer '+self.token}) as response:
                    if response.status_code!=200:
                        raise CollectionError('provider_unavailable','Provider chưa trả snapshot hoàn tất; không tạo dữ liệu thay thế.')
                    chunks=[];size=0
                    for chunk in response.iter_bytes():
                        size+=len(chunk)
                        if size>16_000_000:raise CollectionError('provider_response_limit','Bản xuất vượt 16 MB; yêu cầu batch nhỏ hơn.')
                        chunks.append(chunk)
            raw=b''.join(chunks);values=json.loads(raw)
        except (httpx.HTTPError,ValueError):
            raise CollectionError('provider_invalid_response','Chưa đọc được bản xuất provider hợp lệ.') from None
        if not isinstance(values,list):raise CollectionError('provider_invalid_response','Provider cần trả danh sách review.')
        reviews=[];seen=set()
        for value in values:
            if not isinstance(value,dict):raise CollectionError('provider_invalid_response','Bản ghi provider không hợp lệ.')
            get=lambda key:value.get(self.columns.get(key))
            try:observed=product_identity(get('product_url'))
            except Exception:raise CollectionError('provider_product_unverified','Thiếu URL sản phẩm trong bản ghi provider.') from None
            if observed!=identity:raise CollectionError('provider_product_mismatch','Không gộp review khác sản phẩm từ provider.')
            source_id=get('source_review_id')
            if source_id is not None:
                if isinstance(source_id,bool) or not isinstance(source_id,(str,int)):raise CollectionError('provider_invalid_response','ID nguồn không hợp lệ.')
                source_id=str(source_id).strip() or None
            if source_id is not None and source_id in seen:continue
            if source_id is not None:seen.add(source_id)
            rating=get('rating')
            if rating is not None and (isinstance(rating,bool) or not isinstance(rating,(int,float)) or not 1<=rating<=5):
                raise CollectionError('provider_invalid_response','Số sao không hợp lệ; không suy đoán rating.')
            body=get('text')
            if not isinstance(body,str):raise CollectionError('provider_invalid_response','Nội dung review phải là văn bản.')
            reviews.append({'source_review_id':source_id,'text':body,'rating':rating,
                'created_at':get('created_at'),'author_id':None,'images':[],'videos':[]})
        return {'reviews':reviews[:limit],'provider_metadata':{'provider':'brightdata',
            'export_sha256':hashlib.sha256(raw).hexdigest(),'snapshot_id':self.snapshot_id,
            'input_records':len(values),'selected_records':min(len(reviews),limit),
            'collection_triggered_by_app':False,'schema_verified_by_configuration':True}}


def collect_snapshot_to_database(db,user_id,url,grant,provider,limit=200):
    """Use the existing scope gate and persist-first pipeline; caller must authorize DB writes."""
    from services.authorized_reviews import collect_authorized
    from services.crawl_pipeline import crawl_to_database,analyze_from_database
    def approved_export(product_url,requested):
        return collect_authorized(product_url,requested,user_id,grant,provider)
    snapshot=crawl_to_database(db,user_id,url,limit,collector=approved_export)
    return analyze_from_database(db,snapshot.id,user_id,False)
