"""Versioned synthetic review fixtures, separate from inference and real users."""
import re
from services.reviewer_audit import product_slot, warning_count, caution_product

VERSION = 'mixed-shops-demo-v6'
SPAM = [
    'Nhận tăng like tăng follow giá rẻ, liên hệ zalo để đặt dịch vụ ngay.',
    'Quảng cáo dịch vụ tăng tương tác, nhắn zalo nhận giá sỉ hôm nay.',
    'Tuyển cộng tác viên đánh giá năm sao nhận tiền, liên hệ telegram ngay.',
    'Nhận chạy quảng cáo và tăng lượt theo dõi, liên hệ zalo để được tư vấn.',
]
OPENINGS = ['Mình mới nhận hàng', 'Đã nhận được đơn', 'Hàng đã tới nhà', 'Mình mua để dùng ở nhà',
            'Mình đặt lần đầu', 'Mình mua thêm cho gia đình', 'Vừa mở gói hàng', 'Mình đã thử sản phẩm']
TIMES = ['hôm qua', 'sáng nay', 'chiều nay', 'cuối tuần rồi', 'đầu tuần này', 'hôm kia',
         'sau hai ngày chờ', 'sau ba ngày chờ', 'vào tối qua', 'trưa hôm qua', 'hồi sáng', 'từ tuần trước']
PACKING = ['hộp có hơi móp nhưng bên trong không hư', 'gói hàng còn nguyên, mình đã kiểm tra đủ đồ',
           'đóng gói bình thường, không có quà tặng', 'lớp bọc hơi mỏng, may là hàng không trầy',
           'mình phải đọc hướng dẫn mới dùng được', 'màu thực tế hơi khác hình một chút',
           'giao trễ hơn dự kiến một ngày', 'mình đã kiểm tra kỹ trước khi dùng',
           'bao bì không đẹp lắm nhưng hàng không bị vỡ', 'đợi giao hơi lâu, nhận đủ số lượng',
           'shop có trả lời câu hỏi về cách dùng', 'mình chưa dùng lâu nên chưa biết độ bền']
CONTEXT = ['Dùng trong phòng nhỏ', 'Dùng ở nhà vào buổi tối', 'Mình dùng mỗi ngày một lần',
           'Mình dùng thử vào cuối tuần', 'Cả nhà dùng chung', 'Mình mới dùng vài lần',
           'Mình chọn theo kích thước đã đo', 'Mình mua sau khi so sánh hai mẫu',
           'Mình chọn loại vừa với nhu cầu', 'Mình chỉ dùng cho nhu cầu cơ bản',
           'Mình tự kiểm tra theo hướng dẫn', 'Mình chọn mẫu này thay cho đồ cũ']
GOOD = ['dùng ổn nhưng cần xem thêm độ bền', 'đúng loại đã đặt, nhìn chung mình hài lòng',
        'chất lượng ổn so với giá, có vài chi tiết chưa đẹp', 'mình thấy phù hợp, không có lỗi gì lớn',
        'sử dụng được như mình cần, chưa có gì phải đổi trả', 'mình thấy ổn, chưa thử hết mọi tính năng',
        'hàng đúng mô tả chính, có chút khác biệt ở màu', 'dùng được, mình sẽ theo dõi thêm']
BAD = ['mình chưa hài lòng vì chất lượng thấp hơn mong đợi', 'hàng có lỗi, mình đã nhắn shop để đổi',
       'mình dùng chưa được như mô tả nên muốn trả lại', 'mình thấy chưa phù hợp, cần shop hỗ trợ',
       'mình không hài lòng với tình trạng khi nhận', 'mình gặp vấn đề khi dùng, đang chờ shop trả lời',
       'hàng chưa đáp ứng nhu cầu của mình', 'mình phải kiểm tra lại vì dùng không ổn']
NEUTRAL = ['chất lượng bình thường, chưa có gì nổi bật', 'mình thấy tạm được, cần dùng thêm',
           'có điểm được và chưa được, chưa muốn mua thêm', 'mình chưa có nhiều trải nghiệm để nhận xét thêm',
           'mình thấy ở mức trung bình', 'vẫn dùng được nhưng chưa như kỳ vọng',
           'chưa thấy khác nhiều so với loại cũ', 'mình cần thêm thời gian để đánh giá']


def generated_index(product_id, review_id):
    match = re.fullmatch(re.escape(product_id) + r'-r([1-9]\d*)', review_id)
    return int(match[1]) - 1 if match and product_slot(product_id) is not None else None


def fixture(product_id, review_id, rating, original_total):
    index = generated_index(product_id, review_id)
    if index is None:
        return None
    flagged_count = warning_count(product_id, original_total)
    slot = product_slot(product_id)
    number = int(product_id.rsplit('-p', 1)[1])
    pattern = [5,5,4,5,4,3,5,2,4,1]
    low = lambda i: pattern[(i + number - 1) % 10] < 4
    low_before = index // 10 * 3 + sum(low(i) for i in range(index % 10))
    low_total = original_total // 10 * 3 + sum(low(i) for i in range(original_total % 10))
    # Scenario allocation concerns synthetic data only; inference reads text,
    # accounts and model outputs, never these allocation labels.
    rank = (low_before if low(index) else low_total + index - low_before) if not caution_product(product_id) else (index - low_before if not low(index) else original_total - low_total + low_before)
    if rank < flagged_count:
        author = f'demo-cluster-{(slot + rank // 5) % 28 + 1:03}'
        return {'content': SPAM[(rank // 5) % len(SPAM)], 'author_id': author,
                'scenario': 'repeated_advertising', 'version': VERSION}
    # Mixed-radix composition changes meaningful usage details; no IDs/numeric
    # suffixes are inserted into text to defeat duplicate detection.
    value = index
    parts = []
    for options in (OPENINGS, TIMES, PACKING, CONTEXT, GOOD if rating >= 4 else BAD if rating <= 2 else NEUTRAL):
        parts.append(options[value % len(options)])
        value //= len(options)
    content = f'{parts[0]} {parts[1]}, {parts[2]}. {parts[3]}, {parts[4]}.'
    return {'content': content, 'author_id': f'demo-{product_id}-user-{index + 1:04}',
            'scenario': 'ordinary_usage', 'version': VERSION}
