from types import SimpleNamespace
from routers.marketplace import review_author


def row(**values):
    return SimpleNamespace(**{'id': 'beauty-1-p1-r8', 'product_id': 'beauty-1-p1',
        'source': 'internal_demo', 'data_kind': 'synthetic', 'user_id': None, **values})


def test_demo_identity_is_stable_and_explicitly_not_a_real_account():
    a = review_author(row())
    assert a == review_author(row())
    assert a['author_id'] == 'demo-beauty-1-p1-user-0008'
    assert a['author_id_basis'] == 'synthetic_scenario'
    assert a['original_user_id'] is None
    assert review_author(row(id='beauty-1-p1-r9'))['author_id'] != a['author_id']


def test_real_fk_is_preserved_even_on_a_demo_review():
    assert review_author(row(user_id=31)) == {'author_id': '31', 'author_id_basis': 'marketplace_user_fk'}


def test_never_invent_identity_for_real_or_unknown_reviews():
    assert review_author(row(data_kind='user_supplied_unverified'))['author_id'] is None
    assert review_author(row(id='other-source-id'))['author_id'] is None
