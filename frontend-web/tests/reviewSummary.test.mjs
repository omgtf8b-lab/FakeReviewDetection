import test from 'node:test';
import assert from 'node:assert/strict';
import { summarizeReviews } from '../src/lib/reviewSummary.js';

test('counts reviews separately from distinct account IDs and averages repeat-account stars', () => {
  const result = summarizeReviews([
    {author_id:'10',rating:5,signals:[]},
    {author_id:'10',rating:1,signals:[{code:'duplicate_text'},{code:'repeated_author'}]},
    {author_id:'20',rating:4,signals:[]},
    {author_id:null,rating:5,signals:[{code:'duplicate_text'}]},
  ]);
  assert.equal(result.flaggedReviews, 2);
  assert.equal(result.totalReviews, 4);
  assert.equal(result.flaggedPercent, 50);
  assert.equal(result.averageStars, 3.75);
  assert.equal(result.uniqueIds, 2);
  assert.equal(result.flaggedIds, 1);
  assert.equal(result.flaggedIdPercent, 50);
  assert.equal(result.highIds, 1);
  assert.equal(result.averageStarsById, 3.5);
  assert.equal(result.missingIds, 1);
});

test('missing or generated identities cannot become independent users or zero-percent spam', () => {
  const result = summarizeReviews([
    {author_id:'seed-review-1',rating:5,signals:[{code:'duplicate_text'}]},
    {author_id:null,rating:4,signals:[]},
    {author_id:'unknown',rating:null,signals:[]},
  ]);
  assert.equal(result.uniqueIds, 0);
  assert.equal(result.ratedIds, 0);
  assert.equal(result.flaggedIdPercent, null);
  assert.equal(result.missingIds, 3);
  assert.equal(result.averageStars, 4.5);
});

test('invalid stars are excluded from rating averages without discarding readable IDs', () => {
  const result = summarizeReviews([{author_id:'1',rating:6},{author_id:'2',rating:true},{author_id:'3',rating:NaN}]);
  assert.equal(result.uniqueIds, 3);
  assert.equal(result.ratedIds, 0);
  assert.equal(result.averageStars, null);
  assert.equal(summarizeReviews([]), null);
});
