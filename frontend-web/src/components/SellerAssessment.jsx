import React from 'react';
export default function SellerAssessment({result}){
 const p=result?.seller_assessment;
 return <section className="inspect-data-quality" aria-label="Bằng chứng về người bán"><h3>Shop: CHƯA ĐỦ DỮ LIỆU ĐÁNH GIÁ</h3><p>{p?.explanation||'Chưa có dữ liệu cấp shop được xác minh độc lập. Mẫu review của một sản phẩm không đủ đánh giá uy tín người bán.'}</p><p>Không công bố điểm shop hoặc tỷ lệ hàng giả. Phàn nàn về hàng giả/khác mô tả là phản ánh của người viết, chưa xác minh tính chính hãng.</p></section>;
}
