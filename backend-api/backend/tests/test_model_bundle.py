import hashlib
import json
import pytest
from services.model_bundle import audit_bundle


def bundle(tmp_path):
    (tmp_path/'model.bin').write_bytes(b'synthetic non-executable artifact')
    value={'model_version':'fixture-only','languages':['vi'],'task':'review_spam',
           'labels':{'0':'no_signal','1':'spam'},'runtime_dependencies':{},'calibrated':False,
           'files':{'model.bin':hashlib.sha256((tmp_path/'model.bin').read_bytes()).hexdigest()}}
    (tmp_path/'manifest.json').write_text(json.dumps(value))
    return value


def test_bundle_integrity_does_not_claim_inference_or_accuracy(tmp_path):
    bundle(tmp_path)
    result=audit_bundle(tmp_path)
    assert result['integrity_ok']
    assert not result['inference_validated']
    assert not result['deployment_approved']


def test_changed_model_is_rejected(tmp_path):
    bundle(tmp_path)
    (tmp_path/'model.bin').write_bytes(b'changed')
    with pytest.raises(ValueError,match='checksum'):audit_bundle(tmp_path)


def test_path_escape_is_rejected(tmp_path):
    value=bundle(tmp_path)
    value['files']={'../outside.bin':'0'*64}
    (tmp_path/'manifest.json').write_text(json.dumps(value))
    with pytest.raises(ValueError,match='outside'):audit_bundle(tmp_path)


@pytest.mark.parametrize('key,value',[
    ('model_version',''),('languages','vi'),('languages',['vi','vi']),
    ('languages',[{}]),('labels',{'0':'spam','1':'spam'}),
    ('labels',['spam']),('runtime_dependencies',['torch']),
    ('runtime_dependencies',{'torch':None}),('files',['model.bin']),
    ('files',{'model.bin':'not-a-sha256'}),
])
def test_malformed_manifest_contract_rejected(tmp_path,key,value):
    manifest=bundle(tmp_path)
    manifest[key]=value
    (tmp_path/'manifest.json').write_text(json.dumps(manifest))
    with pytest.raises(ValueError):audit_bundle(tmp_path)
