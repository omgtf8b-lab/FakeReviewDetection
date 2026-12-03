import test from 'node:test';
import assert from 'node:assert/strict';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';
import { MemoryRouter } from 'react-router-dom';

test('shop overview shows seven of 25 products and search supports Vietnamese without accents', async () => {
  const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
  const previousWindow=globalThis.window;
  try {
    globalThis.window={location:{origin:'http://127.0.0.1:5208'}};
    const {ShopReviewOverview}=await server.ssrLoadModule('/src/components/ShopReviewAssessment.jsx');
    const data={shop:{id:'home-1',name:'Shop A'},warning:true,total_products:25,risky_products:7,risky_percentage:28,
      low_rated_products:1,products_with_reviews:24,policy:{warning_at_percent:20,low_rating_below:3},
      risky_items:[{id:'home-1-p19',name:'Sản phẩm cần kiểm tra',reasons:['Sao thấp'],average_stars:2.5,rated_reviews:30}],
      low_rated_items:[{id:'home-1-p19',name:'Sản phẩm cần kiểm tra',average_stars:2.5}]};
    const html=renderToStaticMarkup(React.createElement(MemoryRouter,null,React.createElement(ShopReviewOverview,{data})));
    assert.ok(html.includes('7 / 25'));
    assert.ok(html.includes('28%'));
    assert.ok(html.includes('Cảnh báo:'));
    assert.ok(html.includes('Sản phẩm cần kiểm tra'));
    assert.ok(html.includes('2,5/5 sao'));
    const {searchKey,default:Search}=await server.ssrLoadModule('/src/components/VerificationProductSearch.jsx');
    assert.equal(searchKey('Máy Lạnh Điện Máy'),'may lanh dien may');
    const search=renderToStaticMarkup(React.createElement(Search,{onSelect:()=>{}}));
    assert.ok(search.includes('Tìm sản phẩm trên sàn'));
  } finally {
    if(previousWindow===undefined)delete globalThis.window;else globalThis.window=previousWindow;
    await server.close();
  }
});

test('verification chart uses analyzed counts and links to the current reviews', async () => {
  const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
  try {
    const {default:Chart}=await server.ssrLoadModule('/src/components/VerificationTrust.jsx');
    const rows=Array.from({length:10},(_,i)=>({rating:4,signals:i<2?[{code:'duplicate_text'}]:[],assessment_group:i<2?'suspected_spam':'low_signals'}));
    const html=renderToStaticMarkup(React.createElement(Chart,{result:{reviews:rows},evidenceId:'reviews-7'}));
    assert.ok(html.includes('80%'));
    assert.ok(html.includes('2 / 10 bình luận cần xem kỹ'));
    assert.ok(html.includes('href="#reviews-7"'));
    assert.ok(!html.includes('Biểu đồ minh họa'));
    const empty=renderToStaticMarkup(React.createElement(Chart,{result:{reviews:[]},evidenceId:'reviews-8'}));
    assert.ok(empty.includes('Chưa có bình luận'));
    assert.ok(!empty.includes('NaN') && !empty.includes('0% bình luận'));
  } finally {await server.close();}
});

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
    const html = renderToStaticMarkup(React.createElement(InspectionResult,{showAccounts:true,job:{id:1,status:'completed',result}}));
    assert.ok(html.includes('Máy hoạt động mát và êm.'));
    assert.ok(html.includes('Bình luận này có nội dung giống các bình luận khác.'));
    assert.ok(html.includes('Bình luận và bằng chứng'));
    assert.ok(html.includes('Lọc review'));
    assert.ok(html.includes('ID tài khoản: <strong>008</strong>'));
    assert.ok(html.includes('<p class="inspect-muted">user008</p>'));
    for (const removed of ['review-check-1', 'ID nguồn:', 'Chưa xác minh danh tính']) assert.ok(!html.includes(removed), removed);
    assert.ok(html.includes('Căn cứ từ các đánh giá đã xem'));
    assert.ok(html.includes('ID đánh giá cao'));
    assert.ok(html.includes('ID cần xem kỹ'));
    for (const removed of ['Các chỉ số được tính như thế nào?', 'ĐIỂM HỖ TRỢ CÂN NHẮC MUA', 'CHƯA ĐỦ DỮ LIỆU ĐÁNH GIÁ', 'Chi tiết dành cho quản trị viên']) {
      assert.ok(!html.includes(removed),removed);
    }
    const { default:DemoScenario } = await server.ssrLoadModule('/src/marketplace/DemoScenario.jsx');
    const customer = renderToStaticMarkup(React.createElement(InspectionResult,{job:{id:1,status:'completed',result}}));
    assert.ok(!customer.includes('user008'));
    assert.ok(!customer.includes('ID tài khoản:'));
    assert.ok(customer.includes('Máy hoạt động mát và êm.'));
    result.reviews[0].author_id = 'demo-beauty-1-p10-user-0001';
    result.reviews[0].author_id_basis = 'synthetic_scenario';
    const account = renderToStaticMarkup(React.createElement(InspectionResult,{showAccounts:true,job:{id:2,status:'completed',result}}));
    assert.ok(account.includes('ID tài khoản: <strong>1037001</strong>'));
    assert.ok(account.includes('<p class="inspect-muted">user1037001</p>'));
    assert.ok(!account.includes('ID minh họa:'));
    result.reviews[0].model_analysis = {status:'analyzed',task:'review_spam',score:0.873,normalization:{changed:true,text:'Máy hoạt động mát và êm.'}};
    result.summary = {nlp_reviews:1};
    const ai = renderToStaticMarkup(React.createElement(InspectionResult,{job:{id:2,status:'completed',result}}));
    assert.ok(ai.includes('8,73/10'));
    assert.ok(!ai.includes('AI: Có dấu hiệu spam'));
    assert.ok(ai.includes('Nội dung bị lặp'));
    assert.ok(ai.includes('Người mua chấm:'));
    assert.ok(ai.includes('4/5 sao'));
    assert.ok(ai.includes('Hài lòng'));
    assert.ok(!ai.includes('ViSoBERT'));
    assert.ok(!ai.includes('Hiểu là:')); // capitalization alone is not teencode
    result.reviews[0].text = 'sp này ko tốt';
    result.reviews[0].rating = 1;
    result.reviews[0].model_analysis = {status:'analyzed',task:'review_spam',score:.015,normalization:{changed:true,text:'sản phẩm này không tốt'}};
    const teencode = renderToStaticMarkup(React.createElement(InspectionResult,{job:{id:3,status:'completed',result}}));
    assert.ok(teencode.includes('Hiểu là:'));
    assert.ok(teencode.includes('sản phẩm này không tốt'));
    assert.ok(teencode.includes('0,15/10'));
    assert.ok(teencode.includes('Không hài lòng'));
    assert.ok(teencode.includes('1/5 sao'));
    assert.ok(!ai.includes('Chưa chấm điểm NLP'));
    assert.ok(!ai.includes('user008'));
    const preview = renderToStaticMarkup(React.createElement(DemoScenario, {
      canSearch:false,product:{id:'home-1-p1',shopId:'home-1',name:'Minh họa',data_kind:'synthetic'},
      reviews:Array.from({length:40},(_,i)=>({id:'demo-review-'+i,productId:'home-1-p1',content:'Nội dung giữ nguyên',rating:5,data_kind:'synthetic',status:'approved'})),
    }));
    assert.ok(!preview.includes('ID có dấu hiệu cần kiểm tra'));
    assert.ok(!preview.includes('ID tài khoản:'));
    assert.ok(!preview.includes('user001'));
    assert.ok(!preview.includes('demo-home-1-p1-warn-0001'));
    assert.ok(!preview.includes('demo-home-1-p1-user-0001'));
    assert.ok(!preview.includes('Xem hoạt động qua các shop'));
    assert.ok(preview.includes('Phân nhóm và ID tài khoản được tạo cho demo'));
  } finally { await server.close(); }
});

test('FRD verification form omits external marketplace collection and unused threshold controls', async () => {
  const server = await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
  try {
    const {default:ProductInspector} = await server.ssrLoadModule('/src/pages/ProductInspector.jsx');
    const previousStorage = globalThis.localStorage;
    globalThis.localStorage = {getItem:()=>null};
    const {AuthProvider} = await server.ssrLoadModule('/src/contexts/AuthContext.jsx');
    const html=renderToStaticMarkup(React.createElement(MemoryRouter,null,React.createElement(AuthProvider,null,React.createElement(ProductInspector))));
    if (previousStorage === undefined) delete globalThis.localStorage;
    else globalThis.localStorage = previousStorage;
    assert.ok(html.includes('Link sản phẩm trên FRD Market'));
    assert.ok(html.includes('toàn bộ bình luận nội bộ đã duyệt'));
    for(const removed of ['Shopee','TikTok','Lazada','Chrome Reader','Ngưỡng tham chiếu','CSV','CAPTCHA','Gộp file/batch'])assert.ok(!html.includes(removed),removed);
    assert.ok(html.includes('Tải ảnh') && html.includes('Tải video') && html.includes('Văn bản'));
  } finally {await server.close();}
});
