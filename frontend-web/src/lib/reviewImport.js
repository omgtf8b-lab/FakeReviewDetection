export function reviewImportPayload(value, fallbackUrl = '') {
  const data = value?.dataset || value;
  const rows = Array.isArray(data) ? data : data?.reviews;
  if (!Array.isArray(rows) || !rows.length || rows.length > 20000) {
    throw new Error('File cần có 1–20000 review, không chỉ đường link.');
  }
  const url = data?.url || fallbackUrl.trim();
  if (!url) throw new Error('Điền link sản phẩm tương ứng với dữ liệu.');
  const fields = ['reader_batch_id','reader_record_key','capture_context','id', 'source_review_id', 'text', 'author_id', 'rating', 'created_at', 'images', 'videos', 'language'];
  const reviews = rows.map(row => {
    if (!row || typeof row !== 'object' || Array.isArray(row)) throw new Error('Review phải là một đối tượng JSON.');
    return Object.fromEntries(fields.filter(key => Object.hasOwn(row, key)).map(key => [key, row[key]]));
  });
  const browser = data?.collector === 'fake-review-reader-v1';
  return { url, reviews, reader_version:browser?data.reader_version??null:null, reader_progress:browser&&data?.collection_progress?{...data.collection_progress,capture_log:data.capture_log||[],capture_log_omitted:data.capture_log_omitted||0}:null, data_kind:data?.data_kind==='synthetic'?'synthetic':'user_supplied_unverified', product_name: data?.product_name || data?.product?.name || '',
    reported_total: Number.isInteger(data?.reported_total)?data.reported_total:null,
    input_method: browser ? 'browser' : 'file', captured_at: browser ? data.captured_at : null };
}
