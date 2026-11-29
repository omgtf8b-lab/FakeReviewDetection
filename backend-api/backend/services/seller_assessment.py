"""Product review samples alone cannot establish seller-level trust or authenticity."""
def seller_assessment(collected):
    return {'version':'seller-evidence-v1','status':'INSUFFICIENT_EVIDENCE','score':None,'evidence':[],
        'explanation':'Chưa có dữ liệu cấp shop được xác minh độc lập; không đánh giá uy tín người bán từ mẫu review của một sản phẩm.',
        'missing_evidence':['independently_verified_seller_identity','sourced_seller_level_history'],
        'limitations':['Review sản phẩm không xác nhận hàng chính hãng hoặc hành vi gian lận của shop.',
            'Lời phàn nàn về hàng giả/khác mô tả là phản ánh của người viết, chưa được xác minh.']}
