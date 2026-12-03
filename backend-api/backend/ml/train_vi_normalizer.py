"""Train on original official train split; select settings on dev; test once."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from ml.vi_normalizer import VietnameseNormalizer, tokens


def read(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as handle:
        return [(row['original'],row['normalized']) for row in csv.DictReader(handle)]


def distance(a,b):
    previous = list(range(len(b)+1))
    for i,x in enumerate(a,1):
        current=[i]
        for j,y in enumerate(b,1):
            current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(x!=y)))
        previous=current
    return previous[-1]


def evaluate(model, pairs):
    errors=baseline=words=exact=0
    for source,target in pairs:
        reference=tokens(target)
        actual=model.normalize_tokens(source)
        errors+=distance(actual,reference)
        baseline+=distance(tokens(source),reference)
        words+=len(reference)
        exact+=actual==reference
    return dict(sentences=len(pairs),reference_tokens=words,token_edit_errors=errors,baseline_edit_errors=baseline,
        word_error_rate=errors/max(words,1),baseline_word_error_rate=baseline/max(words,1),
        error_reduction=1-errors/max(baseline,1),sentence_exact_match=exact/max(len(pairs),1))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--data-dir',required=True)
    p.add_argument('--output-dir',required=True)
    args=p.parse_args()
    data=Path(args.data_dir);out=Path(args.output_dir);out.mkdir(parents=True,exist_ok=True)
    raw={name:read(data/f'{name}.csv') for name in ['train','dev','test']}
    # Remove normalized-input overlap across partitions before fitting/evaluation.
    seen=set();splits={};removed={}
    for name,pairs in raw.items():
        keep=[]
        for source,target in pairs:
            key=' '.join(tokens(source))
            if key not in seen and key:
                keep.append((source,target));seen.add(key)
        splits[name]=keep;removed[name]=len(pairs)-len(keep)
    occurrences=Counter();changes=defaultdict(Counter)
    for source,target in splits['train']:
        a,b=tokens(source),tokens(target)
        for i in range(len(a)):
            for n in (1,2,3):
                if i+n<=len(a):occurrences[tuple(a[i:i+n])]+=1
        for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
            if tag=='replace' and 1<=j-i<=3 and 1<=l-k<=6:
                changes[tuple(a[i:j])][tuple(b[k:l])]+=1
            if tag=='replace' and j-i == l-k and j-i > 1:
                for left,right in zip(a[i:j],b[k:l]):
                    if left != right:
                        changes[(left,)][(right,)]+=1
    candidates=[]
    for source,counts in changes.items():
        target,support=counts.most_common(1)[0]
        candidates.append(dict(source=list(source),target=list(target),support=support,confidence=support/occurrences[source]))
    print('Official split sizes:',{name:len(rows) for name,rows in splits.items()},'candidates:',len(candidates),flush=True)
    trials=[];best=None
    for support,confidence in [(2,.5),(2,.65),(2,.8),(3,.8),(3,.9),(5,.9)]:
        rules=[r for r in candidates if r['support']>=support and r['confidence']>=confidence]
        metrics=evaluate(VietnameseNormalizer(rules=rules),splits['dev'])
        trial=dict(min_support=support,min_confidence=confidence,rules=len(rules),dev=metrics)
        trials.append(trial)
        print('Dev selection:',support,confidence,'rules',len(rules),'WER',round(metrics['word_error_rate'],4),flush=True)
        if best is None or metrics['token_edit_errors']<best[0]:best=(metrics['token_edit_errors'],trial,rules)
    _,choice,rules=best
    model=VietnameseNormalizer(rules=rules)
    test=evaluate(model,splits['test'])
    metadata=dict(task='Vietnamese lexical normalization, not spam classification',language='vi',
        version=datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S'),model='learned_ngram_rewrite_baseline',
        source='https://github.com/ngxtnhi/ViLexNorm',license='CC-BY-NC-SA-4.0; research use',
        citation='Nguyen, Le, Nguyen (2024). ViLexNorm. https://aclanthology.org/2024.eacl-long.85/',
        split_sizes={n:len(s) for n,s in splits.items()},removed_overlap_or_empty=removed,
        data_sha256={n:hashlib.sha256((data/f'{n}.csv').read_bytes()).hexdigest() for n in raw},
        selection=choice,dev_trials=trials,test=test,metrics_scope='lowercased Unicode-tokenized text; baseline metrics, not paper reproduction',
        evaluation_status='Official test has been inspected during iterative development; requires fresh external validation',
        protected_ambiguous_tokens=sorted(model.protected_tokens),
        commerce_overrides={" ".join(k):" ".join(v) for k,v in model.commerce_overrides.items()},
        override_provenance='Explicit application-domain safeguards, not learned labels; not included in general benchmark',
        limitations=['Does not detect spam or verify accounts','Dictionary rewrites can be context-ambiguous','Unknown words remain unchanged','General social-media corpus differs from product reviews'])
    target=out/'vi_normalizer.json'
    target.write_text(json.dumps(dict(metadata=metadata,rules=rules),ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'normalizer_metrics.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    restored=VietnameseNormalizer(target)
    assert all(restored.normalize(a)==model.normalize(a) for a,_ in splits['test'][:20])
    print('TEST:',json.dumps(test),'saved:',target,flush=True)


if __name__=='__main__':main()
