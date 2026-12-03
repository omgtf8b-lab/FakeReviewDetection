import test from 'node:test';
import assert from 'node:assert/strict';
import { accountLabels } from '../src/lib/accountLabels.js';

test('account aliases preserve repeated identities and omit missing identities', () => {
  const rows = [{author_id:'long-warning-id'}, {author_id:null}, {author_id:'long-normal-id'}, {author_id:'long-warning-id'}, {author_id:'seed-review'}, {author_id:'unknown'}];
  const before = JSON.stringify(rows);
  const labels = accountLabels(rows);
  assert.deepEqual([...labels], [['long-warning-id','user001'], ['long-normal-id','user002']]);
  assert.equal(JSON.stringify(rows), before);
  assert.equal(labels.get(rows[3].author_id), 'user001');
});

test('large catalogs do not truncate or reuse account aliases', () => {
  const labels = accountLabels(Array.from({length:1200}, (_,i) => ({author_id:`original-${i}`})));
  assert.equal(labels.size, 1200);
  assert.equal(labels.get('original-999'), 'user1000');
});
