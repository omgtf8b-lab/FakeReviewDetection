import CollectionProgress from '../components/CollectionProgress';
import ProductConclusion from '../components/ProductConclusion';
import ReviewEvidence from '../components/ReviewEvidence';
import VerificationTrust from '../components/VerificationTrust';
import VerificationProductSearch from '../components/VerificationProductSearch';
import ShopReviewAssessment from '../components/ShopReviewAssessment';
import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import InternalVerification from '../marketplace/InternalVerification';
import { internalProductId } from '../marketplace/reviewLinks';
import { Link2, ImagePlus, Video, FileText, ArrowRight, Loader2, ShieldCheck, AlertCircle, Clock, Download } from 'lucide-react';
import { api, formatApiError } from '../lib/api';
import ReviewCheck from './ReviewCheck';
import CollectorDiagnostics from '../components/CollectorDiagnostics';
import ReviewSourceFallback from '../components/ReviewSourceFallback';
import ReviewDataQuality from '../components/ReviewDataQuality';
import './inspector.css';

const root = '/api/product-links';
const platforms = { upload: 'Ảnh / video của bạn', frd_marketplace: 'FRD Market' };
const verdicts = { insufficient_data: 'Chưa đủ cơ sở kết luận', signals_detected: 'Có dấu hiệu cần kiểm tra', no_obvious_signals: 'Chưa thấy dấu hiệu rõ trong mẫu', technical_signals: 'Có dấu hiệu kỹ thuật cần xem' };
export function InspectionResult({ job, onReplay, onImport, onPreview, showAccounts = false }) {
  const [snapshotError,setSnapshotError]=useState('');
  const result = job?.result;
  if (!result) return null;
  if (job.status === 'failed') return <div className="inspect-warning" role="alert"><p>{result.message}</p>{result.stored_review_count!=null&&<p>Đã giữ {result.stored_review_count} review trong database; có thể phân tích lại bản lưu.</p>}<CollectorDiagnostics data={result} />{onImport&&<ReviewSourceFallback url={job.url} onImport={onImport}/>} {result.snapshot_id && onReplay && <button className="btn btn-outline" onClick={()=>onReplay(result.snapshot_id)}>Phân tích lại dữ liệu đã lưu</button>}</div>;
  const s = result.summary || {};
  const provenance=result.provenance || {};
  const internal=result.platform==='frd_marketplace';
  const manual=['user_supplied_review_import','user_supplied_csv_import','user_written_review','user_supplied_batch_import'].includes(result.source);
  const browserCapture=result.source==='browser_page_import';
  async function downloadDataset(){
    try{const value=await api.get(`${root}/snapshots/${provenance.snapshot_id}`);const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`du-lieu-thu-thap-${provenance.snapshot_id}.json`;a.click();URL.revokeObjectURL(url);setSnapshotError('');}
    catch(e){setSnapshotError(e.message);}
  }
  const media = result.source === 'user_upload';
  const count = media ? s.observed_files : s.observed_reviews;
  if (!media) return <section className="inspect-result inspect-simple" aria-live="polite">
    {internal && onPreview && <div className="inspect-mode-notice"><span>Đang xem phân tích dữ liệu gốc</span><button type="button" onClick={onPreview}>Xem bản demo 20–40%</button></div>}
    <div className="advice-product-heading"><span className="inspect-eyebrow">GỢI Ý TRƯỚC KHI MUA</span><h2>{result.product?.name || 'Sản phẩm đang kiểm tra'}</h2></div>
    <VerificationTrust result={result} evidenceId={`review-evidence-${job.id}`} />
    <ProductConclusion result={result} />
    {internal && result.internal_shop_id && <ShopReviewAssessment shopId={result.internal_shop_id} />}
    <div id={`review-evidence-${job.id}`} className="verification-review-target"><ReviewEvidence key={job.id} result={result} showAccounts={showAccounts} searchable={showAccounts} /></div>
  </section>;
  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(job, null, 2)], { type: 'application/json' }));
    const a = document.createElement('a'); a.href = url; a.download = `kiem-tra-${job.id}.json`; a.click(); URL.revokeObjectURL(url);
  }
  return <section className="inspect-result" aria-live="polite">
    <div className="inspect-section-title"><div><span className="inspect-eyebrow">KẾT QUẢ KIỂM TRA #{job.id}</span><h2>{result.product?.name || (result.identity?.product_id ? `Sản phẩm #${result.identity.product_id}` : 'Kết quả từ dữ liệu bạn gửi')}</h2><p>{platforms[job.platform]} · {internal ? 'Dữ liệu nội bộ Marketplace đã lưu trước khi phân tích' : browserCapture ? 'Bản thu thập từ trình duyệt do bạn cung cấp — chưa xác minh độc lập' : manual ? 'Dữ liệu dự phòng do người dùng nhập — chưa xác minh nguồn' : media ? 'Kiểm tra tệp cục bộ' : s.observed_reviews ? 'Dữ liệu công khai truy cập được' : 'Chưa thu thập được review'}</p></div><button className="btn btn-outline" onClick={download}><Download size={16} /> Lưu kết quả</button></div>
    {provenance.mode==='snapshot' && <p className="inspect-warning">Kết quả phân tích bản lưu được lưu lúc {new Date(provenance.captured_at).toLocaleString('vi-VN')}. Lần này không lấy dữ liệu mới từ sàn.</p>}
    {provenance.snapshot_id && <div className="work-toolbar"><button className="btn btn-outline" onClick={downloadDataset}>Tải dữ liệu nguồn đã lưu</button>{!!result.reviews?.length && onReplay && <button className="btn btn-outline" onClick={()=>onReplay(provenance.snapshot_id)}>Phân tích lại bản lưu</button>}<small>Thu thập: {new Date(provenance.captured_at).toLocaleString('vi-VN')}</small></div>}
    {browserCapture && <p className="inspect-muted">Chỉ gồm bình luận đã tải trong trình duyệt. Thời điểm thu thập do tiện ích khai báo: {result.client_captured_at ? new Date(result.client_captured_at).toLocaleString('vi-VN') : 'Không cung cấp'}. Thời điểm lưu phía trên là lúc server nhận dữ liệu.</p>}
    {!!result.attempts?.length && <p className="inspect-muted">Các lần thử thu thập: {result.attempts.map(a=>`${a.collector}: ${a.status}`).join(' → ')}. Lỗi khởi động Chrome trên server không đồng nghĩa sàn từ chối quyền đọc.</p>}
    {snapshotError && <p role="alert">{snapshotError}</p>}
    <div className={`inspect-verdict ${s.reviews_with_signals || s.files_with_signals ? 'attention' : ''}`}><ShieldCheck size={24} /><div><strong>{verdicts[s.verdict] || 'Chưa có kết luận'}</strong><p>{media ? 'Kiểm tra kỹ thuật ảnh/video; chưa xác minh thật/giả.' : 'Nhận định áp dụng cho mẫu review đọc được, không xác nhận hàng thật/hàng giả.'}</p></div></div>
    {result.collection_message && <p className="inspect-warning">{result.collection_message}</p>}
    <CollectorDiagnostics data={result} />
    {!media&&<CollectionProgress result={result}/>}
    {!media&&<ReviewDataQuality result={result}/>}
    {!media&&s.observed_reviews===0&&onImport&&<ReviewSourceFallback url={job.url} onImport={onImport}/>}
    {result.storage?.persisted_before_analysis && <p className="inspect-muted">Đã lưu dữ liệu vào database nội bộ trước khi phân tích. Mã bản lưu: {result.storage.snapshot_id}.</p>}
    <div className="inspect-metrics">
      <div><span>{media ? 'Tệp đã đọc' : 'Review đã đọc'}</span><strong>{count ?? 0}</strong></div>
      <div><span>{media ? 'Tệp có dấu hiệu kỹ thuật' : 'Review có dấu hiệu cần kiểm tra'}</span><strong>{media ? s.files_with_signals ?? 0 : s.reviews_with_signals ?? 0}</strong></div>
      <div><span>{media ? 'Tỷ lệ tệp có dấu hiệu' : 'Tỷ lệ review có dấu hiệu'}</span><strong>{s.signal_percentage == null ? 'Chưa có số liệu' : `${s.signal_percentage}%`}</strong></div>
    </div>
    <p className="inspect-muted">{media ? 'Tỷ lệ tính trong nhóm tệp bạn vừa gửi.' : `Tính trên ${s.analysis_review_count ?? count ?? 0} bản ghi đủ dữ liệu phân tích từ ${count ?? 0} bản ghi nhận được${s.reported_total ? ` / ${s.reported_total} lượt đánh giá do nguồn báo cáo` : '; chưa xác minh tổng số review'}.`} Đây không phải xác suất sản phẩm hoặc nội dung là giả.</p>
    {result.product?.description && <details><summary>Thông tin mô tả từ nguồn</summary><p>{result.product.description}</p></details>}
    {!!result.files?.length && <div className="inspect-evidence"><h3>Chi tiết tệp</h3>{result.files.map((f, i) => <article key={i}><strong>{f.name}</strong><p>{f.kind === 'video' ? `Video ${f.duration_seconds}s · đã đọc ${f.frames_sampled} khung hình mẫu` : `Ảnh ${f.width} × ${f.height} px · ${f.format}`}</p>{f.signals.length ? f.signals.map((x, j) => <p className="inspect-signal" key={j}>• {x.message}</p>) : <p>Chưa phát hiện dấu hiệu kỹ thuật trong phạm vi đã kiểm tra.</p>}</article>)}</div>}
    <details className="inspect-limits"><summary>Phạm vi và điều chưa thể kết luận</summary>{result.limitations?.map((x, i) => <p key={i}>• {x}</p>)}</details>
  </section>;
}

export default function ProductInspector({ historyOnly = false }) {
  const {user} = useAuth();
  const [params, setParams] = useSearchParams();
  const [mode,setMode] = useState('link');
  const [url,setUrl] = useState('');
  const [internalId,setInternalId] = useState(null);
  const [revision,setRevision] = useState(0);
  const [files,setFiles] = useState([]);
  const [job,setJob] = useState(null);
  const [history,setHistory] = useState([]);
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  const pending = busy || ['queued','running'].includes(job?.status);
  async function loadHistory() {
    const rows = await api.get(root);
    setHistory(rows.filter(row=>['frd_marketplace','upload'].includes(row.platform)));
  }
  useEffect(()=>{loadHistory().catch(failure=>setError(failure.message));},[]);
  useEffect(()=>{
    if(historyOnly)return;
    const incoming=params.get('url');
    if(incoming){setUrl(incoming);if(params.get('auto')==='1'){
      const id=internalProductId(incoming);
      setInternalId(id);
      if(!id)setError('Vui lòng sử dụng link sản phẩm trên FRD Market.');
    }}
  },[params,historyOnly]);
  useEffect(()=>{
    if(!['queued','running'].includes(job?.status))return;
    let active=true;
    const timer=setInterval(()=>api.get(`${root}/${job.id}`).then(value=>{
      if(active){setJob(value);if(['completed','failed'].includes(value.status))loadHistory().catch(()=>{});}
    }).catch(failure=>{if(active)setError(failure.message);}),1500);
    return()=>{active=false;clearInterval(timer);};
  },[job?.id,job?.status]);
  async function execute(action) {
    setBusy(true);setError('');setJob(null);
    try{setJob(await action());await loadHistory();}
    catch(failure){setError(formatApiError(failure));}
    finally{setBusy(false);}
  }
  async function submit(event){
    event.preventDefault();setError('');
    if(mode==='link'){
      const id=internalProductId(url.trim());
      if(!id){setInternalId(null);setError('Vui lòng dán link sản phẩm trên FRD Market.');return;}
      setJob(null);setInternalId(id);setRevision(value=>value+1);return;
    }
    if(!files.length){setError('Vui lòng chọn ảnh hoặc video trước.');return;}
    if(files.length>6 || files.some(file=>file.size>40000000) || files.reduce((sum,file)=>sum+file.size,0)>60000000){
      setError('Tối đa 6 tệp, mỗi tệp 40 MB và tổng 60 MB.');return;
    }
    const form=new FormData();files.forEach(file=>form.append('files',file));
    await execute(()=>api.upload(root+'/media',form));
  }
  return <div className="inspector">
    {!historyOnly && <>
      <header className="inspect-hero"><span className="inspect-eyebrow">XÁC MINH ĐÁNH GIÁ / FRD MARKET</span><h1>Hiểu sản phẩm hơn.<br/><span>Xem điều đáng lưu ý.</span></h1><p>Kiểm tra đánh giá sản phẩm trên FRD Market, đọc căn cứ và xem gợi ý trước khi mua.</p></header>
      <section className="inspect-input">
        <nav aria-label="Loại dữ liệu kiểm tra">{[['link',Link2,'Link sản phẩm'],['image',ImagePlus,'Tải ảnh'],['video',Video,'Tải video'],['text',FileText,'Văn bản']].map(([key,Icon,label])=><button key={key} type="button" className={mode===key?'active':''} disabled={pending} onClick={()=>{setMode(key);setInternalId(null);setJob(null);setFiles([]);setError('');}}><Icon size={18}/>{label}</button>)}</nav>
        {mode!=='text' && <form onSubmit={submit}>
          {mode==='link' ? <>
            <VerificationProductSearch disabled={pending} onSelect={product => {
              const selected = `${window.location.origin}/marketplace/products/${encodeURIComponent(product.id)}`;
              setUrl(selected);setJob(null);setInternalId(product.id);setRevision(value=>value+1);setError('');
              setParams({url:selected,auto:'1'},{replace:true});
            }} />
            <label htmlFor="product-link">Link sản phẩm trên FRD Market</label>
            <div className="inspect-link-row"><Link2 size={20}/><input id="product-link" type="url" required maxLength={2000} placeholder="Dán link sản phẩm FRD Market…" value={url} onChange={event=>setUrl(event.target.value)} disabled={pending}/><button className="btn btn-primary" disabled={pending}><ArrowRight size={18}/>Xác minh đánh giá</button></div>
            <p className="inspect-muted">Phân tích toàn bộ bình luận nội bộ đã duyệt và các ID tài khoản đọc được của sản phẩm.</p>
            <Link className="inspect-market-link" to="/marketplace/products">Chọn sản phẩm trong Marketplace →</Link>
          </> : <>
            <label className="inspect-drop" htmlFor="media-files">{mode==='image'?<ImagePlus size={34}/>:<Video size={34}/>}<strong>{mode==='image'?'Chọn ảnh sản phẩm / ảnh nhận xét':'Chọn video sản phẩm / video nhận xét'}</strong><span>Tối đa 6 tệp · 40 MB/tệp · 60 MB/lần · video tối đa 5 phút</span><input id="media-files" key={mode} type="file" multiple accept={mode==='image'?'image/jpeg,image/png,image/webp,image/gif':'video/mp4,video/webm,video/quicktime,video/x-msvideo'} onChange={event=>setFiles([...event.target.files])} disabled={pending}/></label>
            {files.map((file,index)=><p key={index}>{file.name} · {(file.size/1000000).toFixed(1)} MB</p>)}
            <p className="inspect-muted">Kiểm tra kỹ thuật và dấu hiệu trùng lặp trong tệp được chọn.</p><button className="btn btn-primary" disabled={pending || !files.length}>{busy?'Đang đọc tệp…':'Phân tích tệp đã chọn'}</button>
          </>}
        </form>}
      </section>
      {mode==='text' && <ReviewCheck/>}
    </>}
    {error && <p className="inspect-warning" role="alert"><AlertCircle size={18}/>{error}</p>}
    {internalId && !historyOnly && <InternalVerification key={internalId+':'+revision} productId={internalId}/>}
    {pending && <p className="inspect-progress" role="status"><Loader2 className="spin" size={20}/>Đang phân tích dữ liệu…</p>}
    <InspectionResult job={job} showAccounts={['admin','engineer'].includes(user?.role)} onReplay={id=>execute(()=>api.post(`${root}/snapshots/${id}/analyze`))}/>
    <section className="inspect-history"><div className="inspect-section-title"><div><span className="inspect-eyebrow">KẾT QUẢ RIÊNG CỦA BẠN</span><h2>{historyOnly?'Lịch sử kiểm tra':'Những lần kiểm tra gần đây'}</h2></div><button className="btn btn-outline" onClick={()=>loadHistory().catch(failure=>setError(failure.message))}>Làm mới</button></div>
      {history.length?history.map(row=><button className="inspect-history-row" key={row.id} onClick={()=>{setJob(row);setInternalId(null);setError('');}}><Clock size={18}/><span><strong>{row.result?.product?.name || (row.platform==='upload'?row.result?.files?.[0]?.name:'Sản phẩm FRD Market') || `Lần kiểm tra #${row.id}`}</strong><small>{platforms[row.platform]} · {new Date(row.created_at).toLocaleString('vi-VN')}</small></span><span>{['queued','running'].includes(row.status)?'Đang xử lý':row.status==='failed'?'Chưa hoàn tất':verdicts[row.result?.summary?.verdict] || 'Xem kết quả'}</span><ArrowRight size={18}/></button>):<p className="inspect-muted">Chưa có lần kiểm tra nào. Chọn một sản phẩm trên FRD Market để bắt đầu.</p>}
      <Link to="/text-history">Xem lịch sử phân tích văn bản</Link>
    </section>
  </div>;
}
