import 'package:flutter/material.dart';
import '../services/workspace_api.dart';
import 'market_api.dart';

class ShopReviewOverview extends StatefulWidget {
  final String shopId;
  final ValueChanged<Json>? onSelect;
  const ShopReviewOverview({super.key,required this.shopId,this.onSelect});
  @override
  State<ShopReviewOverview> createState()=>_ShopReviewOverviewState();
}

class _ShopReviewOverviewState extends State<ShopReviewOverview> {
  late final Future<dynamic> data=WorkspaceApi.request('/api/marketplace/shops/${Uri.encodeComponent(widget.shopId)}/assessment');
  @override
  Widget build(BuildContext context)=>FutureBuilder<dynamic>(future:data,builder:(context,snapshot){
    if(snapshot.hasError)return const Padding(padding:EdgeInsets.all(16),child:Text('Chưa tổng hợp được đánh giá shop.'));
    if(!snapshot.hasData)return const Padding(padding:EdgeInsets.all(16),child:Text('Đang tổng hợp đánh giá shop…'));
    final value=Map<String,dynamic>.from(snapshot.data as Map);
    final warning=value['warning']==true;
    final risky=items(value,'risky_items');
    return Container(margin:const EdgeInsets.symmetric(vertical:18),padding:const EdgeInsets.all(18),decoration:BoxDecoration(
      color:warning?const Color(0xFFFFFAF2):const Color(0xFFF4F8FF),border:Border.all(color:warning?const Color(0xFFECD7B5):const Color(0xFFDCE6F6)),borderRadius:BorderRadius.circular(16)),
      child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        const Text('ĐÁNH GIÁ SHOP',style:TextStyle(fontSize:11,fontWeight:FontWeight.w800,color:Color(0xFF46658E))),
        const SizedBox(height:6),Text('${(value['shop'] as Map)['name']}',style:const TextStyle(fontSize:20,fontWeight:FontWeight.w800)),
        if(warning)...[const SizedBox(height:12),const Text('⚠ Cảnh báo: shop có nhiều sản phẩm cần xem kỹ.',style:TextStyle(color:Color(0xFF956018),fontWeight:FontWeight.w700))],
        const SizedBox(height:16),Text('Sản phẩm cần xem kỹ: ${value['risky_products']} / ${value['total_products']}',style:const TextStyle(fontSize:18,fontWeight:FontWeight.w800)),
        Text('Tỷ lệ trên toàn shop: ${value['risky_percentage']??'—'}% · Đánh giá thấp: ${value['low_rated_products']} sản phẩm'),
        const SizedBox(height:8),Text('Tổng hợp từ số sao và bình luận đã duyệt. Cảnh báo từ ${(value['policy'] as Map)['warning_at_percent']}%.',style:const TextStyle(fontSize:12,color:Colors.blueGrey)),
        Text('${value['products_without_reviews']} sản phẩm chưa có bình luận.',style:const TextStyle(fontSize:12,color:Colors.blueGrey)),
        const SizedBox(height:16),Text('Sản phẩm cần xem kỹ (${risky.length})',style:const TextStyle(fontWeight:FontWeight.w800)),
        if(risky.isEmpty)const Text('Chưa ghi nhận sản phẩm cần cảnh báo.'),
        ...risky.map((p)=>ListTile(contentPadding:EdgeInsets.zero,title:Text('${p['name']}'),subtitle:Text('${p['average_stars']??'—'}/5 sao · ${(p['reasons'] as List).join(' ')}'),trailing:const Icon(Icons.chevron_right),onTap:widget.onSelect==null?null:()=>widget.onSelect!(p))),
      ]));
  });
}
