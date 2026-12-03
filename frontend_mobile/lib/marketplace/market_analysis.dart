import 'market_api.dart';

int cautionProductCount(String shopId) {
  if (const {'home-2','fashion-1','beauty-3','cooling-1','home-6'}.contains(shopId)) return 7;
  final parts=shopId.split('-');
  return 1+(['home','fashion','beauty','cooling'].indexOf(parts[0])+int.parse(parts[1]))%3;
}

int catalogSlot(String sector,int shop,int product) {
  final group=['home','fashion','beauty','cooling'].indexOf(sector);
  return (shop<=5 ? group*125+(shop-1)*25 : 500+group*50+(shop-6)*25)+product-1;
}

Map<String, String> accountLabels(List<Json> rows) {
  final labels = <String, String>{};
  for (final row in rows) {
    final id = '${row['author_id'] ?? ''}'.trim();
    if (id.isEmpty ||
        id.startsWith('seed-') ||
        RegExp(
          r'^(unknown|null|none|hidden|undefined|n/a|0)$',
          caseSensitive: false,
        ).hasMatch(id))
      continue;
    final cluster = RegExp(r'^demo-cluster-(\d+)$').firstMatch(id);
    final regular = RegExp(
      r'^demo-(home|fashion|beauty|cooling)-([1-7])-p(\d+)-user-(\d+)$',
    ).firstMatch(id);
    var number = labels.length + 1;
    if (cluster != null) {
      number = int.parse(cluster[1]!);
    } else if (regular != null) {
      final slot = catalogSlot(regular[1]!,int.parse(regular[2]!),int.parse(regular[3]!));
      number = 1000 + slot * 4000 + int.parse(regular[4]!);
    } else if (RegExp(r'^[1-9]\d*$').hasMatch(id)) {
      number = int.parse(id);
    }
    labels.putIfAbsent(id, () => 'user${number.toString().padLeft(3, '0')}');
  }
  return labels;
}

String? scenarioFor(Json product) {
  if (product['data_kind'] != 'synthetic') return null;
  final m = RegExp(
    r'^(home|fashion|beauty|cooling)-([1-7])-p([1-9]|1\d|2[0-5])$',
  ).firstMatch('${product['id']}');
  if (m == null || product['shopId'] != '${m[1]}-${m[2]}') return null;
  return int.parse(m[3]!) <= 25-cautionProductCount('${product['shopId']}') ? 'favorable' : 'caution';
}

double rounded(num value) => (value * 100).round() / 100;
bool validRating(dynamic n) => n is num && n.isFinite && n >= 1 && n <= 5;

Json? summarize(List<Json> rows) {
  if (rows.isEmpty) return null;
  final accounts = <String, Json>{};
  num sum = 0;
  var rated = 0, flagged = 0, positive = 0, missing = 0;
  for (final row in rows) {
    final flag =
        (row['signals'] as List? ?? []).isNotEmpty ||
        row['assessment_group'] == 'suspected_spam';
    if (flag) flagged++;
    final rate = row['rating'];
    final ok = validRating(rate);
    if (ok) {
      sum += rate as num;
      rated++;
      if (rate >= 4) positive++;
    }
    final id = '${row['author_id'] ?? ''}'.trim();
    if (id.isEmpty ||
        id.startsWith('seed-') ||
        RegExp(
          r'^(unknown|null|none|hidden|undefined|n/a|0)$',
          caseSensitive: false,
        ).hasMatch(id)) {
      missing++;
      continue;
    }
    final a = accounts.putIfAbsent(
      id,
      () => {'sum': 0.0, 'ratings': 0, 'flagged': false},
    );
    a['flagged'] = a['flagged'] == true || flag;
    if (ok) {
      a['sum'] = (a['sum'] as num) + (rate as num);
      a['ratings'] = (a['ratings'] as int) + 1;
    }
  }
  final ratedAccounts = accounts.values
      .where((a) => (a['ratings'] as int) > 0)
      .toList();
  final means = ratedAccounts
      .map((a) => (a['sum'] as num) / (a['ratings'] as num))
      .toList();
  final flagIds = accounts.values.where((a) => a['flagged'] == true).length;
  return {
    'totalReviews': rows.length,
    'flaggedReviews': flagged,
    'positiveReviews': positive,
    'flaggedPercent': rounded(100 * flagged / rows.length),
    'averageStars': rated == 0 ? null : rounded(sum / rated),
    'ratedReviews': rated,
    'uniqueIds': accounts.length,
    'ratedIds': ratedAccounts.length,
    'highIds': means.where((v) => v >= 4).length,
    'lowIds': means.where((v) => v <= 2).length,
    'averageStarsById': means.isEmpty
        ? null
        : rounded(means.reduce((a, b) => a + b) / means.length),
    'flaggedIds': flagIds,
    'flaggedIdPercent': accounts.isEmpty
        ? null
        : rounded(100 * flagIds / accounts.length),
    'missingIds': missing,
  };
}

Json? demoAnalysis(Json product, List<Json> reviews) {
  final scenario = scenarioFor(product);
  if (scenario == null) return null;
  final rows = reviews
      .where(
        (r) =>
            r['productId'] == product['id'] &&
            r['data_kind'] == 'synthetic' &&
            r['status'] == 'approved',
      )
      .toList();
  if (rows.isEmpty) return null;
  final eligible = rows
      .where(
        (r) =>
            '${r['content'] ?? ''}'.trim().isNotEmpty &&
            validRating(r['rating']),
      )
      .toList();
  final productNumber = int.parse('${product['id']}'.split('-p').last),
      shopNumber = int.parse('${product['shopId']}'.split('-').last);
  final target = scenario == 'favorable'
      ? 20 + (productNumber + shopNumber) % 10
      : 35 + (productNumber + shopNumber) % 6;
  final min = (rows.length * .2).ceil(), max = (rows.length * .4).floor();
  final flagCount = ((rows.length * target / 100).round()).clamp(
    min <= max ? min : 0,
    max,
  );
  final positiveIndices = [
    for (var i = 0; i < rows.length; i++)
      if (validRating(rows[i]['rating']) &&
          (rows[i]['rating'] as num) >= 4 &&
          '${rows[i]['content'] ?? ''}'.trim().isNotEmpty)
        i,
  ];
  final positiveSet = positiveIndices.toSet();
  final other = [
    for (var i = 0; i < rows.length; i++)
      if (!positiveSet.contains(i)) i,
  ];
  final flagged =
      (scenario == 'favorable'
              ? [...other, ...positiveIndices]
              : [...positiveIndices, ...other])
          .take(flagCount)
          .toSet();
  final p = positiveIndices.where((i) => !flagged.contains(i)).length,
      n = eligible.length;
  final score = n >= 30 && n / rows.length >= .5 ? rounded(100 * p / n) : null;
  final percent = rounded(100 * flagCount / rows.length);
  final status = score == null
      ? 'INSUFFICIENT_EVIDENCE'
      : score < 40 || percent >= 40
      ? 'CAUTION'
      : score >= 60
      ? 'CONSIDER'
      : 'REVIEW_MORE';
  final warnings = <String, int>{};
  var warningIndex = 0, normalIndex = 0;
  final output = <Json>[];
  for (var i = 0; i < rows.length; i++) {
    final row = rows[i], flag = flagged.contains(i);
    final sequence = flag ? (warningIndex++ ~/ 5) + 1 : ++normalIndex;
    final sector = [
      'home',
      'fashion',
      'beauty',
      'cooling',
    ].indexOf('${product['id']}'.split('-')[0]);
    final slot = catalogSlot(['home','fashion','beauty','cooling'][sector],shopNumber,productNumber);
    final uid = flag
        ? 'demo-cluster-${((slot + sequence - 1) % 28 + 1).toString().padLeft(3, '0')}'
        : 'demo-${product['id']}-user-${sequence.toString().padLeft(4, '0')}';
    if (flag) warnings[uid] = (warnings[uid] ?? 0) + 1;
    output.add({
      'id': row['id'],
      'source_review_id': row['id'],
      'text': row['content'],
      'rating': row['rating'],
      'created_at': row['date'],
      'author_id': uid,
      'author_id_basis': 'synthetic_scenario',
      'data_kind': 'synthetic',
      'assessment_group': flag ? 'suspected_spam' : 'low_signals',
      'signals': flag
          ? [
              {
                'code': 'explicit_scenario_assumption',
                'message': 'Nhóm cảnh báo trong tình huống minh họa; chưa phải kết quả phát hiện AI.',
              },
            ]
          : [],
      'images': <String>[],
      'videos': <String>[],
    });
  }
  return {
    'presentation_only': true,
    'scenario': scenario,
    'product': {'name': product['name']},
    'reviews': output,
    'purchase_support': {
      'status': status,
      'score': score,
      'data_kind': 'synthetic',
      'numerator_positive_low_signal': p,
      'denominator_joint_eligible': n,
      'selected_reviews': rows.length,
    },
    'review_summary': summarize(output),
    'assumed_signals': {'flagged_reviews': flagCount, 'percent': percent},
    'warning_accounts': [
      for (final e in warnings.entries) {'user_id': e.key, 'reviews': e.value},
    ],
  };
}
