from services.browser_collector import page_signature
from services.marketplaces import parse_page
from services.review_identity import prepare_collection


def test_equal_text_with_distinct_source_ids_is_a_new_page():
    assert page_signature([{'id':'1','text':'same'}])!=page_signature([{'id':'2','text':'same'}])


def test_preparing_evidence_twice_does_not_change_local_keys():
    data={'url':'https://shopee.vn/product/1/2','reviews':[{'source_review_id':None,'text':'Giống nhau'}]*2}
    first=prepare_collection(data)
    assert prepare_collection(first)['reviews']==first['reviews']


def test_jsonld_missing_ids_do_not_hide_duplicate_text():
    html='<script type="application/ld+json">[{"@type":"Review","reviewBody":"Giống nhau"},{"@type":"Review","reviewBody":"Giống nhau"}]</script>'
    assert len(parse_page(html)[1])==2


def rendered_driver(monkeypatch,pages):
    import selenium.webdriver.support.ui as ui
    from services.browser_collector import DOM_SCRIPT
    class Wait:
        def __init__(self,driver,*args,**kwargs):self.driver=driver
        def until(self,callback):
            assert callback(self.driver)
    monkeypatch.setattr(ui,'WebDriverWait',Wait)
    class Button:
        def is_displayed(self):return True
        def is_enabled(self):return True
        def get_attribute(self,name):return 'false'
        def click(self):driver.page+=1
    class Driver:
        page=0
        current_url='https://shopee.vn/product/1/2'
        page_source='<title>Synthetic fixture</title>'
        def set_page_load_timeout(self,value):pass
        def set_script_timeout(self,value):pass
        def get(self,url):pass
        def execute_script(self,script,*args):
            return {'reviews':pages[self.page],'name':'Synthetic fixture'} if script==DOM_SCRIPT else None
        def find_elements(self,by,selector):
            return [Button()] if 'shopee-icon-button--right' in selector and self.page+1<len(pages) else []
    driver=Driver()
    return driver


def test_browser_collects_next_page_with_same_text_and_new_ids(monkeypatch):
    from services.browser_collector import read_rendered
    driver=rendered_driver(monkeypatch,[[{'id':'first','text':'same'}],[{'id':'second','text':'same'}]])
    value=read_rendered(driver,driver.current_url,10)
    assert [r['source_review_id'] for r in value['reviews']]==['first','second']
    assert value['pages_checked']==2


def test_browser_preserves_missing_id_multiplicity_in_one_page(monkeypatch):
    from services.browser_collector import read_rendered
    driver=rendered_driver(monkeypatch,[[{'text':'same'},{'text':'same'}]])
    value=read_rendered(driver,driver.current_url,10)
    assert len(value['reviews'])==2
    assert len({r['id'] for r in value['reviews']})==2
    assert all(r['source_review_id'] is None for r in value['reviews'])


def test_restriction_on_next_page_preserves_first_page_and_warning(monkeypatch):
    from services.browser_collector import read_rendered
    driver=rendered_driver(monkeypatch,[[{'id':'one','text':'first'}],[{'id':'two','text':'second'}]])
    type(driver).page_source=property(lambda self:'<title>Security Check</title>' if self.page else '<title>Product fixture</title>')
    value=read_rendered(driver,driver.current_url,10)
    assert len(value['reviews'])==1
    assert value['collection_status']=='reviews_collected'
    assert value['collection_stop_status']=='access_restricted'
    assert value['collection_warning']
