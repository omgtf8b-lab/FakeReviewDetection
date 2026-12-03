// Synthetic fixtures v3; inference never reads scenario labels.
const SPAM = ["Nhận tăng like tăng follow giá rẻ, liên hệ zalo để đặt dịch vụ ngay.", "Quảng cáo dịch vụ tăng tương tác, nhắn zalo nhận giá sỉ hôm nay.", "Tuyển cộng tác viên đánh giá năm sao nhận tiền, liên hệ telegram ngay.", "Nhận chạy quảng cáo và tăng lượt theo dõi, liên hệ zalo để được tư vấn."];
const OPENINGS = ["Mình mới nhận hàng", "Đã nhận được đơn", "Hàng đã tới nhà", "Mình mua để dùng ở nhà", "Mình đặt lần đầu", "Mình mua thêm cho gia đình", "Vừa mở gói hàng", "Mình đã thử sản phẩm"];
const TIMES = ["hôm qua", "sáng nay", "chiều nay", "cuối tuần rồi", "đầu tuần này", "hôm kia", "sau hai ngày chờ", "sau ba ngày chờ", "vào tối qua", "trưa hôm qua", "hồi sáng", "từ tuần trước"];
const PACKING = ["hộp có hơi móp nhưng bên trong không hư", "gói hàng còn nguyên, mình đã kiểm tra đủ đồ", "đóng gói bình thường, không có quà tặng", "lớp bọc hơi mỏng, may là hàng không trầy", "mình phải đọc hướng dẫn mới dùng được", "màu thực tế hơi khác hình một chút", "giao trễ hơn dự kiến một ngày", "mình đã kiểm tra kỹ trước khi dùng", "bao bì không đẹp lắm nhưng hàng không bị vỡ", "đợi giao hơi lâu, nhận đủ số lượng", "shop có trả lời câu hỏi về cách dùng", "mình chưa dùng lâu nên chưa biết độ bền"];
const CONTEXT = ["Dùng trong phòng nhỏ", "Dùng ở nhà vào buổi tối", "Mình dùng mỗi ngày một lần", "Mình dùng thử vào cuối tuần", "Cả nhà dùng chung", "Mình mới dùng vài lần", "Mình chọn theo kích thước đã đo", "Mình mua sau khi so sánh hai mẫu", "Mình chọn loại vừa với nhu cầu", "Mình chỉ dùng cho nhu cầu cơ bản", "Mình tự kiểm tra theo hướng dẫn", "Mình chọn mẫu này thay cho đồ cũ"];
const GOOD = ["dùng ổn nhưng cần xem thêm độ bền", "đúng loại đã đặt, nhìn chung mình hài lòng", "chất lượng ổn so với giá, có vài chi tiết chưa đẹp", "mình thấy phù hợp, không có lỗi gì lớn", "sử dụng được như mình cần, chưa có gì phải đổi trả", "mình thấy ổn, chưa thử hết mọi tính năng", "hàng đúng mô tả chính, có chút khác biệt ở màu", "dùng được, mình sẽ theo dõi thêm"];
const BAD = ["mình chưa hài lòng vì chất lượng thấp hơn mong đợi", "hàng có lỗi, mình đã nhắn shop để đổi", "mình dùng chưa được như mô tả nên muốn trả lại", "mình thấy chưa phù hợp, cần shop hỗ trợ", "mình không hài lòng với tình trạng khi nhận", "mình gặp vấn đề khi dùng, đang chờ shop trả lời", "hàng chưa đáp ứng nhu cầu của mình", "mình phải kiểm tra lại vì dùng không ổn"];
const NEUTRAL = ["chất lượng bình thường, chưa có gì nổi bật", "mình thấy tạm được, cần dùng thêm", "có điểm được và chưa được, chưa muốn mua thêm", "mình chưa có nhiều trải nghiệm để nhận xét thêm", "mình thấy ở mức trung bình", "vẫn dùng được nhưng chưa như kỳ vọng", "chưa thấy khác nhiều so với loại cũ", "mình cần thêm thời gian để đánh giá"];
const warningShops = new Set(["beauty-3", "cooling-1", "fashion-1", "home-2", "home-6"]);
export function cautionProductCount(shopId) {
  if(warningShops.has(shopId)) return 7;
  const [sector,number]=shopId.split('-');
  return 1+(['home','fashion','beauty','cooling'].indexOf(sector)+Number(number))%3;
}
export function fixtureContent(productId, index, rating, total) {
  const [,shop,part] = productId.split('-');
  const number = Number(part.slice(1));
  const caution = number > 25-cautionProductCount(productId.split('-p')[0]);
  const percent = caution ? 35 + (number + Number(shop)) % 6 : 20 + (number + Number(shop)) % 10;
  const flags = Math.min(Math.floor(total * .4), Math.max(Math.ceil(total * .2), Math.floor(total * percent / 100 + .5)));
  const pattern=[5,5,4,5,4,3,5,2,4,1];
  const low=i=>pattern[(i+number-1)%10]<4;
  const tail=n=>Array.from({length:n%10},(_,i)=>Number(low(i))).reduce((a,b)=>a+b,0);
  const before=Math.floor(index/10)*3+tail(index), lowTotal=Math.floor(total/10)*3+tail(total);
  const rank=!caution ? (low(index)?before:lowTotal+index-before) : (!low(index)?index-before:total-lowTotal+before);
  if(rank < flags) return SPAM[Math.floor(rank / 5) % SPAM.length];
  let value = index;
  const parts = [OPENINGS,TIMES,PACKING,CONTEXT,rating >= 4 ? GOOD : rating <= 2 ? BAD : NEUTRAL].map(options => {
    const selected = options[value % options.length]; value = Math.floor(value / options.length); return selected;
  });
  return `${parts[0]} ${parts[1]}, ${parts[2]}. ${parts[3]}, ${parts[4]}.`;
}
