import { api } from '../lib/api';

export const marketRoot = '/api/marketplace';
const allowed = {
  shops: ['name', 'category', 'city', 'email', 'description', 'ownerId', 'status'],
  products: ['name', 'shopId', 'category', 'price', 'stock', 'description', 'art', 'image', 'status'],
  reviews: ['productId', 'content', 'rating'],
  users: ['name', 'email', 'role', 'status', 'password'],
};

export async function saveEntity(section, item, exists) {
  const body = Object.fromEntries(allowed[section].filter(key => item[key] !== undefined && !(key === 'password' && !item[key])).map(key => [key, item[key]]));
  return exists ? api.put(marketRoot + '/' + section + '/' + item.id, body) : api.post(marketRoot + '/' + section, body);
}

export async function readProductReviews(productId, source) {
  const rows = [];
  for (let page = 1; page <= 100; page += 1) {
    const result = await api.get(marketRoot + '/reviews', { product_id: productId, source, page, page_size: 200 });
    rows.push(...result.items);
    if (rows.length >= result.total) return rows;
  }
  throw new Error('Sản phẩm vượt giới hạn 20.000 bình luận mỗi lần đọc.');
}
