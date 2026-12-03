import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../config/api_config.dart';
import '../services/auth_state.dart';
import '../services/workspace_api.dart';
import '../screens/login_screen.dart';
import 'market_api.dart';
import 'market_analysis.dart';
import 'market_media.dart';
import 'market_result.dart';
import 'verification_product_picker.dart';

void openMarketPage(BuildContext context, Widget page) =>
    Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));
Widget marketHeading(String title) => Padding(
  padding: const EdgeInsets.symmetric(vertical: 14),
  child: Text(
    title,
    style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800),
  ),
);
Widget marketError(Object error, VoidCallback retry) => Center(
  child: Padding(
    padding: const EdgeInsets.all(24),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.cloud_off_outlined, size: 40, color: Colors.blueGrey),
        const SizedBox(height: 12),
        Text(errorText(error), textAlign: TextAlign.center),
        const SizedBox(height: 12),
        FilledButton(onPressed: retry, child: const Text('Thử lại')),
      ],
    ),
  ),
);
Widget marketProductTile(BuildContext context, Json p, Json catalog) {
  final image = marketImage(p);
  return Card(
    clipBehavior: Clip.antiAlias,
    child: InkWell(
      onTap: () => openMarketPage(
        context,
        MarketProductScreen(product: p, catalog: catalog),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          AspectRatio(
            aspectRatio: 4 / 3,
            child: image == null
                ? const ColoredBox(
                    color: Color(0xFFE9F0FB),
                    child: Icon(
                      Icons.inventory_2_outlined,
                      size: 45,
                      color: Colors.blueGrey,
                    ),
                  )
                : Image.network(
                    image,
                    fit: BoxFit.cover,
                    errorBuilder: (_, _, _) => const Icon(Icons.image_outlined),
                  ),
          ),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.all(10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '${p['name']}',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontWeight: FontWeight.w700,
                      fontSize: 13,
                    ),
                  ),
                  const Spacer(),
                  Text(
                    money(p['price']),
                    style: const TextStyle(
                      color: Color(0xFF2563EB),
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Đã bán ${p['sold']} · ${p['reviewCount']} đánh giá',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 10,
                      color: Colors.blueGrey,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    ),
  );
}

Widget marketGrid(BuildContext context, List<Json> products, Json catalog) =>
    GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: products.length,
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 2,
        crossAxisSpacing: 12,
        mainAxisSpacing: 12,
        childAspectRatio: .69,
      ),
      itemBuilder: (c, i) => marketProductTile(c, products[i], catalog),
    );

class MarketHomeScreen extends StatefulWidget {
  const MarketHomeScreen({super.key});
  @override
  State<MarketHomeScreen> createState() => _MarketHomeScreenState();
}

class _MarketHomeScreenState extends State<MarketHomeScreen> {
  Json? data;
  Object? error;
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final value = await MarketApi.catalog();
      if (mounted) {
        setState(() {
          data = value;
          error = null;
        });
      }
    } catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (error != null) return marketError(error!, _load);
    if (data == null) return const Center(child: CircularProgressIndicator());
    final catalog = data!,
        products = items(catalog, 'products'),
        shops = items(catalog, 'shops');
    final featured = <Json>[];
    final sectors = <String>{};
    for (final p in products) {
      if (p['bestseller'] == true && sectors.add('${p['category']}')) {
        featured.add(p);
      }
    }
    return Scaffold(
      appBar: AppBar(
        title: const Text('FRD Market'),
        actions: [
          IconButton(
            onPressed: _load,
            icon: const Icon(Icons.refresh),
            tooltip: 'Cập nhật dữ liệu',
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Container(
              padding: const EdgeInsets.all(24),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  colors: [Color(0xFF163985), Color(0xFF2C64CD)],
                ),
                borderRadius: BorderRadius.circular(22),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'KHÁM PHÁ CÙNG FRD MARKET',
                    style: TextStyle(
                      color: Colors.white70,
                      fontSize: 11,
                      letterSpacing: 1.2,
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Text(
                    'Mua sắm tự tin.\nHiểu rõ đánh giá.',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 27,
                      fontWeight: FontWeight.w800,
                      height: 1.25,
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Tìm cửa hàng, khám phá sản phẩm và xem gợi ý mua hàng.',
                    style: TextStyle(color: Colors.white70, height: 1.6),
                  ),
                  const SizedBox(height: 18),
                  FilledButton.tonal(
                    onPressed: () => openMarketPage(
                      context,
                      MarketBrowseScreen(catalog: catalog),
                    ),
                    child: const Text('Khám phá sản phẩm'),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 16),
              child: Wrap(
                spacing: 14,
                runSpacing: 8,
                children: [
                  Text('${shops.length} cửa hàng'),
                  Text('${products.length} sản phẩm'),
                  Text('${catalog['reviewTotal']} bình luận'),
                ],
              ),
            ),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => openMarketPage(
                      context,
                      MarketBrowseScreen(catalog: catalog, shopsMode: true),
                    ),
                    icon: const Icon(Icons.storefront_outlined),
                    label: const Text('Cửa hàng'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => openMarketPage(
                      context,
                      MarketBrowseScreen(catalog: catalog),
                    ),
                    icon: const Icon(Icons.search),
                    label: const Text('Tìm sản phẩm'),
                  ),
                ),
              ],
            ),
            marketHeading('Sản phẩm nổi bật'),
            marketGrid(context, featured, catalog),
            marketHeading('Cửa hàng nổi bật'),
            ...shops.take(4).map((shop) => _shopTile(context, shop, catalog)),
          ],
        ),
      ),
    );
  }
}

Widget _shopTile(BuildContext context, Json shop, Json catalog) => Card(
  margin: const EdgeInsets.only(bottom: 10),
  child: ListTile(
    leading: const CircleAvatar(
      backgroundColor: Color(0xFFEAF1FF),
      child: Icon(Icons.storefront_outlined, color: Color(0xFF2563EB)),
    ),
    title: Text(
      '${shop['name']}',
      style: const TextStyle(fontWeight: FontWeight.w700),
    ),
    subtitle: Text('${shop['category']} · ${shop['city']}'),
    trailing: const Icon(Icons.chevron_right),
    onTap: () =>
        openMarketPage(context, MarketShopScreen(shop: shop, catalog: catalog)),
  ),
);

class MarketBrowseScreen extends StatefulWidget {
  final Json catalog;
  final bool shopsMode;
  const MarketBrowseScreen({
    super.key,
    required this.catalog,
    this.shopsMode = false,
  });
  @override
  State<MarketBrowseScreen> createState() => _MarketBrowseScreenState();
}

class _MarketBrowseScreenState extends State<MarketBrowseScreen> {
  String query = '', category = '', sort = 'default';
  int page = 1;
  static const size = 20;
  @override
  Widget build(BuildContext context) {
    final rows = items(widget.catalog, widget.shopsMode ? 'shops' : 'products')
        .where(
          (row) =>
              (category.isEmpty || row['category'] == category) &&
              '${row['name']} ${row['category']} ${row['city'] ?? ''}'
                  .toLowerCase()
                  .contains(query.toLowerCase()),
        )
        .toList();
    if (!widget.shopsMode && sort != 'default') {
      rows.sort(
        (a, b) => sort == 'sold'
            ? ((b['sold'] as num).compareTo(a['sold'] as num))
            : sort == 'price-up'
            ? ((a['price'] as num).compareTo(b['price'] as num))
            : ((b['price'] as num).compareTo(a['price'] as num)),
      );
    }
    final pages = (rows.length / size).ceil();
    final current = page.clamp(1, pages == 0 ? 1 : pages);
    final selected = rows.skip((current - 1) * size).take(size).toList();
    return Scaffold(
      appBar: AppBar(title: Text(widget.shopsMode ? 'Cửa hàng' : 'Sản phẩm')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(
            decoration: const InputDecoration(
              prefixIcon: Icon(Icons.search),
              hintText: 'Tìm kiếm…',
            ),
            onChanged: (v) => setState(() {
              query = v;
              page = 1;
            }),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: category,
            decoration: const InputDecoration(labelText: 'Ngành hàng'),
            items: [
              const DropdownMenuItem(
                value: '',
                child: Text('Tất cả ngành hàng'),
              ),
              ...mediaCategories.keys.map(
                (c) => DropdownMenuItem(value: c, child: Text(c)),
              ),
            ],
            onChanged: (v) => setState(() {
              category = v!;
              page = 1;
            }),
          ),
          if (!widget.shopsMode)
            Padding(
              padding: const EdgeInsets.only(top: 12),
              child: DropdownButtonFormField<String>(
                initialValue: sort,
                decoration: const InputDecoration(labelText: 'Sắp xếp'),
                items: const [
                  DropdownMenuItem(value: 'default', child: Text('Mặc định')),
                  DropdownMenuItem(value: 'sold', child: Text('Bán chạy')),
                  DropdownMenuItem(
                    value: 'price-up',
                    child: Text('Giá tăng dần'),
                  ),
                  DropdownMenuItem(
                    value: 'price-down',
                    child: Text('Giá giảm dần'),
                  ),
                ],
                onChanged: (v) => setState(() => sort = v!),
              ),
            ),
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 14),
            child: Text('${rows.length} kết quả'),
          ),
          if (widget.shopsMode)
            ...selected.map((shop) => _shopTile(context, shop, widget.catalog))
          else
            marketGrid(context, selected, widget.catalog),
          if (rows.isEmpty)
            const Padding(
              padding: EdgeInsets.all(30),
              child: Text('Không tìm thấy kết quả.'),
            ),
          if (pages > 1)
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                IconButton(
                  onPressed: current > 1
                      ? () => setState(() => page = current - 1)
                      : null,
                  icon: const Icon(Icons.chevron_left),
                ),
                Text('$current / $pages'),
                IconButton(
                  onPressed: current < pages
                      ? () => setState(() => page = current + 1)
                      : null,
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
        ],
      ),
    );
  }
}

class MarketShopScreen extends StatelessWidget {
  final Json shop, catalog;
  const MarketShopScreen({
    super.key,
    required this.shop,
    required this.catalog,
  });
  @override
  Widget build(BuildContext context) {
    final products = items(
      catalog,
      'products',
    ).where((p) => p['shopId'] == shop['id']).toList();
    final top = products.where((p) => p['bestseller'] == true).toList()
      ..sort((a, b) => (b['sold'] as num).compareTo(a['sold'] as num));
    return Scaffold(
      appBar: AppBar(title: Text('${shop['name']}')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(
                    Icons.storefront,
                    size: 40,
                    color: Color(0xFF2563EB),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    '${shop['name']}',
                    style: const TextStyle(
                      fontSize: 25,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  Text('${shop['category']} · ${shop['city']}'),
                  const SizedBox(height: 10),
                  Text('${shop['description']}'),
                  Text('${shop['email']}'),
                ],
              ),
            ),
          ),
          marketHeading('Top bán chạy'),
          marketGrid(context, top, catalog),
          marketHeading('Các sản phẩm khác'),
          marketGrid(
            context,
            products.where((p) => p['bestseller'] != true).toList(),
            catalog,
          ),
        ],
      ),
    );
  }
}

class MarketProductScreen extends StatefulWidget {
  final Json product, catalog;
  const MarketProductScreen({
    super.key,
    required this.product,
    required this.catalog,
  });
  @override
  State<MarketProductScreen> createState() => _MarketProductScreenState();
}

class _MarketProductScreenState extends State<MarketProductScreen> {
  List<Json>? reviews;
  Object? error;
  int page = 1;
  bool sending = false;
  final content = TextEditingController();
  int rating = 5;
  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    content.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final rows = await MarketApi.allReviews('${widget.product['id']}');
      if (mounted) {
        setState(() {
          reviews = rows;
          error = null;
        });
      }
    } catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  Future<void> _send() async {
    if (!AuthState.instance.isAuthenticated) {
      openMarketPage(context, const LoginScreen());
      return;
    }
    if (content.text.trim().length < 10) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Nhập ít nhất 10 ký tự.')));
      return;
    }
    setState(() => sending = true);
    try {
      await MarketApi.save('reviews', {
        'productId': widget.product['id'],
        'content': content.text.trim(),
        'rating': rating,
      });
      content.clear();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Đã gửi đánh giá, đang chờ duyệt.')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(errorText(e))));
      }
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.product,
        shops = items(
          widget.catalog,
          'shops',
        ).where((s) => s['id'] == p['shopId']).toList();
    final rows = reviews ?? <Json>[],
        average = rows.isEmpty
            ? null
            : rows.fold<num>(0, (sum, r) => sum + (r['rating'] as num)) /
                  rows.length;
    final current = rows.skip((page - 1) * 10).take(10);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Chi tiết sản phẩm'),
        actions: [
          IconButton(
            tooltip: 'Sao chép link sản phẩm',
            onPressed: () {
              Clipboard.setData(
                ClipboardData(
                  text: '${ApiConfig.baseUrl}/marketplace/products/${p['id']}',
                ),
              );
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Đã sao chép link sản phẩm.')),
              );
            },
            icon: const Icon(Icons.link),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            MarketMedia(product: p),
            const SizedBox(height: 20),
            Text(
              '${p['category']}',
              style: const TextStyle(color: Colors.blueGrey),
            ),
            Text(
              '${p['name']}',
              style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800),
            ),
            if (shops.isNotEmpty)
              TextButton.icon(
                onPressed: () => openMarketPage(
                  context,
                  MarketShopScreen(shop: shops.first, catalog: widget.catalog),
                ),
                icon: const Icon(Icons.storefront_outlined),
                label: Text('${shops.first['name']}'),
              ),
            Text(
              money(p['price']),
              style: const TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.w800,
                color: Color(0xFF2563EB),
              ),
            ),
            const SizedBox(height: 12),
            Text('Đã bán ${p['sold']} · Còn ${p['stock']} sản phẩm'),
            Text(
              average == null
                  ? 'Đang tải đánh giá…'
                  : '${average.toStringAsFixed(2)}/5 ★ · ${rows.length} bình luận',
            ),
            const SizedBox(height: 12),
            Text('${p['description']}'),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: () =>
                  openMarketPage(context, MarketAnalysisScreen(product: p)),
              icon: const Icon(Icons.fact_check_outlined),
              label: const Text('Xác minh đánh giá'),
            ),
            Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 12,
              children: [
                marketHeading('Bình luận sản phẩm'),
                OutlinedButton.icon(
                  onPressed: () =>
                      openMarketPage(context, MarketAnalysisScreen(product: p)),
                  icon: const Icon(Icons.verified_user_outlined, size: 17),
                  label: const Text('Xác minh đánh giá'),
                ),
              ],
            ),
            if (error != null)
              TextButton(
                onPressed: _load,
                child: Text('${errorText(error!)} — Thử lại'),
              ),
            if (reviews == null && error == null)
              const Center(child: CircularProgressIndicator()),
            ...current.map(
              (r) => Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${r['author']} · ${r['rating']}/5 ★',
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                      Text(
                        '${r['date']}',
                        style: const TextStyle(
                          fontSize: 11,
                          color: Colors.blueGrey,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text('${r['content']}'),
                    ],
                  ),
                ),
              ),
            ),
            if (rows.length > 10)
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  IconButton(
                    onPressed: page > 1 ? () => setState(() => page--) : null,
                    icon: const Icon(Icons.chevron_left),
                  ),
                  Text('$page / ${(rows.length / 10).ceil()}'),
                  IconButton(
                    onPressed: page * 10 < rows.length
                        ? () => setState(() => page++)
                        : null,
                    icon: const Icon(Icons.chevron_right),
                  ),
                ],
              ),
            marketHeading('Gửi đánh giá'),
            DropdownButtonFormField<int>(
              initialValue: rating,
              decoration: const InputDecoration(labelText: 'Số sao'),
              items: [
                for (var i = 5; i >= 1; i--)
                  DropdownMenuItem(value: i, child: Text('$i sao')),
              ],
              onChanged: (v) => rating = v!,
            ),
            const SizedBox(height: 12),
            TextField(
              controller: content,
              minLines: 3,
              maxLines: 6,
              maxLength: 1000,
              decoration: const InputDecoration(
                hintText: 'Trải nghiệm sử dụng của bạn…',
              ),
            ),
            const SizedBox(height: 10),
            FilledButton(
              onPressed: sending ? null : _send,
              child: Text(
                sending
                    ? 'Đang gửi…'
                    : AuthState.instance.isAuthenticated
                    ? 'Gửi đánh giá'
                    : 'Đăng nhập để đánh giá',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class MarketAnalysisScreen extends StatefulWidget {
  final Json product;
  const MarketAnalysisScreen({super.key, required this.product});
  @override
  State<MarketAnalysisScreen> createState() => _MarketAnalysisScreenState();
}

class _MarketAnalysisScreenState extends State<MarketAnalysisScreen> {
  Json? result;
  Object? error;
  bool busy = true;
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      {
        if (!AuthState.instance.isAuthenticated) {
          throw Exception('Vui lòng đăng nhập để phân tích.');
        }
        var job = Map<String, dynamic>.from(
          await WorkspaceApi.request(
            '/api/marketplace/analyses',
            method: 'POST',
            body: {
              'product_id': widget.product['id'],
              'analysis_mode': 'all',
              'data_kind': 'all',
            },
          ) as Map,
        );
        for (var i = 0; i < 180; i++) {
          if (!mounted) return;
          job = Map<String, dynamic>.from(
            await WorkspaceApi.request('/api/product-links/${job['id']}')
                as Map,
          );
          if (job['status'] == 'failed') {
            throw Exception(
              (job['result'] as Map?)?['message'] ?? 'Phân tích chưa hoàn tất.',
            );
          }
          if (job['status'] == 'completed') break;
          await Future<void>.delayed(const Duration(seconds: 1));
        }
        if (job['status'] != 'completed') {
          throw Exception('Tác vụ vẫn đang chạy. Xem lại ở Lịch sử.');
        }
        if (mounted) {
          setState(
            () => result = Map<String, dynamic>.from(job['result'] as Map),
          );
        }
      }
    } catch (e) {
      if (mounted) setState(() => error = e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Phân tích đánh giá'),actions:[IconButton(tooltip:'Tìm sản phẩm',icon:const Icon(Icons.search),onPressed:()=>showModalBottomSheet<void>(context:context,isScrollControlled:true,builder:(sheet)=>VerificationProductPicker(onSelect:(product){Navigator.of(sheet).pop();openMarketPage(context,MarketAnalysisScreen(product:product));}))) ]),
    body: busy
        ? const Center(child: CircularProgressIndicator())
        : error != null
        ? marketError(error!, () {
            if (!AuthState.instance.isAuthenticated) {
              openMarketPage(context, const LoginScreen());
            } else {
              _load();
            }
          })
        : ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text(
                '${widget.product['name']}',
                style: const TextStyle(
                  fontSize: 23,
                  fontWeight: FontWeight.w800,
                ),
              ),
              const SizedBox(height: 16),
              if (result != null) MarketResult(result: result!,onInspectProduct:(product)=>openMarketPage(context,MarketAnalysisScreen(product:product))),
            ],
          ),
  );
}
