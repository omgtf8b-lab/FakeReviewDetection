import pytest
from services.review_quality import label_only_text,tiny_image_url_hint
from services.link_analysis import analyze,media_evidence


@pytest.mark.parametrize('text,expected',[('Design:',True),(' Chất lượng: ',True),
    ('Design: đẹp',False),('Nội dung tổng hợp',False)])
def test_label_fragment_is_separate_from_review_content(text,expected):
    assert label_only_text(text)==expected


def test_tiny_image_url_hint_is_not_a_claim_that_file_is_an_icon():
    assert tiny_image_url_hint('https://example.test/ui-22-22.png?x=1')
    assert not tiny_image_url_hint('https://example.test/review-800-600.png')


def test_repeated_tiny_image_is_preserved_but_not_used_as_spam_evidence():
    rows=[{'id':str(i),'text':'Design:','images':['https://example.test/ui-22-22.png']} for i in range(2)]
    media=media_evidence(rows)
    assert media['image_references']==2
    assert media['excluded_small_image_references']==2
    assert media['duplicate_groups']==[]
    result=analyze({'url':'https://www.lazada.vn/products/pdp-i123-s456.html','reviews':rows})
    assert result['summary']['label_only_fragments']==2
    assert result['summary']['analysis_review_count']==0
    assert result['summary']['signal_percentage'] is None
    assert result['reviews'][0]['text']=='Design:'
    assert result['reviews'][0]['assessment']=='insufficient_data'
    assert result['reviews'][0]['signals']==[]
    assert result['reviews'][0]['model_analysis']['score'] is None


def test_same_ordinary_image_remains_a_reuse_signal():
    rows=[{'id':str(i),'text':'Nội dung tổng hợp','images':['https://example.test/review-800-600.png']} for i in range(2)]
    assert media_evidence(rows)['duplicate_groups'][0]['method']=='same_url'
