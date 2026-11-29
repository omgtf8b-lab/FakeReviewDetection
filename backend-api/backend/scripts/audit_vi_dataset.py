"""Offline CSV split audit, no training, deserialization, network or raw-text output."""
import argparse
import csv
import hashlib
import json
import unicodedata
from collections import Counter
from pathlib import Path


def fingerprint(text):
    return hashlib.sha256(' '.join(unicodedata.normalize('NFC', text).casefold().split()).encode()).hexdigest()


def audit(path):
    counts=Counter(); labels=Counter(); seen={}; duplicates=0; issues=set()
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        rows=csv.DictReader(stream)
        if not {'text','label','split'}.issubset(rows.fieldnames or []):
            raise ValueError('required_columns_text_label_split')
        for row in rows:
            text=row['text'] or ''; label=row['label']; split=row['split']
            if not text.strip(): issues.add('empty_text')
            if label not in ('spam','no_signal'): issues.add('unapproved_label_mapping')
            if split not in ('train','validation','test'): issues.add('invalid_split')
            counts[split]+=1; labels[split+':'+label]+=1
            key=fingerprint(text)
            if key in seen:
                duplicates+=1; old_split,old_label=seen[key]
                if old_split!=split:issues.add('cross_split_duplicate')
                if old_label!=label:issues.add('conflicting_labels')
            else: seen[key]=(split,label)
    for split in ('train','validation','test'):
        if not counts[split]:issues.add('missing_'+split)
        for label in ('spam','no_signal'):
            if not labels[split+':'+label]:issues.add('missing_class_in_'+split)
    return {'status':'FAIL' if issues else 'PASS','scope':'dataset_structure_not_label_truth_or_model_quality',
            'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'counts':dict(counts),
            'label_counts':dict(labels),'duplicate_rows':duplicates,'issues':sorted(issues),
            'training_performed':False,'raw_text_exported':False,
            'limitations':['Requires independent license/task/annotation review','Exact normalized duplicate check does not detect paraphrases or shared author/product leakage']}


def main():
    p=argparse.ArgumentParser();p.add_argument('csv',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit(a.csv);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0 if result['status']=='PASS' else 1

if __name__=='__main__':raise SystemExit(main())
