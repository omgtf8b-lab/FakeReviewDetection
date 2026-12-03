import 'package:flutter/material.dart';

import '../services/auth_state.dart';
import '../screens/login_screen.dart';
import '../screens/workspace_screen.dart';
import 'market_api.dart';
import 'market_media.dart';
import 'market_reviewer_audit.dart';
import 'market_screens.dart';

const roleNames = {
  'SUPER_ADMIN': 'Cấp 1 · Quản trị viên',
  'SHOP_OWNER': 'Cấp 2 · Chủ cửa hàng',
  'MODERATOR': 'Cấp 2 · Kiểm duyệt viên',
  'CUSTOMER': 'Khách hàng',
};
const statusNames = {
  'active': 'Hoạt động',
  'inactive': 'Tạm ẩn',
  'pending': 'Chờ duyệt',
  'approved': 'Đã duyệt',
  'rejected': 'Đã ẩn',
};

class MarketAdminScreen extends StatefulWidget {
  const MarketAdminScreen({super.key});
  @override
  State<MarketAdminScreen> createState() => _MarketAdminScreenState();
}

class _MarketAdminScreenState extends State<MarketAdminScreen> {
  Json? catalog;
  List<Json> reviewRows = [];
  String section = 'dashboard', status = '', query = '';
  int page = 1, total = 0;
  Object? error;
  bool busy = false;
  String get role => AuthState.instance.currentUser?.role ?? '';
  bool get admin => role == 'admin';
  bool get staff => ['admin', 'engineer'].contains(role);
  @override
  void initState() {
    super.initState();
    AuthState.instance.addListener(_changed);
    _load();
  }

  @override
  void dispose() {
    AuthState.instance.removeListener(_changed);
    super.dispose();
  }

  void _changed() {
    if (mounted) {
      setState(() {
        catalog = null;
        section = 'dashboard';
      });
      _load();
    }
  }

  Future<void> _load() async {
    if (!['admin', 'engineer', 'seller'].contains(role)) return;
    final token = AuthState.instance.token;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final data = await MarketApi.catalog(management: true);
      Json? reviews;
      if (section == 'reviews') {
        reviews = await MarketApi.reviewPage(
          null,
          page: page,
          status: status,
          query: query,
          management: true,
        );
      }
      if (mounted && token == AuthState.instance.token) {
        setState(() {
          catalog = data;
          if (reviews != null) {
            reviewRows = items(reviews, 'items');
            total = (reviews['total'] as num).toInt();
          }
        });
      }
    } catch (e) {
      if (mounted) setState(() => error = e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> _change(Future<void> Function() mutation) async {
    if (busy) return;
    setState(() => busy = true);
    try {
      await mutation();
      await _load();
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(const SnackBar(content: Text('Đã cập nhật dữ liệu.')));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(errorText(e))));
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> _remove(Json row) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Xác nhận thay đổi'),
        content: Text(
          section == 'users'
              ? 'Vô hiệu hóa tài khoản này?'
              : 'Xóa bản ghi này? Dữ liệu đang được sử dụng sẽ được bảo vệ.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: const Text('Hủy'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(c, true),
            child: const Text('Xác nhận'),
          ),
        ],
      ),
    );
    if (ok == true) {
      await _change(() => MarketApi.remove(section, '${row['id']}'));
    }
  }

  Future<void> _edit([Json? row]) async {
    if (catalog == null) return;
    final entity = section;
    final result = await Navigator.of(context).push<Json>(
      MaterialPageRoute(
        builder: (_) =>
            _EntityForm(entity: entity, row: row, catalog: catalog!),
      ),
    );
    if (result != null && mounted) {
      await _change(
        () => MarketApi.save(
          entity,
          result,
          id: row == null ? null : '${row['id']}',
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!AuthState.instance.isAuthenticated) {
      return Scaffold(
        appBar: AppBar(title: const Text('Quản trị Marketplace')),
        body: Center(
          child: FilledButton(
            onPressed: () => openMarketPage(context, const LoginScreen()),
            child: const Text('Đăng nhập để quản trị'),
          ),
        ),
      );
    }
    if (!staff && role != 'seller') {
      return const Center(child: Text('Tài khoản chưa có quyền quản trị.'));
    }
    final options = {
      'dashboard': 'Tổng quan',
      'shops': 'Cửa hàng',
      'products': 'Sản phẩm',
      'reviews': 'Bình luận',
      if (admin) 'users': 'Người dùng',
      if (admin) 'roles': 'Phân quyền',
    };
    final data = catalog;
    final canCreate = section == 'shops'
        ? admin
        : section == 'products'
        ? (admin || role == 'seller')
        : section == 'users' && admin;
    final rows = data == null
        ? <Json>[]
        : section == 'reviews'
        ? reviewRows
        : items(data, section);
    final canEdit = section == 'shops' || section == 'products'
        ? admin || role == 'seller'
        : section == 'users' && admin;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Quản trị Marketplace'),
        actions: [
          IconButton(
            tooltip: 'Tra cứu ID / user đáng ngờ',
            icon: const Icon(Icons.flag_outlined),
            onPressed: () =>
                openMarketPage(context, const MarketReviewerAuditScreen()),
          ),
          IconButton(
            onPressed: busy ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      floatingActionButton: canCreate
          ? FloatingActionButton(
              onPressed: busy ? null : () => _edit(),
              child: const Icon(Icons.add),
            )
          : null,
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: DropdownButtonFormField<String>(
              initialValue: section,
              decoration: const InputDecoration(labelText: 'Quản lý'),
              items: options.entries
                  .map(
                    (e) => DropdownMenuItem(value: e.key, child: Text(e.value)),
                  )
                  .toList(),
              onChanged: busy
                  ? null
                  : (v) {
                      setState(() {
                        section = v!;
                        page = 1;
                        status = '';
                        query = '';
                      });
                      _load();
                    },
            ),
          ),
          if (busy) const LinearProgressIndicator(),
          if (error != null)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Text(
                errorText(error!),
                style: const TextStyle(color: Colors.red),
              ),
            ),
          if (section == 'reviews')
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Column(
                children: [
                  TextField(
                    decoration: const InputDecoration(
                      labelText: 'Tìm bình luận',
                      suffixIcon: Icon(Icons.search),
                    ),
                    onSubmitted: (v) {
                      query = v;
                      page = 1;
                      _load();
                    },
                  ),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    initialValue: status,
                    decoration: const InputDecoration(labelText: 'Trạng thái'),
                    items: [
                      const DropdownMenuItem(value: '', child: Text('Tất cả')),
                      ...['pending', 'approved', 'rejected'].map(
                        (s) => DropdownMenuItem(
                          value: s,
                          child: Text(statusNames[s]!),
                        ),
                      ),
                    ],
                    onChanged: (v) {
                      status = v!;
                      page = 1;
                      _load();
                    },
                  ),
                ],
              ),
            ),
          Expanded(
            child: data == null
                ? Center(
                    child: busy
                        ? const CircularProgressIndicator()
                        : const Text('Chưa tải được dữ liệu.'),
                  )
                : section == 'dashboard'
                ? _dashboard(data)
                : section == 'roles'
                ? _roles()
                : ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      if (rows.isEmpty)
                        const Padding(
                          padding: EdgeInsets.all(30),
                          child: Text('Chưa có dữ liệu.'),
                        ),
                      ...rows.map(
                        (row) => Card(
                          margin: const EdgeInsets.only(bottom: 10),
                          child: Padding(
                            padding: const EdgeInsets.all(12),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  '${row['name'] ?? row['author'] ?? row['email']}',
                                  style: const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                                if (section == 'reviews')
                                  Text('${row['content']}'),
                                Text(
                                  section == 'products'
                                      ? '${money(row['price'])} · Đã bán ${row['sold']}'
                                      : section == 'shops'
                                      ? '${row['category']} · ${row['city']}'
                                      : section == 'users'
                                      ? '${row['email']} · ${roleNames[row['role']] ?? row['role']}'
                                      : '${row['rating']} sao · ${row['date']}',
                                ),
                                Text(
                                  statusNames[row['status']] ??
                                      '${row['status']}',
                                  style: const TextStyle(
                                    fontSize: 12,
                                    color: Colors.blueGrey,
                                  ),
                                ),
                                Wrap(
                                  spacing: 6,
                                  children: [
                                    if (canEdit)
                                      TextButton.icon(
                                        onPressed: busy
                                            ? null
                                            : () => _edit(row),
                                        icon: const Icon(
                                          Icons.edit_outlined,
                                          size: 17,
                                        ),
                                        label: const Text('Sửa'),
                                      ),
                                    if (canEdit &&
                                        (section != 'shops' || admin))
                                      TextButton.icon(
                                        onPressed: busy
                                            ? null
                                            : () => _remove(row),
                                        icon: const Icon(
                                          Icons.delete_outline,
                                          size: 17,
                                        ),
                                        label: Text(
                                          section == 'users'
                                              ? 'Vô hiệu hóa'
                                              : 'Xóa',
                                        ),
                                      ),
                                    if (section == 'products')
                                      TextButton.icon(
                                        onPressed: () => openMarketPage(
                                          context,
                                          MarketAnalysisScreen(product: row),
                                        ),
                                        icon: const Icon(
                                          Icons.analytics_outlined,
                                          size: 17,
                                        ),
                                        label: const Text('Phân tích'),
                                      ),
                                    if (section == 'reviews' && staff)
                                      ...['approved', 'rejected', 'pending']
                                          .where((s) => s != row['status'])
                                          .map(
                                            (s) => TextButton(
                                              onPressed: busy
                                                  ? null
                                                  : () => _change(
                                                      () => MarketApi.moderate(
                                                        '${row['id']}',
                                                        s,
                                                      ),
                                                    ),
                                              child: Text(statusNames[s]!),
                                            ),
                                          ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                      if (section == 'reviews' && total > 20)
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            IconButton(
                              onPressed: page > 1 && !busy
                                  ? () {
                                      page--;
                                      _load();
                                    }
                                  : null,
                              icon: const Icon(Icons.chevron_left),
                            ),
                            Text('$page / ${(total / 20).ceil()}'),
                            IconButton(
                              onPressed: page * 20 < total && !busy
                                  ? () {
                                      page++;
                                      _load();
                                    }
                                  : null,
                              icon: const Icon(Icons.chevron_right),
                            ),
                          ],
                        ),
                    ],
                  ),
          ),
        ],
      ),
    );
  }

  Widget _dashboard(Json data) => ListView(
    padding: const EdgeInsets.all(16),
    children: [
      marketHeading('Tổng quan hoạt động'),
      ...[
        ('Cửa hàng', items(data, 'shops').length),
        ('Sản phẩm', items(data, 'products').length),
        ('Bình luận', data['reviewTotal'] ?? 0),
        ('Chờ duyệt', data['pendingTotal'] ?? 0),
        if (admin) ('Người dùng', items(data, 'users').length),
      ].map(
        (e) => Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: ListTile(
            title: Text(e.$1),
            trailing: Text(
              '${e.$2}',
              style: const TextStyle(
                fontSize: 23,
                fontWeight: FontWeight.w800,
                color: Color(0xFF2563EB),
              ),
            ),
          ),
        ),
      ),
      const Text(
        'Dữ liệu được đọc từ cùng API và PostgreSQL với website. Kết quả minh họa được gắn nhãn riêng.',
      ),
      const SizedBox(height: 15),
      OutlinedButton(
        onPressed: () => openMarketPage(context, const WorkspaceScreen()),
        child: const Text('Mở công cụ quản trị cũ'),
      ),
    ],
  );
  Widget _roles() => ListView(
    padding: const EdgeInsets.all(16),
    children: [
      marketHeading('Phân quyền tài khoản'),
      ...roleNames.entries.map(
        (e) => Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: ListTile(
            leading: const Icon(Icons.shield_outlined),
            title: Text(e.value),
            subtitle: Text(switch (e.key) {
              'SUPER_ADMIN' => 'Quản lý toàn bộ dữ liệu và tài khoản.',
              'SHOP_OWNER' => 'Quản lý shop và sản phẩm được giao.',
              'MODERATOR' => 'Kiểm duyệt bình luận.',
              _ => 'Xem sản phẩm, gửi đánh giá và phân tích.',
            }),
          ),
        ),
      ),
      const Text(
        'Đổi vai trò trong phần Người dùng. API kiểm tra quyền cho mọi thao tác.',
      ),
    ],
  );
}

class _EntityForm extends StatefulWidget {
  final String entity;
  final Json? row;
  final Json catalog;
  const _EntityForm({
    required this.entity,
    required this.row,
    required this.catalog,
  });
  @override
  State<_EntityForm> createState() => _EntityFormState();
}

class _EntityFormState extends State<_EntityForm> {
  final form = GlobalKey<FormState>();
  final controls = <String, TextEditingController>{};
  final picks = <String, String>{};
  @override
  void initState() {
    super.initState();
    final row = widget.row ?? {};
    for (final key in [
      'name',
      'email',
      'city',
      'description',
      'price',
      'stock',
      'image',
      'password',
    ]) {
      controls[key] = TextEditingController(
        text: key == 'password' ? '' : '${row[key] ?? ''}',
      );
    }
    picks.addAll({
      'category': '${row['category'] ?? 'Gia dụng'}',
      'status': '${row['status'] ?? 'active'}',
      'role': '${row['role'] ?? 'CUSTOMER'}',
      'shopId': '${row['shopId'] ?? ''}',
      'ownerId': '${row['ownerId'] ?? ''}',
    });
  }

  @override
  void dispose() {
    for (final c in controls.values) {
      c.dispose();
    }
    super.dispose();
  }

  Widget _input(
    String key,
    String label, {
    bool optional = false,
    bool numeric = false,
    int max = 160,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 13),
    child: TextFormField(
      controller: controls[key],
      obscureText: key == 'password',
      keyboardType: numeric ? TextInputType.number : null,
      maxLines: key == 'description' ? 4 : 1,
      maxLength: max,
      decoration: InputDecoration(labelText: label, counterText: ''),
      validator: (v) {
        if (!optional && (v == null || v.trim().isEmpty)) {
          return 'Vui lòng nhập thông tin';
        }
        if (numeric && ((num.tryParse(v ?? '') ?? -1) < 0)) {
          return 'Nhập số không âm';
        }
        if (key == 'password' && (v ?? '').isNotEmpty && (v ?? '').length < 8) {
          return 'Mật khẩu từ 8 ký tự';
        }
        if (key == 'email' &&
            !RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(v ?? '')) {
          return 'Email không hợp lệ';
        }
        return null;
      },
    ),
  );
  Widget _pick(String key, String label, Map<String, String> options) {
    if (!options.containsKey(picks[key]) && options.isNotEmpty) {
      picks[key] = options.keys.first;
    }
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: DropdownButtonFormField<String>(
        initialValue: options.containsKey(picks[key]) ? picks[key] : null,
        isExpanded: true,
        decoration: InputDecoration(labelText: label),
        items: options.entries
            .map(
              (e) => DropdownMenuItem(
                value: e.key,
                child: Text(e.value, overflow: TextOverflow.ellipsis),
              ),
            )
            .toList(),
        onChanged: (v) => picks[key] = v!,
        validator: (v) => v == null ? 'Chưa có dữ liệu để chọn' : null,
      ),
    );
  }

  void _save() {
    if (!form.currentState!.validate()) return;
    final e = widget.entity;
    final body = <String, dynamic>{
      'name': controls['name']!.text.trim(),
      'status': picks['status'],
    };
    if (e == 'shops') {
      body.addAll({
        'category': picks['category'],
        'city': controls['city']!.text.trim(),
        'email': controls['email']!.text.trim(),
        'description': controls['description']!.text.trim(),
        'ownerId': int.parse(picks['ownerId']!),
      });
    }
    if (e == 'products') {
      body.addAll({
        'shopId': picks['shopId'],
        'category': picks['category'],
        'price': num.parse(controls['price']!.text),
        'stock': int.tryParse(controls['stock']!.text) ?? 0,
        'description': controls['description']!.text.trim(),
        'image': controls['image']!.text.trim(),
        'art': widget.row?['art'] ?? 'appliance',
      });
    }
    if (e == 'users') {
      body.addAll({
        'email': controls['email']!.text.trim(),
        'role': picks['role'],
      });
      if (controls['password']!.text.isNotEmpty) {
        body['password'] = controls['password']!.text;
      }
    }
    Navigator.pop(context, body);
  }

  @override
  Widget build(BuildContext context) {
    final e = widget.entity;
    return Scaffold(
      appBar: AppBar(
        title: Text(
          '${widget.row == null ? 'Thêm' : 'Sửa'} ${e == 'shops'
              ? 'cửa hàng'
              : e == 'products'
              ? 'sản phẩm'
              : 'tài khoản'}',
        ),
      ),
      body: Form(
        key: form,
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            _input('name', 'Tên', max: e == 'products' ? 100 : 80),
            if (e == 'shops' || e == 'users') _input('email', 'Email'),
            if (e == 'shops') ...[
              _input('city', 'Tỉnh / thành phố'),
              _pick('ownerId', 'Chủ sở hữu', {
                for (final u in items(widget.catalog, 'users').where(
                  (u) => u['role'] == 'SHOP_OWNER' && u['status'] == 'active',
                ))
                  '${u['id']}': '${u['name']}',
              }),
            ],
            if (e == 'products') ...[
              _pick('shopId', 'Cửa hàng', {
                for (final s in items(widget.catalog, 'shops'))
                  '${s['id']}': '${s['name']}',
              }),
              _input('price', 'Giá bán', numeric: true),
              _input('stock', 'Tồn kho', numeric: true),
              _input('image', 'URL ảnh HTTPS', optional: true, max: 1500),
            ],
            if (e != 'users') ...[
              _pick('category', 'Ngành hàng', {
                for (final c in mediaCategories.keys) c: c,
              }),
              _input('description', 'Mô tả', max: 500),
            ],
            if (e == 'users') ...[
              _pick('role', 'Vai trò', roleNames),
              _input(
                'password',
                widget.row == null
                    ? 'Mật khẩu'
                    : 'Mật khẩu mới (bỏ trống để giữ)',
                optional: widget.row != null,
                max: 128,
              ),
            ],
            _pick('status', 'Trạng thái', {
              'active': 'Hoạt động',
              'inactive': 'Tạm ẩn',
            }),
            FilledButton(onPressed: _save, child: const Text('Lưu thay đổi')),
          ],
        ),
      ),
    );
  }
}
