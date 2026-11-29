import test from 'node:test';
import assert from 'node:assert/strict';
import {purchaseSupportView,reviewGroupLabel,sentimentLabel} from '../src/lib/purchaseSupport.js';
test('60/100 support is rendered as descriptive score with its existing denominator',()=>{
 const p=purchaseSupportView({purchase_support:{status:'CONSIDER',score:60,denominator_joint_eligible:1000,numerator_positive_low_signal:600}});
 assert.equal(p.score,60);assert.equal(p.denominator_joint_eligible,1000);
});
test('insufficient, missing and malformed scores never become zero or a buying recommendation',()=>{
 for(const score of [null,undefined,NaN,-1,101])assert.equal(purchaseSupportView({purchase_support:{status:'CONSIDER',score}}).score,null);
 assert.equal(purchaseSupportView({purchase_support:{status:'INSUFFICIENT_EVIDENCE',score:60}}).score,null);
 assert.equal(purchaseSupportView({}).available,false);
});
test('review labels do not claim authentic humans or sentiment without data',()=>{
 assert.equal(reviewGroupLabel('low_signals'),'Không phát hiện dấu hiệu đáng ngờ');
 assert.equal(sentimentLabel('unassessed'),'Chưa có thông tin thái độ');
});