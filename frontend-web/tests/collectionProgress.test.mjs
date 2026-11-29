import test from 'node:test';
import assert from 'node:assert/strict';
import {reviewImportPayload} from '../src/lib/reviewImport.js';
import {collectionProgress,collectionStopLabel} from '../src/lib/collectionProgress.js';
test('Reader import preserves local record provenance separately from null source IDs',()=>{
 const value=reviewImportPayload({collector:'fake-review-reader-v1',reader_version:'1.1.5',url:'https://www.lazada.vn/products/pdp-i123.html',
  reviews:[{source_review_id:null,reader_batch_id:'batch-one',reader_record_key:'record-1',capture_context:'view-2',text:'SYNTHETIC'}],
  collection_progress:{captures:2},capture_log:[]});
 assert.equal(value.reviews[0].source_review_id,null);assert.equal(value.reviews[0].reader_record_key,'record-1');
 assert.equal(value.reader_version,'1.1.5');assert.equal(value.reader_progress.captures,2);
});
test('aggregate snapshot progress is not mislabelled as an original Reader progress payload',()=>{
 const value=reviewImportPayload({dataset:{url:'https://www.lazada.vn/products/pdp-i123.html',reviews:[{text:'SYNTHETIC',source_review_id:null}],collection_progress:{cumulative_records:30}}});
 assert.equal(value.reader_progress,null);assert.equal(value.input_method,'file');
});
test('progress differentiates local Reader matches, source duplicates and exact accumulation',()=>{
 const value=collectionProgress({collection_progress:{cumulative_records:30,local_reader_matches_this_request:30,source_duplicates_this_request:0},scope:{valid_records:30}});
 assert.equal(value.merged.cumulative_records,30);assert.equal(value.merged.source_duplicates_this_request,0);
 assert.match(collectionStopLabel('batch_limit'),/batch/);assert.equal(collectionProgress({}),null);
});

test('live ingestion reports real persisted-row count separately from globally seen source IDs',()=>{
 const ingestion={observed_records:10,new_source_ids:0,previously_seen_source_ids:10,missing_source_ids:0,snapshot_reused:true,review_rows_written_this_run:0};
 assert.deepEqual(collectionProgress({ingestion}).ingestion,ingestion);
 assert.equal(collectionProgress({}),null);
});
