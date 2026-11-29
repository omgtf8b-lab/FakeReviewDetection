"""Synthetic driver checks; NOT live collection or database tests."""
from selenium.common.exceptions import TimeoutException
from services.browser_collector import read_rendered,DOM_SCRIPT
from test_pagination_identity import rendered_driver


def test_jsonld_sample_does_not_become_fake_new_pages(monkeypatch):
    driver=rendered_driver(monkeypatch,[[],[]])
    type(driver).page_source='<script type="application/ld+json">{"@type":"Review","reviewBody":"SYNTHETIC embedded sample"}</script>'
    import selenium.webdriver.support.ui as ui
    class Wait:
        def __init__(self,*args,**kwargs):pass
        def until(self,callback):
            if not callback(driver):raise TimeoutException()
    monkeypatch.setattr(ui,'WebDriverWait',Wait)
    result=read_rendered(driver,driver.current_url,1000)
    assert len(result['reviews'])==1 and driver.page==0
    assert result['collection_stop_reason']=='embedded_sample_only'
    assert result['browser_page_log'][0]['read_method']=='embedded_jsonld'
    assert result['reviews'][0]['source_review_id'] is None


def test_empty_loading_view_does_not_satisfy_pagination_wait(monkeypatch):
    driver=rendered_driver(monkeypatch,[[{'id':'1','text':'SYNTHETIC first'}],[{'id':'2','text':'SYNTHETIC second'}]])
    original=driver.execute_script;calls=0
    def execute(script,*args):
        nonlocal calls
        if script==DOM_SCRIPT and driver.page==1:
            calls+=1
            if calls==1:return {'reviews':[],'name':'SYNTHETIC loading'}
        return original(script,*args)
    driver.execute_script=execute
    import selenium.webdriver.support.ui as ui
    class Wait:
        def __init__(self,*args,**kwargs):pass
        def until(self,callback):
            for _ in range(3):
                if callback(driver):return True
            raise TimeoutException()
    monkeypatch.setattr(ui,'WebDriverWait',Wait)
    result=read_rendered(driver,driver.current_url,1000)
    assert [r['source_review_id'] for r in result['reviews']]==['1','2']
    assert [r['new_reviews'] for r in result['browser_page_log']]==[1,1]
    assert result['collection_stop_reason']=='pagination_unavailable'


def test_unchanged_next_page_preserves_only_observed_rows(monkeypatch):
    driver=rendered_driver(monkeypatch,[[{'id':'1','text':'SYNTHETIC same'}],[{'id':'1','text':'SYNTHETIC same'}]])
    import selenium.webdriver.support.ui as ui
    class Wait:
        def __init__(self,*args,**kwargs):pass
        def until(self,callback):
            if not callback(driver):raise TimeoutException()
    monkeypatch.setattr(ui,'WebDriverWait',Wait)
    result=read_rendered(driver,driver.current_url,1000)
    assert len(result['reviews'])==1 and result['collection_stop_reason']=='page_not_changed'
