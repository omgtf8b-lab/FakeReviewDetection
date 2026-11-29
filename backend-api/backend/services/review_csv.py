"""Bounded UTF-8 CSV import; CSV is evidence input, never executable code."""
import csv
import io
import json


def parse_review_csv(payload):
    if len(payload)>2_000_000:raise ValueError('CSV tối đa 2 MB.')
    try:content=payload.decode('utf-8-sig')
    except UnicodeDecodeError:raise ValueError('CSV cần lưu bằng UTF-8.') from None
    reader=csv.DictReader(io.StringIO(content,newline=''),strict=True)
    allowed={'id','source_review_id','author_id','text','rating','created_at','language','images','videos'}
    try:headers=reader.fieldnames or []
    except csv.Error:raise ValueError('CSV có dòng tiêu đề không hợp lệ.') from None
    if 'text' not in headers or len(headers)!=len(set(headers)) or not set(headers)<=allowed:
        raise ValueError('CSV cần cột text; chỉ dùng các cột của mẫu CSV, không trùng tên cột.')
    rows=[]
    try:
        for number,row in enumerate(reader,start=2):
            if len(rows)>=20000:raise ValueError('Mỗi lần nhập tối đa 20000 review.')
            if None in row or any(value is None for value in row.values()):raise ValueError(f'Dòng {number} có số cột không hợp lệ.')
            value={key:item for key,item in row.items() if item!=''}
            value.setdefault('text','')
            # Blank source IDs are explicitly missing, never promoted from an internal key.
            if 'source_review_id' in headers:value['source_review_id']=row['source_review_id'] or None
            for kind in ('images','videos'):
                if kind in value:
                    try:value[kind]=json.loads(value[kind])
                    except ValueError:raise ValueError(f'Dòng {number}: {kind} cần là mảng JSON URL HTTPS.') from None
                    if not isinstance(value[kind],list):raise ValueError(f'Dòng {number}: {kind} cần là mảng.')
            rows.append(value)
    except csv.Error:raise ValueError('CSV sai cấu trúc dấu nháy hoặc phân cách.') from None
    if not rows:raise ValueError('CSV chưa có review.')
    return rows
