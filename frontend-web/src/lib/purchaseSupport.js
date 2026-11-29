export function purchaseSupportView(result) {
  const p=result?.purchase_support;
  if(!p)return {available:false,score:null,conclusion:'Bản lưu chưa có chỉ số hỗ trợ mua. Hãy phân tích lại bản lưu để cập nhật.'};
  const usable=['CONSIDER','REVIEW_MORE','CAUTION'].includes(p.status) && Number.isFinite(p.score) && p.score>=0 && p.score<=100;
  return {available:true,...p,score:usable?p.score:null};
}
export const reviewGroupLabel = value => ({low_signals:'Không phát hiện dấu hiệu đáng ngờ',suspected_spam:'Có dấu hiệu đáng ngờ',uncertain:'Chưa đủ căn cứ'}[value]||'Chưa phân nhóm');
export const sentimentLabel = value => ({positive:'Tích cực',neutral:'Trung lập',negative:'Tiêu cực',unassessed:'Chưa có thông tin thái độ'}[value]||'Chưa có thông tin thái độ');