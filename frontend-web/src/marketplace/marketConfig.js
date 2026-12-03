export const roles = {
  SUPER_ADMIN: 'Cấp 1 · Toàn quyền quản trị Marketplace',
  SHOP_OWNER: 'Cấp 2 · Quản lý shop và sản phẩm được giao',
  MODERATOR: 'Cấp 2 · Kiểm duyệt bình luận',
  CUSTOMER: 'Xem sản phẩm và gửi đánh giá',
};

export const sources = {
  internal_demo: 'Nội bộ',
};

export const categories = ['Gia dụng', 'Thời trang', 'Làm đẹp', 'Điện lạnh'];
export const illustrations = {
  headphones: 'Tai nghe', keyboard: 'Bàn phím', bottle: 'Bình giữ nhiệt',
  lamp: 'Đèn bàn', bag: 'Túi vải', speaker: 'Loa', appliance: 'Gia dụng', shirt: 'Thời trang', cosmetic: 'Làm đẹp', fridge: 'Điện lạnh',
};

export const labels = {
  active: 'Hoạt động', inactive: 'Tạm ẩn', pending: 'Chờ duyệt',
  approved: 'Đã duyệt', rejected: 'Đã ẩn',
};

export const money = (value) => new Intl.NumberFormat('vi-VN', {
  style: 'currency', currency: 'VND',
}).format(value);
