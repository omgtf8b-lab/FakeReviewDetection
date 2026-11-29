"""Audit only a locally supplied, lawfully obtained CSV. Does not download or train."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from services.dataset_audit import audit_rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.input.resolve()==args.output.resolve():parser.error('Output must not overwrite input')
    with args.input.open(encoding='utf-8-sig',newline='') as stream:report=audit_rows(csv.DictReader(stream))
    fingerprint=hashlib.sha256()
    with args.input.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):fingerprint.update(block)
    report['input_sha256']=fingerprint.hexdigest()
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2))


if __name__=='__main__':main()
