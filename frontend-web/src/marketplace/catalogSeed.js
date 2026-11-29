export const marketCategories = ['Gia dụng', 'Thời trang', 'Làm đẹp', 'Điện lạnh'];

const groups = [
  {
    category: 'Gia dụng', prefix: 'home', shops: ['An Gia Living', 'Bếp Nhà Việt', 'Mộc Home', 'Tiện Ích 365', 'Nhà Xinh Store'],
    products: ['Nồi chiên không dầu 6L', 'Bộ nồi inox 3 đáy', 'Máy hút bụi cầm tay', 'Máy xay sinh tố đa năng', 'Ấm siêu tốc 1.8L', 'Chảo chống dính 28cm', 'Bộ hộp bảo quản 5 món', 'Bình giữ nhiệt 750ml', 'Kệ gia vị 3 tầng', 'Bộ dao nhà bếp', 'Thớt kháng khuẩn', 'Nồi cơm điện 1.8L', 'Máy ép trái cây', 'Cân nhà bếp điện tử', 'Hộp cơm giữ nhiệt', 'Bộ bát sứ 12 món', 'Giá úp bát', 'Thùng rác cảm ứng', 'Bộ lau nhà xoay', 'Kệ giày 4 tầng', 'Hộp đựng gạo 10kg', 'Máy đánh trứng', 'Bình lọc nước 3L', 'Túi hút chân không', 'Đèn ngủ để bàn'],
    prices: [1890000, 1290000, 2190000, 890000, 359000],
    notes: ['Dễ vệ sinh, phù hợp sử dụng trong căn bếp gia đình.', 'Thiết kế gọn, có hướng dẫn sử dụng kèm theo.', 'Chất liệu chắc chắn, dễ bảo quản sau khi dùng.'],
    positives: ['Dễ vệ sinh sau khi sử dụng', 'Kích thước vừa với bếp nhà mình', 'Dùng hằng ngày thuận tiện', 'Đóng gói có lớp bảo vệ khá kỹ'],
    negatives: ['Hướng dẫn còn ít hình minh họa', 'Màu thực tế hơi khác ảnh', 'Hộp giao tới bị móp một góc', 'Cần thêm thông tin kích thước chi tiết'],
    art: 'appliance',
  },
  {
    category: 'Thời trang', prefix: 'fashion', shops: ['Luna Fashion', 'Urban Outfit', 'Nắng Boutique', 'Phố Style', 'Everyday Wear'],
    products: ['Áo thun cotton unisex', 'Quần jeans ống rộng', 'Váy midi xếp ly', 'Áo sơ mi linen', 'Giày sneaker tối giản', 'Áo polo nam', 'Quần short kaki', 'Áo khoác nhẹ', 'Chân váy chữ A', 'Túi đeo chéo', 'Áo cardigan', 'Quần tây dáng suông', 'Đầm hoa tay ngắn', 'Dép sandal', 'Mũ lưỡi trai', 'Thắt lưng da', 'Tất cotton 5 đôi', 'Áo len cổ tròn', 'Quần jogger', 'Bộ đồ mặc nhà', 'Áo blazer', 'Khăn choàng', 'Túi tote canvas', 'Áo chống nắng', 'Quần legging thể thao'],
    prices: [199000, 459000, 389000, 329000, 699000],
    notes: ['Thiết kế dễ phối đồ cho sinh hoạt hằng ngày.', 'Có bảng kích thước để lựa chọn trước khi đặt.', 'Kiểu dáng tối giản, phù hợp nhiều phong cách.'],
    positives: ['Đường may đều và gọn', 'Mặc lên vừa với số đo đã chọn', 'Chất liệu thoải mái khi mặc', 'Màu phối dễ kết hợp với đồ khác'],
    negatives: ['Form hơi rộng hơn mình dự tính', 'Màu ngoài sáng hơn trong ảnh', 'Muốn bảng kích thước chi tiết hơn', 'Vải hơi mỏng so với kỳ vọng'],
    art: 'shirt',
  },
  {
    category: 'Làm đẹp', prefix: 'beauty', shops: ['Glow Beauty', 'Mộc Cosmetics', 'Bloom Care', 'Lumi Skin', 'Pure Beauty'],
    products: ['Sữa rửa mặt dịu nhẹ 150ml', 'Kem dưỡng ẩm 50ml', 'Kem chống nắng SPF50', 'Serum cấp ẩm 30ml', 'Son dưỡng có màu', 'Nước tẩy trang 400ml', 'Toner cân bằng 200ml', 'Mặt nạ dưỡng ẩm 10 miếng', 'Dầu gội 500ml', 'Dầu xả 500ml', 'Sữa tắm 600ml', 'Kem dưỡng tay 75ml', 'Son lì mềm môi', 'Phấn phủ kiềm dầu', 'Chì kẻ mày', 'Mascara chống lem', 'Bộ cọ trang điểm', 'Bông tẩy trang 200 miếng', 'Tinh dầu dưỡng tóc', 'Tẩy da chết body', 'Xịt khoáng 150ml', 'Kem nền tự nhiên', 'Máy rửa mặt silicone', 'Gương trang điểm LED', 'Nước hoa mini 10ml'],
    prices: [189000, 359000, 279000, 429000, 129000],
    notes: ['Đọc thành phần, hướng dẫn và hạn sử dụng trên bao bì.', 'Bảo quản nơi khô ráo, tránh ánh nắng trực tiếp.', 'Chọn sản phẩm phù hợp với nhu cầu chăm sóc cá nhân.'],
    positives: ['Bao bì kín và dễ lấy sản phẩm', 'Kết cấu dễ sử dụng', 'Dung tích phù hợp mang theo', 'Có tem và thông tin trên bao bì rõ ràng'],
    negatives: ['Mùi hơi đậm với sở thích của mình', 'Nắp hơi khó mở lần đầu', 'Cần ghi rõ hơn cách bảo quản', 'Chai nhỏ hơn mình hình dung'],
    art: 'cosmetic',
  },
  {
    category: 'Điện lạnh', prefix: 'cooling', shops: ['Điện Lạnh An Phát', 'Cool Home', 'Bắc Nam Cooling', 'Điện Máy Minh Tâm', 'Fresh Air Store'],
    products: ['Máy lạnh Inverter 1HP', 'Tủ lạnh Inverter 300L', 'Máy giặt cửa trước 9kg', 'Tủ đông 200L', 'Máy lọc không khí', 'Máy lạnh Inverter 1.5HP', 'Máy lạnh Inverter 2HP', 'Tủ lạnh ngăn đá dưới 350L', 'Tủ lạnh mini 90L', 'Máy giặt cửa trên 8kg', 'Máy giặt cửa trước 10kg', 'Máy sấy quần áo 8kg', 'Máy hút ẩm 12L', 'Quạt điều hòa 30L', 'Quạt đứng inverter', 'Máy nước nóng trực tiếp', 'Bình nóng lạnh 20L', 'Máy làm mát không khí', 'Tủ mát 250L', 'Tủ đông 300L', 'Máy lọc nước nóng lạnh', 'Quạt treo tường', 'Máy lạnh di động', 'Máy tạo độ ẩm', 'Quạt tháp điều khiển từ xa'],
    prices: [7490000, 8990000, 9290000, 5490000, 3290000],
    notes: ['Kiểm tra kích thước vị trí lắp đặt trước khi mua.', 'Tham khảo công suất và hướng dẫn vận hành theo model.', 'Lựa chọn thiết bị theo diện tích phòng và nhu cầu sử dụng.'],
    positives: ['Thiết bị chạy khá êm khi dùng', 'Kích thước phù hợp vị trí lắp đặt', 'Điều khiển dễ thao tác', 'Nhân viên giao hàng liên hệ trước'],
    negatives: ['Phần hướng dẫn lắp đặt cần rõ hơn', 'Cần ghi riêng phụ kiện đi kèm', 'Lịch giao hàng chậm hơn dự kiến', 'Muốn có thông tin bảo hành chi tiết hơn'],
    art: 'fridge',
  },
];

const cities = ['TP. Hồ Chí Minh', 'Hà Nội', 'Đà Nẵng', 'Cần Thơ', 'Hải Phòng'];
const names = ['Minh Anh', 'Quốc Bảo', 'Phương Linh', 'Thanh Hà', 'Hải Nam', 'Thùy Vy', 'Tuấn Lê', 'Gia Hân', 'Ngọc Mai', 'Đức Huy', 'Khánh An', 'Hoàng Phúc'];
export const catalogVersion = 2;

export function createMarketCatalog() {
  const shops = [];
  const products = [];
  const reviews = [];
  const users = [];
  groups.forEach((group, groupIndex) => {
    group.shops.forEach((name, shopIndex) => {
      const shopId = group.prefix + '-' + (shopIndex + 1);
      const ownerId = 'owner-' + shopId;
      const sequence = groupIndex * 5 + shopIndex;
      users.push({ id: ownerId, name: names[sequence % names.length], email: ownerId + '@market.example', role: 'SHOP_OWNER', status: 'active' });
      shops.push({
        id: shopId, name, category: group.category, city: cities[shopIndex], email: shopId + '@market.example',
        description: name + ' chuyên các sản phẩm ' + group.category.toLocaleLowerCase('vi') + ' phục vụ nhu cầu hằng ngày.',
        ownerId, status: 'active', data_kind: 'synthetic',
      });
      group.products.forEach((name, productIndex) => {
        const id = shopId + '-p' + (productIndex + 1);
        const bestseller = productIndex < 5;
        const sold = bestseller ? 2010 + sequence * 70 + productIndex * 170 : 180 + ((sequence + productIndex) % 9) * 10;
        const reviewCount = sold * 8 / 10;
        const product = {
          id, shopId, name: name + ' ' + String.fromCharCode(65 + shopIndex) + (productIndex + 1),
          category: group.category, price: group.prices[productIndex % 5] + shopIndex * 10000,
          stock: 30 + productIndex * 3, sold, bestseller, reviewCount, status: 'active', art: group.art,
          description: group.notes[productIndex % group.notes.length], data_kind: 'synthetic',
        };
        products.push(product);
        for (let index = 0; index < reviewCount; index += 1) {
          const rating = [5, 5, 4, 5, 4, 3, 5, 2, 4, 1][(index + productIndex) % 10];
          const observations = rating >= 4 ? group.positives : group.negatives;
          const content = observations[index % observations.length] + '. ' +
            (index % 3 === 0 ? 'Mình đã dùng ' + (index % 21 + 1) + ' ngày và ghi lại cảm nhận này.' :
              index % 3 === 1 ? 'Mình chọn ' + name.toLocaleLowerCase('vi') + ' sau khi xem thông tin sản phẩm.' :
                'Đây là trải nghiệm ở lần đặt thứ ' + (index % 4 + 1) + ' của mình.');
          reviews.push({
            id: id + '-r' + (index + 1), productId: id, author: names[index % names.length] + ' ' + (index + 1),
            userId: 'customer-' + id + '-' + index, rating, content, source: 'internal_demo', data_kind: 'synthetic',
            status: 'approved', date: '2026-11-' + String(1 + index % 19).padStart(2, '0'),
          });
        }
      });
    });
  });
  return { users, shops, products, reviews };
}
