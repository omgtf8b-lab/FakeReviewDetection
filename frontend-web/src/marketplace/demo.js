import { catalogVersion, createMarketCatalog, marketCategories } from './catalogSeed.js';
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

export const categories = marketCategories;
export const illustrations = {
  headphones: 'Tai nghe', keyboard: 'Bàn phím', bottle: 'Bình giữ nhiệt',
  lamp: 'Đèn bàn', bag: 'Túi vải', speaker: 'Loa', appliance: 'Gia dụng', shirt: 'Thời trang', cosmetic: 'Làm đẹp', fridge: 'Điện lạnh',
};

const baseUsers = [
    { id: 'admin-demo', name: 'Minh Anh', email: 'admin@market.example', role: 'SUPER_ADMIN', status: 'active' },
    { id: 'owner-demo', name: 'Quốc Bảo', email: 'bao@market.example', role: 'SHOP_OWNER', status: 'active' },
    { id: 'owner-living', name: 'Phương Linh', email: 'linh@market.example', role: 'SHOP_OWNER', status: 'active' },
    { id: 'mod-demo', name: 'Thanh Hà', email: 'ha@market.example', role: 'MODERATOR', status: 'active' },
    { id: 'customer-demo', name: 'An Nguyễn', email: 'an@market.example', role: 'CUSTOMER', status: 'active' },
  ];

export const labels = {
  active: 'Hoạt động', inactive: 'Tạm ẩn', pending: 'Chờ duyệt',
  approved: 'Đã duyệt', rejected: 'Đã ẩn',
};

export const money = (value) => new Intl.NumberFormat('vi-VN', {
  style: 'currency', currency: 'VND',
}).format(value);

export const demoKey = 'frd-marketplace-demo-v1';
const catalog = createMarketCatalog();
export const initialDemo = { ...catalog, users: [...baseUsers, ...catalog.users] };
const baselineReviews = new Map(initialDemo.reviews.map(review => [review.id, review]));

export function saveDemo(data) {
  const present = new Set(data.reviews.map(review => review.id));
  const changes = data.reviews.filter(review => baselineReviews.get(review.id) !== review);
  const deletedReviews = initialDemo.reviews.filter(review => !present.has(review.id)).map(review => review.id);
  localStorage.setItem(demoKey, JSON.stringify({
    ...data, catalogVersion, reviews: changes, deletedReviews,
  }));
}

export function loadDemo() {
  try {
    const saved = JSON.parse(localStorage.getItem(demoKey));
    if (!saved || !Object.keys(initialDemo).every(key => Array.isArray(saved[key]))) return initialDemo;
    if (saved.catalogVersion === catalogVersion) {
      const deleted = new Set(saved.deletedReviews || []);
      const changed = new Map(saved.reviews.map(review => [review.id, review]));
      return {
        ...saved,
        reviews: [...saved.reviews, ...initialDemo.reviews.filter(review => !deleted.has(review.id) && !changed.has(review.id))],
      };
    }
    // Add the catalog once, preserving saved entities, edits and relationships.
    return Object.fromEntries(Object.keys(initialDemo).map(key => {
      const savedIds = new Set(saved[key].map(item => item.id));
      return [key, [...saved[key], ...initialDemo[key].filter(item => !savedIds.has(item.id))]];
    }));
  } catch {
    return initialDemo;
  }
}
