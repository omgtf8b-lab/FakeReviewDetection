import test from 'node:test';
import assert from 'node:assert/strict';
import { verificationLink, internalProductId } from '../src/marketplace/reviewLinks.js';
import { createMarketCatalog } from '../src/marketplace/catalogSeed.js';
import { demoScenarioResult } from '../src/marketplace/demoScenarios.js';
import { accountLabels } from '../src/lib/accountLabels.js';

test('verification link carries the internal product URL and automatically opens analysis', () => {
  const target = verificationLink('beauty-1-p10','http://127.0.0.1:5208');
  const url = new URL(target,'http://127.0.0.1:5208');
  assert.equal(url.pathname,'/review-check');
  assert.equal(url.searchParams.get('auto'),'1');
  assert.equal(internalProductId(url.searchParams.get('url'),'http://127.0.0.1:5208'),'beauty-1-p10');
  assert.equal(internalProductId('https://external.test/marketplace/products/beauty-1-p10','http://127.0.0.1:5208'),null);
  assert.equal(internalProductId('http://127.0.0.1:5208/marketplace/admin/users','http://127.0.0.1:5208'),null);
});

test('exactly 28 stable warning identities span shops without merging normal accounts', () => {
  const data=createMarketCatalog(), byProduct=new Map(), accounts=new Map();
  for(const review of data.reviews){if(!byProduct.has(review.productId))byProduct.set(review.productId,[]);byProduct.get(review.productId).push(review);}
  const normal=new Set();
  for(const product of data.products){
    const result=demoScenarioResult(product,byProduct.get(product.id)),labels=accountLabels(result.reviews);
    for(const row of result.reviews){
      if(row.signals.length){
        if(!accounts.has(row.author_id))accounts.set(row.author_id,new Set());
        accounts.get(row.author_id).add(product.shopId);
        assert.equal(labels.get(row.author_id),'user'+row.author_id.split('-').at(-1));
      }else{
        const label=labels.get(row.author_id);
        assert.ok(!normal.has(label)); normal.add(label);
      }
    }
  }
  assert.equal(accounts.size,28);
  assert.ok([...accounts.values()].every(shops=>shops.size>=3));
  assert.equal(accountLabels([{author_id:'3'}]).get('3'),'user003');
});
