"""QA evidence counts only; not the user-supplied 18 acceptance gates."""
from scripts.verify_real_shopee_pipeline import count_unique_source_ids

def test_absent_source_ids_never_count_null_as_one_unique_identity():
    assert count_unique_source_ids([{'source_review_id':None}]*10)==0

def test_only_internal_reader_ids_do_not_become_source_id_coverage():
    assert count_unique_source_ids([{'id':'visible-a'},{'id':'local-b','source_review_id':' '}])==0

def test_actual_source_identity_deduplicates_independently_of_internal_ids():
    assert count_unique_source_ids([{'id':'local-1','source_review_id':'source-1'},{'id':'local-2','source_review_id':'source-1'},{'source_review_id':'source-2'},{'source_review_id':None}])==2
