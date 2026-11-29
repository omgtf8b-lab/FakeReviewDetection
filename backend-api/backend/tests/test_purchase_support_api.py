from test_product_links import client


def test_purchase_support_api_snapshot_and_replay_are_consistent(client):
    c,_=client
    reviews=[{'source_review_id':str(i),'text':f'SYNTHETIC nội dung riêng biệt số {i}','language':'vi',
        'rating':5 if i<600 or i>=750 else 3} for i in range(1000)]
    for r in reviews[750:]:r['text']='SYNTHETIC nội dung lặp cần kiểm tra'
    job=c.post('/api/product-links/import',json={'url':'https://www.lazada.vn/products/pdp-i123.html',
        'reported_total':1000,'data_kind':'synthetic','analysis_mode':'all','reviews':reviews})
    assert job.status_code==202
    r=c.get('/api/product-links/'+str(job.json()['id'])).json()['result']
    p=r['purchase_support'];assert p['data_kind']=='synthetic';assert p['score']==60 and p['denominator_joint_eligible']==1000
    assert p['numerator_positive_low_signal']==600 and p['low_signal_percent']==75
    assert r['reviews'][750]['assessment_group']=='suspected_spam'
    sid=r['provenance']['snapshot_id']
    again=c.post(f'/api/product-links/snapshots/{sid}/analyze')
    replay=c.get('/api/product-links/'+str(again.json()['id'])).json()['result']
    assert replay['purchase_support']==p
    assert replay['provenance']['sha256']==r['provenance']['sha256']
    denied=c.post('/api/product-links/import',json={'url':'https://www.lazada.vn/products/pdp-i123.html','reviews':reviews[:1],
        'purchase_policy':{'caution_below':90,'consider_score':40}})
    assert denied.status_code==422