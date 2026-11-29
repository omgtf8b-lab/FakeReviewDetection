export function reviewQualityMessage(flag) {
  return {label_only_text:'Chỉ có nhãn thuộc tính; chưa đủ nội dung review để phân tích.',
    small_image_url_hint:'Ảnh có gợi ý kích thước rất nhỏ; không dùng làm bằng chứng ảnh review trùng.'}[flag]
    || 'Có giới hạn chất lượng dữ liệu trích xuất; cần đối chiếu nguồn.';
}
