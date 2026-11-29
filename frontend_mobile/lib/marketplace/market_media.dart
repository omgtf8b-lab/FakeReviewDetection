import 'package:flutter/material.dart';
import 'package:video_player/video_player.dart';

import '../config/api_config.dart';
import 'market_api.dart';

const mediaCategories = {
  'Gia dụng': 'home',
  'Thời trang': 'fashion',
  'Làm đẹp': 'beauty',
  'Điện lạnh': 'cooling',
};
String? marketImage(Json product) {
  if ('${product['image'] ?? ''}'.isNotEmpty) return '${product['image']}';
  final group = product['data_kind'] == 'synthetic'
      ? mediaCategories[product['category']]
      : null;
  return group == null
      ? null
      : '${ApiConfig.baseUrl}/assets/product-demo/$group-1.jpg';
}

class MarketMedia extends StatefulWidget {
  final Json product;
  const MarketMedia({super.key, required this.product});
  @override
  State<MarketMedia> createState() => _MarketMediaState();
}

class _MarketMediaState extends State<MarketMedia> {
  int selected = 0;
  VideoPlayerController? controller;
  String? error;
  bool busy = false;
  @override
  void dispose() {
    controller?.dispose();
    super.dispose();
  }

  Future<void> _select(int index, String? group) async {
    final previous = controller;
    controller = null;
    await previous?.dispose();
    if (!mounted) return;
    setState(() {
      selected = index;
      error = null;
      busy = index == 3;
    });
    if (index != 3 || group == null) return;
    final next = VideoPlayerController.networkUrl(
      Uri.parse('${ApiConfig.baseUrl}/assets/product-demo/$group.webm'),
    );
    controller = next;
    try {
      await next.initialize();
      if (mounted && controller == next) setState(() => busy = false);
    } catch (e) {
      if (mounted && controller == next) {
        setState(() {
          busy = false;
          error = 'Chưa phát được video. Bấm lại để thử.';
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.product,
        group = p['data_kind'] == 'synthetic'
            ? mediaCategories[p['category']]
            : null;
    final url = group == null
        ? marketImage(p)
        : '${ApiConfig.baseUrl}/assets/product-demo/$group-${selected == 3 ? 1 : selected + 1}.jpg';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(16),
          child: AspectRatio(
            aspectRatio: 4 / 3,
            child: Container(
              color: const Color(0xFFEFF4FA),
              child: busy
                  ? const Center(child: CircularProgressIndicator())
                  : selected == 3 && controller?.value.isInitialized == true
                  ? Stack(
                      alignment: Alignment.center,
                      children: [
                        VideoPlayer(controller!),
                        IconButton.filled(
                          onPressed: () async {
                            if (controller!.value.isPlaying) {
                              await controller!.pause();
                            } else {
                              await controller!.play();
                            }
                            if (mounted) setState(() {});
                          },
                          icon: Icon(
                            controller!.value.isPlaying
                                ? Icons.pause
                                : Icons.play_arrow,
                          ),
                        ),
                        Positioned(
                          left: 8,
                          right: 8,
                          bottom: 8,
                          child: VideoProgressIndicator(
                            controller!,
                            allowScrubbing: true,
                          ),
                        ),
                      ],
                    )
                  : url == null
                  ? const Icon(
                      Icons.inventory_2_outlined,
                      size: 70,
                      color: Colors.blueGrey,
                    )
                  : Image.network(
                      url,
                      fit: BoxFit.contain,
                      errorBuilder: (_, _, _) => const Center(
                        child: Icon(Icons.broken_image_outlined, size: 50),
                      ),
                    ),
            ),
          ),
        ),
        if (group != null)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: Row(
              children: [
                for (var i = 0; i < 4; i++)
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.only(right: 7),
                      child: OutlinedButton(
                        style: OutlinedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(vertical: 12),
                          backgroundColor: selected == i
                              ? const Color(0xFFEAF1FF)
                              : Colors.white,
                        ),
                        onPressed: () => _select(i, group),
                        child: i == 3
                            ? const Icon(Icons.play_circle_outline)
                            : Text('Ảnh ${i + 1}'),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        if (group != null)
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: Text(
              'Ảnh/video minh họa ngành hàng, không phải hình chụp thực tế.',
              style: TextStyle(fontSize: 11, color: Colors.blueGrey),
            ),
          ),
        if (error != null)
          Text(error!, style: const TextStyle(color: Colors.red)),
      ],
    );
  }
}
