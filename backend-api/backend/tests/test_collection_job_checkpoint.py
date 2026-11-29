from datetime import datetime,timedelta,timezone
import json
from types import SimpleNamespace
import extended_models as ex
from services.review_repository import save_collection
from routers.product_links import output,expire_stalled
from test_product_links import client


def test_checkpoint_has_progress_without_premature_analysis_and_stale_preserves_replay(client):
    c,factory=client
    with factory() as db:
        snap=save_collection(db,1,{'url':'https://shopee.vn/product/1/2','platform':'shopee','source':'synthetic_test','reviews':[{'source_review_id':'s1','text':'SYNTHETIC checkpoint'}]});db.commit();sid=snap.id
        job=ex.ProductLinkAnalysis(user_id=1,url='https://shopee.vn/product/1/2',platform='shopee',status='running',created_at=datetime.now(timezone.utc)-timedelta(minutes=11),result=json.dumps({'_job_checkpoint':True,'snapshot_id':sid,'stage':'source_saved'}));db.add(job);db.commit();jid=job.id
        value=output(job);assert value['result'] is None and value['progress']['snapshot_id']==sid
        expire_stalled(db,1);db.refresh(job)
        assert job.status=='failed' and json.loads(job.result)['snapshot_id']==sid
    reply=c.post(f'/api/product-links/snapshots/{sid}/analyze');assert reply.status_code==202
    assert c.get('/api/product-links/'+str(reply.json()['id'])).json()['status']=='completed'


def test_five_minute_job_not_expired_while_bounded_collector_may_still_run(client):
    _,factory=client
    with factory() as db:
        job=ex.ProductLinkAnalysis(user_id=1,url='https://shopee.vn/product/1/2',platform='shopee',status='running',created_at=datetime.now(timezone.utc)-timedelta(minutes=6));db.add(job);db.commit();expire_stalled(db,1);db.refresh(job);assert job.status=='running'
