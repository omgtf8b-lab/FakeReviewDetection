import test from 'node:test';
import assert from 'node:assert/strict';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

test('purchase result preserves per-review evidence while omitting removed aggregate panels', async () => {
  const server = await createServer({ server: { middlewareMode:true, hmr:false }, appType:'custom' });
  try {
    const { InspectionResult } = await server.ssrLoadModule('/src/pages/ProductInspector.jsx');
    const result = {
      product:{name:'Máy lạnh thử nghiệm'}, source:'internal_demo', platform:'frd_marketplace',
      purchase_support:{score:0,status:'CAUTION',data_kind:'synthetic'},
      reviews:[{ id:'review-check-1',source_review_id:'review-check-1',text:'Máy hoạt động mát và êm.',rating:4,
        author_id:'8',author_id_basis:'marketplace_user_fk',assessment_group:'suspected_spam',
        sentiment_assessment:{label:'positive',method:'source_rating_not_NLP'},assessment:'needs_review',
        signals:[{code:'duplicate_text',message:'Nội dung trùng trong mẫu đánh giá.'}],images:[],videos:[] }],
    };
    const html = renderToStaticMarkup(React.createElement(InspectionResult,{job:{id:1,status:'completed',result}}));
    assert.ok(html.includes('Máy hoạt động mát và êm.'));
    assert.ok(html.includes('Nội dung trùng trong mẫu đánh giá.'));
    assert.ok(html.includes('Bình luận và bằng chứng'));
    assert.ok(html.includes('Lọc review'));
    assert.ok(html.includes('review-check-1'));
    assert.ok(html.includes('Căn cứ từ các đánh giá đã xem'));
    assert.ok(html.includes('ID đánh giá cao'));
    assert.ok(html.includes('ID có dấu hiệu spam'));
    for (const removed of ['Các chỉ số được tính như thế nào?', 'ĐIỂM HỖ TRỢ CÂN NHẮC MUA', 'CHƯA ĐỦ DỮ LIỆU ĐÁNH GIÁ', 'Chi tiết dành cho quản trị viên']) {
      assert.ok(!html.includes(removed),removed);
    }
    const { default:DemoScenario } = await server.ssrLoadModule('/src/marketplace/DemoScenario.jsx');
    const preview = renderToStaticMarkup(React.createElement(DemoScenario, {
      product:{id:'home-1-p1',shopId:'home-1',name:'Minh họa',data_kind:'synthetic'},
      reviews:Array.from({length:40},(_,i)=>({id:'demo-review-'+i,productId:'home-1-p1',content:'Nội dung giữ nguyên',rating:5,data_kind:'synthetic',status:'approved'})),
    }));
    assert.ok(preview.includes('ID có dấu hiệu cần kiểm tra'));
    assert.ok(preview.includes('demo-home-1-p1-warn-0001'));
    assert.ok(preview.includes('demo-home-1-p1-user-0001'));
    assert.ok(preview.includes('Các ID còn lại chưa ghi nhận dấu hiệu spam'));
    assert.ok(preview.includes('Phân nhóm và ID tài khoản được tạo cho demo'));
  } finally { await server.close(); }
});
