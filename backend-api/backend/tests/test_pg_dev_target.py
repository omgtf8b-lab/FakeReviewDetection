import json
import pytest
from scripts.pg_collection_preflight import approved_target


def target(tmp_path, **changes):
    data=dict(purpose='fake-review-dev-only',approved_by_user=True,host='127.0.0.1',port=55433,database='frd_test_acceptance',username='frd_test_runner')
    data.update(changes);p=tmp_path/'target.json';p.write_text(json.dumps(data));return p


def test_loopback_default(tmp_path):
    assert approved_target(target(tmp_path))['port']==55433


def test_explicit_container_address(tmp_path):
    assert approved_target(target(tmp_path,connection_mode='docker_published',expected_server_address='172.18.0.2'))['expected_server_address']=='172.18.0.2'


@pytest.mark.parametrize('changes',[{'approved_by_user':False},{'port':5432},{'port':55432},{'host':'0.0.0.0'}, {'expected_server_address':'172.18.0.2'},{'connection_mode':'docker_published','expected_server_address':'8.8.8.8'}])
def test_unapproved_or_unsafe_target_rejected(tmp_path,changes):
    with pytest.raises(ValueError):approved_target(target(tmp_path,**changes))
