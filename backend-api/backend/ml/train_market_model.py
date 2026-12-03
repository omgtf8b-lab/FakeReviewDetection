"""New reproducible run based on notebook settings, not recovered Colab weights."""
import argparse
import hashlib
import json
import pickle
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, brier_score_loss, classification_report, confusion_matrix, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import LinearSVC
from ml.colab_text import clean_batch, clean_text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    started = time.monotonic()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(args.data)
    required = {'text_', 'label'}
    if not required.issubset(raw.columns):
        raise ValueError('Dataset requires text_ and label columns.')
    rows = raw.dropna(subset=['text_', 'label']).copy()
    rows['target'] = rows.label.map({'OR': 0, 'CG': 1})
    if rows.target.isna().any():
        raise ValueError('Unknown labels: never guess missing or unknown labels.')
    rows['clean_text'] = rows.text_.map(clean_text)
    conflicts = rows.groupby('clean_text').target.nunique()
    conflict_keys = set(conflicts[conflicts > 1].index)
    before = len(rows)
    rows = rows[rows.clean_text.str.len().gt(0) & ~rows.clean_text.isin(conflict_keys)].drop_duplicates('clean_text').reset_index(drop=True)
    print(f'Dataset: {len(raw)} rows; usable unique: {len(rows)}; excluded: {before-len(rows)}', flush=True)
    train, remainder = train_test_split(rows.index, test_size=.30, random_state=42, stratify=rows.target)
    val, test = train_test_split(remainder, test_size=.50, random_state=42, stratify=rows.loc[remainder, 'target'])
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words='english', max_features=5000, min_df=3)
    print(f'Split train={len(train)} validation={len(val)} test={len(test)}. Fitting TF-IDF...', flush=True)
    train_x = vectorizer.fit_transform(rows.loc[train, 'clean_text'])
    model = CalibratedClassifierCV(LinearSVC(C=.05, class_weight='balanced', random_state=42, dual=False), cv=3, n_jobs=1)
    print('Training calibrated Linear SVM (3-fold calibration on training partition only)...', flush=True)
    model.fit(train_x, rows.loc[train, 'target'])
    report = {}
    for name, indices in [('train',train),('validation',val),('test',test)]:
        x = vectorizer.transform(rows.loc[indices, 'clean_text'])
        probabilities = model.predict_proba(x)[:, list(model.classes_).index(1)]
        predictions = model.predict(x)
        actual = rows.loc[indices, 'target']
        report[name] = dict(size=len(indices), accuracy=float(accuracy_score(actual,predictions)),
            roc_auc=float(roc_auc_score(actual,probabilities)), brier_score=float(brier_score_loss(actual,probabilities)),
            classification_report=classification_report(actual,predictions,output_dict=True),
            confusion_matrix=confusion_matrix(actual,predictions).tolist())
        print(f'{name}: accuracy={report[name]["accuracy"]:.4f}, F1(CG)={report[name]["classification_report"]["1"]["f1-score"]:.4f}',flush=True)
        if name == 'test':
            pd.DataFrame(dict(row_index=indices,actual=actual.to_numpy(),predicted=predictions,cg_probability=probabilities)).to_csv(out/'test_predictions.csv',index=False)
    with (out/'svm_model.pkl').open('wb') as handle:
        pickle.dump(model,handle)
    with (out/'vectorizer.pkl').open('wb') as handle:
        pickle.dump(vectorizer,handle)
    pipeline = Pipeline([('clean',FunctionTransformer(clean_batch)),('tfidf',vectorizer),('svm',model)])
    joblib.dump(pipeline,out/'fake_review_model.joblib')
    metadata = dict(model_name='colab_config_tfidf_linear_svm_local',version=datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S'),
        language='en',task='original vs computer generated reviews',sklearn_version=sklearn.__version__,
        data_sha256=hashlib.sha256(Path(args.data).read_bytes()).hexdigest(),data_rows=len(raw),usable_rows=len(rows),
        excluded_rows=before-len(rows),conflicting_normalized_texts=len(conflict_keys),random_state=42,
        train_size=len(train),validation_size=len(val),test_size=len(test),feature_count=len(vectorizer.vocabulary_),
        calibration='sigmoid 3-fold within training split; validation/test excluded',
        preprocessing='ml.colab_text.clean_text: NFC, lowercase, punctuation to spaces, whitespace collapse',
        teencode_dictionary_used=False,vnauto_used=False,vietnamese_training_data_available=False,
        provenance='New local training from available English dataset using notebook hyperparameters; not original group weights',
        accuracy=report['test']['accuracy'],roc_auc=report['test']['roc_auc'],brier_score=report['test']['brier_score'],
        classification_report=report['test']['classification_report'],confusion_matrix=report['test']['confusion_matrix'],
        evaluation=report,elapsed_seconds=round(time.monotonic()-started,2))
    (out/'fake_review_model.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    assigned={int(i):'train' for i in train}
    assigned.update({int(i):'validation' for i in val})
    assigned.update({int(i):'test' for i in test})
    pd.DataFrame(dict(row_index=rows.index,normalized_sha256=[hashlib.sha256(text.encode()).hexdigest() for text in rows.clean_text],split=[assigned[i] for i in rows.index])).to_csv(out/'split_manifest.csv',index=False)
    hashes={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in ['svm_model.pkl','vectorizer.pkl','fake_review_model.joblib']}
    (out/'artifact_sha256.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
    # Reload the actual delivered files and compare their predictions before activation.
    restored = joblib.load(out/'fake_review_model.joblib')
    sample = rows.loc[test[:25],'text_'].tolist()
    expected = model.predict_proba(vectorizer.transform(clean_batch(sample)))
    np.testing.assert_allclose(restored.predict_proba(sample),expected,rtol=1e-12,atol=1e-12)
    print(f'Artifacts saved and reload verified: {out}; elapsed={metadata["elapsed_seconds"]}s',flush=True)


if __name__ == '__main__':
    main()
