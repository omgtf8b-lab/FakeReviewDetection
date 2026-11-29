import test from 'node:test';
import assert from 'node:assert/strict';
import {reviewQualityMessage} from '../src/lib/reviewQuality.js';
test('quality labels explain missing evidence without claiming fraud or confirmed icons',()=>{
 assert.match(reviewQualityMessage('label_only_text'),/chưa đủ nội dung/);
 assert.match(reviewQualityMessage('small_image_url_hint'),/không dùng làm bằng chứng/);
 assert.match(reviewQualityMessage('future'),/đối chiếu nguồn/);
});
