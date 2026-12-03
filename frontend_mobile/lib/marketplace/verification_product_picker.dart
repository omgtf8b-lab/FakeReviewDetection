import 'package:flutter/material.dart';
import 'market_api.dart';

class VerificationProductPicker extends StatefulWidget {
  final ValueChanged<Json> onSelect;
  const VerificationProductPicker({super.key, required this.onSelect});
  @override
  State<VerificationProductPicker> createState() => _VerificationProductPickerState();
}

class _VerificationProductPickerState extends State<VerificationProductPicker> {
  late final Future<Json> catalog = MarketApi.catalog();
  String query = '';
  String normalized(String value) {
    var result=value.toLowerCase();
    for (final entry in {'[àáạảãâầấậẩẫăằắặẳẵ]':'a','[èéẹẻẽêềếệểễ]':'e','[ìíịỉĩ]':'i','[òóọỏõôồốộổỗơờớợởỡ]':'o','[ùúụủũưừứựửữ]':'u','[ỳýỵỷỹ]':'y','đ':'d'}.entries) {
      result=result.replaceAll(RegExp(entry.key), entry.value);
    }
    return result.trim();
  }
  @override
  Widget build(BuildContext context) => SafeArea(child: Padding(
    padding: EdgeInsets.fromLTRB(20,20,20,MediaQuery.of(context).viewInsets.bottom+12),
    child: SizedBox(height: MediaQuery.sizeOf(context).height*.65,child: Column(children: [
      const Text('Tìm sản phẩm để xác minh',style: TextStyle(fontSize:19,fontWeight:FontWeight.w800)),
      const SizedBox(height:16),
      TextField(autofocus:true,decoration:const InputDecoration(labelText:'Tên sản phẩm hoặc shop',prefixIcon:Icon(Icons.search)),onChanged:(value)=>setState(()=>query=normalized(value))),
      const SizedBox(height:10),
      Expanded(child:FutureBuilder<Json>(future:catalog,builder:(context,snapshot){
        if(snapshot.hasError)return const Center(child:Text('Chưa tải được danh sách sản phẩm.'));
        if(!snapshot.hasData)return const Center(child:CircularProgressIndicator());
        final data=snapshot.data!;
        final shops={for(final shop in items(data,'shops')) '${shop['id']}':'${shop['name']}'};
        final matches=items(data,'products').where((p)=>query.isEmpty || normalized('${p['name']} ${p['id']} ${shops['${p['shopId']}']}').contains(query)).toList();
        if(matches.isEmpty)return const Center(child:Text('Không tìm thấy sản phẩm phù hợp.'));
        return ListView.builder(itemCount:matches.length,itemBuilder:(context,index){final p=matches[index];return ListTile(
          title:Text('${p['name']}'),subtitle:Text(shops['${p['shopId']}']??''),trailing:const Icon(Icons.arrow_forward),onTap:()=>widget.onSelect(p));});
      })),
    ])),
  ));
}
