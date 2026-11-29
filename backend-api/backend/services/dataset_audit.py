"""Local-only leakage/schema audit; emits counts, never review text or author IDs."""
from collections import Counter,defaultdict
import hashlib
import unicodedata


def audit_rows(rows):
    splits=Counter();labels=Counter();raw_splits=Counter();seen=defaultdict(set)
    labelled=defaultdict(set);products=defaultdict(set);authors=defaultdict(set)
    total=invalid=empty=missing_product=missing_author=missing_multi=0
    aliases={'train':'train','test':'test','dev':'validation','val':'validation','valid':'validation','validation':'validation'}
    for row in rows:
        total+=1
        if total>200_000:raise ValueError('Audit limited to 200000 rows')
        raw_split=str(row.get('type',row.get('split',''))).lower().strip()
        split=aliases.get(raw_split);raw_splits[raw_split]+=1
        content=row.get('Comment',row.get('comment',row.get('text','')))
        if not isinstance(content,str) or not content.strip():empty+=1;continue
        try:
            binary=int(str(row.get('Label',row.get('label',''))))
            multi=row.get('SpamLabel');multi=None if multi in (None,'') else int(str(multi))
            if binary not in (0,1) or multi not in (None,0,1,2,3) or split is None:raise ValueError()
            if multi is not None and binary!=int(multi!=0):raise ValueError()
        except (ValueError,TypeError):invalid+=1;continue
        if multi is None:missing_multi+=1
        splits[split]+=1;labels[str(binary)]+=1
        normalized=' '.join(unicodedata.normalize('NFKC',content).casefold().split())
        key=hashlib.sha256(normalized.encode()).hexdigest()
        seen[key].add(split);labelled[key].add((binary,multi))
        product=row.get('product_id')
        if not product:missing_product+=1
        else:products[(row.get('platform','unknown'),str(product))].add(split)
        author=row.get('author_id')
        if not author:missing_author+=1
        else:authors[(row.get('platform','unknown'),str(author))].add(split)
    cross_text=sum(len(group)>1 for group in seen.values())
    cross_products=sum(len(group)>1 for group in products.values())
    conflicts=sum(len(group)>1 for group in labelled.values())
    cross_authors=sum(len(group)>1 for group in authors.values())
    return {'rows':total,'valid_rows':sum(splits.values()),'invalid_label_or_split_rows':invalid,
        'empty_text_rows':empty,'split_counts':dict(splits),'original_split_counts':dict(raw_splits),
        'binary_label_counts':dict(labels),'missing_multiclass_labels':missing_multi,
        'normalized_text_groups_crossing_splits':cross_text,'conflicting_label_groups':conflicts,
        'product_groups_crossing_splits':cross_products,'rows_without_product_id':missing_product,
        'author_groups_crossing_splits':cross_authors,'rows_without_author_id':missing_author,
        'product_leakage_verification':'UNVERIFIED' if missing_product else 'GROUP_IDS_PRESENT_REVIEW_REQUIRED',
        'author_leakage_verification':'UNVERIFIED' if missing_author else 'GROUP_IDS_PRESENT_REVIEW_REQUIRED',
        'missing_expected_splits':sorted({'train','validation','test'}-set(splits)),
        'status':'REVIEW_REQUIRED' if not total or invalid or empty or cross_text or cross_products or cross_authors or conflicts or 'test' not in splits else 'READY_FOR_MANUAL_REVIEW',
        'license_review_required':True,'training_approved':False,'network_used':False}
