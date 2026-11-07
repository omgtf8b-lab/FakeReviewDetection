export const roles = {
  SUPER_ADMIN: 'Toàn quyền quản trị Marketplace',
  SHOP_OWNER: 'Quản lý shop và sản phẩm được giao',
  MODERATOR: 'Kiểm duyệt bình luận',
  CUSTOMER: 'Xem sản phẩm và gửi đánh giá',
};

export const sources = {
  internal_demo: 'Nội bộ',
  marketplace_import: 'Nhập từ sàn',
  external_reader: 'Chrome Reader',
};

export const categories = ['Công nghệ', 'Góc làm việc', 'Đời sống'];
export const illustrations = {
  headphones: 'Tai nghe', keyboard: 'Bàn phím', bottle: 'Bình giữ nhiệt',
  lamp: 'Đèn bàn', bag: 'Túi vải', speaker: 'Loa',
};

export const initialDemo = {
  users: [
    { id: 'admin-demo', name: 'Minh Anh', email: 'admin@market.example', role: 'SUPER_ADMIN', status: 'active' },
    { id: 'owner-demo', name: 'Quốc Bảo', email: 'bao@market.example', role: 'SHOP_OWNER', status: 'active' },
    { id: 'owner-living', name: 'Phương Linh', email: 'linh@market.example', role: 'SHOP_OWNER', status: 'active' },
    { id: 'mod-demo', name: 'Thanh Hà', email: 'ha@market.example', role: 'MODERATOR', status: 'active' },
    { id: 'customer-demo', name: 'An Nguyễn', email: 'an@market.example', role: 'CUSTOMER', status: 'active' },
  ],
  shops: [
    { id: 'studio-north', name: 'Studio North', description: 'Thiết bị công nghệ gọn gàng cho nhịp sống mỗi ngày.', city: 'TP. Hồ Chí Minh', email: 'north@market.example', ownerId: 'owner-demo', status: 'active' },
    { id: 'moc-living', name: 'Mộc Living', description: 'Đồ dùng tinh giản cho một không gian sống dễ chịu.', city: 'Đà Nẵng', email: 'moc@market.example', ownerId: 'owner-living', status: 'active' },
    { id: 'goc-nha', name: 'Góc Nhà', description: 'Phụ kiện hằng ngày với chất liệu và màu sắc tự nhiên.', city: 'Hà Nội', email: 'gocnha@market.example', ownerId: 'owner-living', status: 'active' },
  ],
  products: [
    { id: 'airwave-s1', shopId: 'studio-north', name: 'Tai nghe Airwave S1', category: 'Công nghệ', price: 1290000, stock: 24, status: 'active', art: 'headphones', description: 'Tai nghe không dây với đệm tai mềm, thiết kế gập gọn và điều khiển trực tiếp trên chụp tai.' },
    { id: 'folio-68', shopId: 'studio-north', name: 'Bàn phím Folio 68', category: 'Góc làm việc', price: 890000, stock: 18, status: 'active', art: 'keyboard', description: 'Bố cục 68 phím nhỏ gọn với phối màu kem và xanh, phù hợp với bàn làm việc có diện tích hạn chế.' },
    { id: 'moc-500', shopId: 'moc-living', name: 'Bình giữ nhiệt Mộc 500', category: 'Đời sống', price: 329000, stock: 32, status: 'active', art: 'bottle', description: 'Bình dung tích 500 ml, thân inox và nắp vặn chắc tay, dễ mang theo khi đi học hoặc đi làm.' },
    { id: 'linen-desk', shopId: 'moc-living', name: 'Đèn bàn Linen', category: 'Góc làm việc', price: 549000, stock: 9, status: 'active', art: 'lamp', description: 'Đèn bàn ánh sáng ấm với chân đế nhỏ gọn và chụp đèn màu kem.' },
    { id: 'daylight', shopId: 'goc-nha', name: 'Túi canvas Daylight', category: 'Đời sống', price: 219000, stock: 42, status: 'active', art: 'bag', description: 'Túi canvas nhẹ có ngăn nhỏ bên trong, phù hợp để mang sách và vật dụng cá nhân.' },
    { id: 'pocket-beat', shopId: 'studio-north', name: 'Loa Pocket Beat', category: 'Công nghệ', price: 690000, stock: 15, status: 'active', art: 'speaker', description: 'Loa Bluetooth nhỏ gọn, dễ đặt trên bàn hoặc mang theo trong balô.' },
  ],
  reviews: [
    { id: 'r-1', productId: 'airwave-s1', author: 'An Nguyễn', rating: 5, content: 'Đệm tai mềm, mình đeo hơn một giờ vẫn thoải mái. Kết nối với laptop ổn định.', source: 'internal_demo', status: 'approved', date: '2026-11-05' },
    { id: 'r-2', productId: 'airwave-s1', author: 'Gia Hân', rating: 4, content: 'Hộp gọn và dễ mang theo. Mình muốn phần hướng dẫn kết nối chi tiết hơn.', source: 'internal_demo', status: 'approved', date: '2026-11-04' },
    { id: 'r-3', productId: 'folio-68', author: 'Hải Nam', rating: 4, content: 'Bố cục phím hợp với bàn nhỏ. Cần vài ngày để quen vị trí phím điều hướng.', source: 'internal_demo', status: 'approved', date: '2026-11-03' },
    { id: 'r-4', productId: 'moc-500', author: 'Thùy Vy', rating: 5, content: 'Nắp kín và bình vừa ngăn bên hông balô. Màu nhìn gần giống ảnh minh họa.', source: 'internal_demo', status: 'pending', date: '2026-11-06' },
    { id: 'r-5', productId: 'linen-desk', author: 'Tuấn Lê', rating: 3, content: 'Ánh sáng dễ chịu. Dây nguồn hơi ngắn so với cách mình bố trí bàn.', source: 'internal_demo', status: 'pending', date: '2026-11-05' },
  ],
};

export const labels = {
  active: 'Hoạt động', inactive: 'Tạm ẩn', pending: 'Chờ duyệt',
  approved: 'Đã duyệt', rejected: 'Đã ẩn',
};

export const money = (value) => new Intl.NumberFormat('vi-VN', {
  style: 'currency', currency: 'VND',
}).format(value);

export const demoKey = 'frd-marketplace-demo-v1';
export function loadDemo() {
  try {
    const saved = JSON.parse(localStorage.getItem(demoKey));
    if (saved && Object.keys(initialDemo).every((key) => Array.isArray(saved[key]))) return saved;
  } catch {
    // The demo still works for this session when browser storage is unavailable.
  }
  return initialDemo;
}
