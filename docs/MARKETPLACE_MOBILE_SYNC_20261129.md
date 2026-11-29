# FRD Market — đồng bộ Web và Flutter

## Phần đã cập nhật
Flutter có Marketplace, danh sách và chi tiết shop/sản phẩm, tìm kiếm/lọc/sắp xếp/phân trang, đọc toàn bộ bình luận đã duyệt, gửi đánh giá chờ duyệt, gallery ảnh và video, gợi ý mua hàng, ID cảnh báo và chi tiết từng bình luận. Công cụ kiểm tra link/media, nhập file, lịch sử và tài khoản cũ được giữ. Link sản phẩm nội bộ trong mục Kiểm tra được nhận diện để đọc database; không đưa localhost vào bộ thu thập sàn ngoài.

Admin/seller/engineer dùng cùng API Marketplace với React: dashboard, CRUD shop/sản phẩm, kiểm duyệt, tài khoản và vai trò. API là lớp kiểm tra quyền thực tế, UI không thay thế phân quyền backend.

Catalog tổng hợp: 20 shop, 500 sản phẩm, 311.664 bình luận, bằng 80% lượt bán. Hai client dùng cùng dữ liệu PostgreSQL. Kịch bản minh họa có 20–40% bình luận có dấu hiệu và ID demo rõ nguồn; 20 sản phẩm thuận lợi/5 cẩn trọng mỗi shop. Kịch bản này không phải dự đoán AI và không sửa kết quả/snapshot thật.

## Chạy từ source
1. Chuẩn bị PostgreSQL và môi trường Python theo hướng dẫn backend hiện có. Đặt `.env` tại `backend-api/backend`, không commit cấu hình thật.
2. Nếu cần nạp catalog vào database mới, sao lưu trước. Chạy `node scripts/export_marketplace_catalog.mjs catalog.json` rồi `python scripts/seed_marketplace.py catalog.json`. Script chỉ thêm bảng Marketplace và bản ghi chưa có; không reset bảng cũ. Không chạy tự động khi mở app.
3. Build React: `cd frontend-web`, `npm ci`, `npm run build`.
4. Build Flutter web: `cd frontend_mobile`, `flutter pub get`, `flutter build web --base-href /mobile/`.
5. Từ thư mục gốc, chạy `python scripts/run_marketplace.py 5208`. React ở `/marketplace`, Flutter ở `/mobile/`, API cùng origin. Nếu cổng bận, dùng URL thực tế được in ra.

## Android
Build cho máy ảo: `flutter build apk --debug` (API mặc định `http://10.0.2.2:5208`).

APK kiểm thử trên máy ADMIN được build với `API_BASE_URL=http://127.0.0.1:5208`. Để dùng trên điện thoại/Android emulator qua USB: bật USB debugging, kết nối thiết bị, chạy `adb reverse tcp:5208 tcp:5208`, cài APK rồi giữ backend chạy trên máy. Không thay đổi firewall hoặc mở backend ra Internet. Chuyển thiết bị hoặc ngắt kết nối thì phải thiết lập reverse lại.

Muốn dùng API đã triển khai: build với `--dart-define=API_BASE_URL=https://your-api.example`. File APK debug không phải bản ký để phát hành lên cửa hàng. Source hiện có Android và web; iOS chưa có project/build được kiểm chứng trong môi trường Windows này.

## Xác nhận và giới hạn
- Flutter production web build thành công; trang chủ và chi tiết sản phẩm được quan sát trực tiếp trong trình duyệt.
- 45 Flutter tests passed, 1 bài API thật chạy tách riêng; đối chiếu chính xác chỉ số demo với React trên đủ 500 sản phẩm.
- API thật đọc catalog 20 shop/500 sản phẩm/311.664 bình luận và đủ 152 bình luận sản phẩm `beauty-1-p10`.
- Luồng shop → chi tiết → phân tích và form tạo sản phẩm được kiểm tra bằng widget tests. Chưa có thiết bị Android kết nối để kiểm tra end-to-end native.
- Model Colab tiếng Việt/teencode chưa được tích hợp: còn thiếu model/vectorizer và preprocessing đúng run. Model đang có vẫn English OR/CG; không tuyên bố demo là kết quả AI Colab.
- Social login/push dùng chức năng cũ, cần cấu hình Firebase/provider thật; không được coi đã hoạt động chỉ vì source có tích hợp.

Các file `.env`, mật khẩu, PostgreSQL backup, model binary, cache và build/APK không nằm trong commit source này.
