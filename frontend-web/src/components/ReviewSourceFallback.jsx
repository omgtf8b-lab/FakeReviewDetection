import React from 'react';
import { productBrowserUrl } from '../lib/productBrowserUrl';

export default function ReviewSourceFallback({url,onImport}) {
  const target=productBrowserUrl(url);
  return <section className="inspect-warning inspect-source-fallback" aria-label="Nguồn review dự phòng">
    <h3>Chưa đọc được review? Tiếp tục bằng Chrome Reader</h3>
    <ol><li>{target?<a href={target} target="_blank" rel="noopener noreferrer">Mở đúng trang sản phẩm trên Chrome</a>:'Mở trang sản phẩm trên Chrome.'} rồi mở mục Đánh giá.</li>
      <li>Chỉ đọc nội dung bạn được phép xem. Tải thêm bình luận trên trang rồi bấm tiện ích; bật phiên Reader để giữ dữ liệu qua nhiều lần mở popup. Nếu có ID, có thể bật tự đọc khi bạn chuyển trang; mục tiêu 1.000 review thực nhận, không bảo đảm nguồn cho phép đủ. Không vượt CAPTCHA.</li>
      <li>Tải JSON từ tiện ích rồi nhập ngay bên dưới. Có thể dùng CSV theo mẫu; hệ thống sẽ ghi đây là dữ liệu nhập, không phải lần thu thập live.</li></ol>
    <p><a href="/browser-reader.zip" download>Tải Chrome Reader</a> · <a href="/browser-reader-guide.html" target="_blank" rel="noreferrer">Hướng dẫn cài</a> · <a href="/review-import.example.csv" download>Mẫu CSV minh họa</a></p>
    {onImport&&<label>Nhập review CSV hoặc JSON<input type="file" accept=".csv,.json,text/csv,application/json" onChange={e=>onImport(e.target.files[0])}/></label>}
    <p>Tiện ích không gửi cookie/token. Thiếu ID nguồn sẽ được ghi rõ; chưa xác minh độc lập dữ liệu do người dùng nhập.</p>
  </section>;
}
