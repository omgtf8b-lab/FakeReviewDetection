import test from 'node:test';
import assert from 'node:assert/strict';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

test('admin shop flag follows the actual warning state and exposes its counts', async () => {
  const server=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
  try {
    const {AdminShopNameView}=await server.ssrLoadModule('/src/marketplace/AdminShopName.jsx');
    const shop={id:'cooling-1',name:'Điện Lạnh An Phát',email:'shop@example.com'};
    const warning=renderToStaticMarkup(React.createElement(AdminShopNameView,{shop,assessment:{warning:true,risky_products:7,total_products:25,risky_percentage:28}}));
    assert.ok(warning.includes('mk-admin-shop-flag'));
    assert.ok(warning.includes('7/25 sản phẩm cần xem kỹ (28%)'));
    assert.ok(warning.includes('Điện Lạnh An Phát'));
    assert.ok(warning.includes('shop@example.com'));
    const normal=renderToStaticMarkup(React.createElement(AdminShopNameView,{shop,assessment:{warning:false,risky_products:1,total_products:25,risky_percentage:4}}));
    assert.ok(!normal.includes('mk-admin-shop-flag'));
    const loading=renderToStaticMarkup(React.createElement(AdminShopNameView,{shop,loading:true}));
    assert.ok(loading.includes('Đang kiểm tra cảnh báo'));
    assert.ok(!loading.includes('mk-admin-shop-flag'));
    const failure=renderToStaticMarkup(React.createElement(AdminShopNameView,{shop,error:true,onRetry:()=>{}}));
    assert.ok(failure.includes('Thử tải lại cảnh báo'));
    assert.ok(!failure.includes('mk-admin-shop-flag'));
  } finally {await server.close();}
});
