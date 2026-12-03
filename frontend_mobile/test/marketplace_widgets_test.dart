import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:frontend_mobile/marketplace/market_screens.dart';
import 'package:frontend_mobile/marketplace/market_admin.dart';
import 'package:frontend_mobile/marketplace/market_api.dart';
import 'package:frontend_mobile/models/user.dart';
import 'package:frontend_mobile/services/auth_state.dart';
import 'package:frontend_mobile/services/workspace_api.dart';

void main(){
  final shop=<String,dynamic>{'id':'home-1','name':'Shop thử','category':'Gia dụng','city':'TP.HCM','email':'shop@example.com','description':'Cửa hàng thử nghiệm','ownerId':'2','status':'active'};
  final product=<String,dynamic>{'id':'home-1-p1','shopId':'home-1','name':'Sản phẩm thử','category':'Gia dụng','price':10000,'stock':10,'sold':50,'reviewCount':40,'bestseller':true,'data_kind':'synthetic','image':'','art':'appliance','description':'Thông tin sản phẩm'};
  final catalog=<String,dynamic>{'shops':[shop],'products':[product],'users':[{'id':'2','name':'Chủ shop','role':'SHOP_OWNER','status':'active'}],'reviews':[],'reviewTotal':40,'pendingTotal':0};
  setUp(()=>AuthState.instance.setSessionForTesting());
  tearDown(()=>AuthState.instance.setSessionForTesting());
  testWidgets('shop, product and analysis navigation retains demo review evidence', (tester)async{
    tester.view.physicalSize=const Size(430,932);
    tester.view.devicePixelRatio=1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    WorkspaceApi.clientFactory=()=>MockClient((request)async{
      final data=request.url.path.endsWith('/reviews')?{'items':[for(var i=0;i<40;i++){'id':'r-$i','productId':product['id'],'author':'Khách $i','content':'Nội dung nhận xét số $i','rating':5,'date':'2026-11-01','data_kind':'synthetic','status':'approved'}],'total':40}:catalog;
      return http.Response(jsonEncode(data),200,headers:{'content-type':'application/json; charset=utf-8'});
    });
    await tester.pumpWidget(MaterialApp(home:MarketShopScreen(shop:shop,catalog:catalog)));
    await tester.ensureVisible(find.text('Sản phẩm thử'));await tester.tap(find.text('Sản phẩm thử'));await tester.pumpAndSettle();
    expect(find.text('Chi tiết sản phẩm'),findsOneWidget);
    await tester.ensureVisible(find.text('Xác minh đánh giá').first);await tester.tap(find.text('Xác minh đánh giá').first);await tester.pumpAndSettle();
    expect(find.text('Có thể cân nhắc mua'),findsOneWidget);
    expect(find.textContaining('ID tài khoản:'),findsNothing);
    expect(find.textContaining('user001'),findsNothing);
    expect(find.textContaining('ID thuộc nhóm cảnh báo'),findsNothing);
    await tester.scrollUntilVisible(find.text('Bình luận và bằng chứng'),300,scrollable:find.byType(Scrollable).first);await tester.pumpAndSettle();
    expect(find.text('Bình luận và bằng chứng'),findsOneWidget);
    expect(tester.takeException(),isNull);
    await tester.pumpWidget(const SizedBox());
  });
  testWidgets('admin product form submits to the shared Marketplace API',(tester)async{
    AuthState.instance.setSessionForTesting(token:'test',user:const User(id:1,email:'admin@example.com',role:'admin',isActive:true));
    Json? submitted;
    WorkspaceApi.clientFactory=()=>MockClient((request)async{
      if(request.method=='POST'){expect(request.url.path,'/api/marketplace/products');submitted=Map<String,dynamic>.from(jsonDecode(request.body) as Map);}
      return http.Response(jsonEncode(request.method=='POST'?{'id':'new-product'}:catalog),200,headers:{'content-type':'application/json; charset=utf-8'});
    });
    await tester.pumpWidget(const MaterialApp(home:MarketAdminScreen()));await tester.pumpAndSettle();
    await tester.tap(find.byType(DropdownButtonFormField<String>).first);await tester.pumpAndSettle();await tester.tap(find.text('Sản phẩm').last);await tester.pumpAndSettle();
    await tester.tap(find.byType(FloatingActionButton));await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextFormField,'Tên'),'Sản phẩm mới');
    await tester.enterText(find.widgetWithText(TextFormField,'Giá bán'),'25000');
    await tester.enterText(find.widgetWithText(TextFormField,'Tồn kho'),'12');
    await tester.ensureVisible(find.widgetWithText(TextFormField,'Mô tả'));await tester.enterText(find.widgetWithText(TextFormField,'Mô tả'),'Thông tin sản phẩm mới');
    await tester.ensureVisible(find.text('Lưu thay đổi'));await tester.tap(find.text('Lưu thay đổi'));await tester.pumpAndSettle();
    expect(submitted?['shopId'],'home-1');expect(submitted?['price'],25000);expect(submitted?['stock'],12);
    expect(tester.takeException(),isNull);await tester.pumpWidget(const SizedBox());
  });
}
