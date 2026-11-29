import csv
from scripts.audit_vi_dataset import audit, fingerprint


def write(tmp_path, rows):
    p=tmp_path/'labels.csv'
    with p.open('w',encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(['text','label','split']);writer.writerows(rows)
    return p


def valid():
    return [(f'Bình luận {split} {label} 😊',label,split) for split in ('train','validation','test') for label in ('spam','no_signal')]


def test_valid_audit_is_aggregate_only(tmp_path):
    result=audit(write(tmp_path,valid()))
    assert result['status']=='PASS' and result['counts']=={'train':2,'validation':2,'test':2}
    assert not result['training_performed'] and not result['raw_text_exported']
    assert 'Bình luận' not in str(result)


def test_cross_split_duplicate_and_conflict_rejected(tmp_path):
    rows=valid();rows.append((rows[0][0],'no_signal','test'))
    result=audit(write(tmp_path,rows))
    assert result['status']=='FAIL'
    assert {'cross_split_duplicate','conflicting_labels'} <= set(result['issues'])


def test_or_cg_not_silently_mapped(tmp_path):
    result=audit(write(tmp_path,valid()+[('Review tiếng Anh','CG','train')]))
    assert 'unapproved_label_mapping' in result['issues']


def test_normalization_keeps_diacritics_and_emoji():
    assert fingerprint('TỐT  😊')==fingerprint('tốt 😊')
    assert fingerprint('tốt 😊')!=fingerprint('tot')
