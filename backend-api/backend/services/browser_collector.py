"""Read rendered public product pages with ordinary Selenium, in an isolated worker."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit
from services.marketplaces import identify_url, parse_page, CollectionError
from services.browser_diagnostics import startup_failure, collector_configuration, public_collection
from services.browser_worker import run_worker, BrowserWorkerError

DOM_SCRIPT = r"""
const platform=arguments[0], limit=arguments[1];
const selectors={
  shopee:['.shopee-product-rating','[data-testid="review-item"]'],
  lazada:['.mod-reviews .item','[data-testid="review-item"]'],
  tiktok_shop:['[data-e2e="review-item"]','[data-testid="review-item"]','[data-testid="product-review-item"]']
};
const contentSelectors={
 shopee:['.shopee-product-rating__content','[data-testid="review-content"]'],
 lazada:['.item-content-main-content-reviews-item > span','.content','[data-testid="review-content"]'],
 tiktok_shop:['[data-e2e="review-content"]','[data-testid="review-content"]']
};
const output=[];let contentNodes=0,emptyNodes=0;
const nodes=[...new Set(selectors[platform].flatMap(selector=>[...document.querySelectorAll(selector)]))]
 .filter(node=>node.getClientRects().length);
for(const node of nodes.slice(0,limit)){
 if(!node.getClientRects().length)continue;
 let content=null,groupText=null;
 if(platform==='lazada'){
  const groups=[...node.querySelectorAll('.item-content-main-content-reviews-item')]
   .filter(x=>x.getClientRects().length);
  const roots=groups.filter(x=>!groups.some(parent=>parent!==x&&parent.contains(x)));
  if(roots.length)groupText=roots.map(x=>(x.innerText||'').trim()).filter(Boolean).join('\n');
 }
 if(groupText===null){for(const selector of contentSelectors[platform]){content=node.querySelector(selector);if(content)break;}}
 if(!content&&groupText===null)continue;
 contentNodes++;
 const rawText=(groupText===null?content.innerText:groupText)||'';
 const labelOnly=/^[\p{L}\p{N}_\s/–-]{1,40}:$/u.test(rawText.trim());
 const text=labelOnly?'':rawText.trim().slice(0,5000);
 const author=node.querySelector('[data-user-id]');
 const date=node.querySelector('time,.shopee-product-rating__time,.top .date');
 const label=node.getAttribute('data-rating')||node.querySelector('[aria-label*="out of 5"],[aria-label*="/5"]')?.getAttribute('aria-label')||'';
 const match=String(label).trim().match(/^(?:rated\s+)?(\d+(?:\.\d+)?)(?:\s*(?:out of|\/)\s*5)?(?:\s*(?:stars?|sao))?$/i);
 const images=[...node.querySelectorAll('img')].filter(x=>{
  if(/avatar/i.test((x.className||'')+' '+(x.alt||'')))return false;
  const source=x.getAttribute('data-src')||x.currentSrc||x.src||'';
  const size=source.split(/[?#]/)[0].match(/[-_](\d{1,3})[-_](\d{1,3})\.(?:png|gif|webp)$/i);
  const intrinsic=x.naturalWidth>0&&x.naturalHeight>0&&x.naturalWidth<=32&&x.naturalHeight<=32;
  return !(intrinsic||(size&&Number(size[1])>0&&Number(size[1])<=32&&Number(size[2])>0&&Number(size[2])<=32));
 }).map(x=>x.getAttribute('data-src')||x.currentSrc||x.src).filter(x=>x?.startsWith('https://')).slice(0,10);
 const videos=[...node.querySelectorAll('video,video source')].map(x=>x.src).filter(x=>x?.startsWith('https://')).slice(0,3);
 if(!text&&!images.length&&!videos.length){emptyNodes++;continue;}
 output.push({id:node.getAttribute('data-review-id')||node.getAttribute('data-review-rate-id')||null,text,author_id:node.getAttribute('data-user-id')||author?.getAttribute('data-user-id')||null,
  created_at:(date?.getAttribute('datetime')||date?.innerText||'').trim().slice(0,100)||null,
  rating:match&&Number(match[1])>=1&&Number(match[1])<=5?Number(match[1]):null,images,videos,language:'unknown'});
}
return {counts:{visible_candidates:nodes.length,content_nodes:contentNodes,empty_nodes:emptyNodes},reviews:output,truncated:nodes.length>limit,name:(document.querySelector('h1')?.innerText||'').trim().slice(0,300)};
"""

_slots = threading.BoundedSemaphore(1)
ROOT = Path(__file__).resolve().parents[1]


def unavailable(url, code, message):
    platform,url=identify_url(url)
    return {'platform':platform,'url':url,'product':{},'reviews':[],'reported_total':None,
        'source':'selenium_rendered_page','collection_status':code,'collection_message':message}


def collect_browser(url, limit=1000):
    _,url=identify_url(url)
    if os.getenv('BROWSER_SCRAPING_ENABLED','true').lower() != 'true':
        return unavailable(url,'browser_disabled','Thu thập bằng trình duyệt đang tắt trong cấu hình server.')
    if not _slots.acquire(timeout=2):
        return unavailable(url,'browser_busy','Bộ thu thập đang xử lý một yêu cầu khác; có thể thử lại sau.')
    try:
        try:
            return run_worker({'url':url,'limit':limit})
        except BrowserWorkerError as exc:
            status='browser_timeout' if exc.diagnostics['code']=='worker_timeout' else 'browser_unavailable'
            data=unavailable(url,status,'Bộ đọc trình duyệt chưa hoàn tất. Xem mã chẩn đoán an toàn; chưa có kết luận về sản phẩm.')
            data['diagnostics']=exc.diagnostics
            return data
    finally:
        _slots.release()


def read_rendered(driver, url, limit):
    from selenium.common.exceptions import TimeoutException
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    platform,url=identify_url(url)
    driver.set_page_load_timeout(18);driver.set_script_timeout(5)
    try:driver.get(url)
    except TimeoutException:pass
    data=unavailable(url,'no_accessible_reviews','Không đọc được review công khai sau khi tải trang bằng trình duyệt.')
    records={};deadline=time.monotonic()+25;page_log=[];stop_reason='no_accessible_reviews';read_method=None
    for page in range(min(limit,2000)):
        final_platform,final=identify_url(driver.current_url)
        if final_platform!=platform:raise CollectionError('unexpected_redirect','Link chuyển sang sàn khác, dừng thu thập.')
        data['url']=final
        try:product,structured,total=parse_page(driver.page_source,limit)
        except CollectionError as exc:
            data['collection_status']=exc.code;data['collection_message']=exc.message;stop_reason=exc.code;break
        data['product']=product;data['reported_total']=total
        # Scroll only the reviews section, never click login, CAPTCHA or purchase controls.
        sections=driver.find_elements(By.CSS_SELECTOR,'.product-ratings,#module_product_review,[data-testid="reviews-section"],[data-e2e="product-review"]')
        if sections:driver.execute_script('arguments[0].scrollIntoView({block:"center"});',sections[0])
        else:driver.execute_script('window.scrollTo(0,Math.min(document.body.scrollHeight,2400));')
        rendered={}
        def has_reviews(d):
            nonlocal rendered
            rendered=d.execute_script(DOM_SCRIPT,platform,limit)
            return bool(rendered.get('reviews'))
        try:WebDriverWait(driver,4,poll_frequency=.5).until(has_reviews)
        except TimeoutException:pass
        if not product.get('name') and rendered.get('name') and rendered.get('reviews'):product['name']=rendered['name']
        dom_rows=rendered.get('reviews') or []
        rows=dom_rows or (structured if page==0 else [])
        read_method='visible_dom' if dom_rows else 'embedded_jsonld' if rows else None
        before_records=len(records);duplicates=0
        occurrences={}
        for review in rows:
            from services.review_identity import identify_review
            review=identify_review(review)
            if review['source_review_id'] is None:
                base=review['id'];occurrences[base]=occurrences.get(base,0)+1
                review['id']=f'{base}-p{page+1}-{occurrences[base]}'
            key=str(review['id'])
            if key in records:duplicates+=1
            else:records[key]=review
            if len(records)>=limit:break
        page_log.append({'view_checked':page+1,'read_method':read_method,'visible_reviews':len(rows),
                         'new_reviews':len(records)-before_records,'duplicate_source_ids':duplicates,
                         'cumulative_reviews':len(records),'missing_source_ids':sum(r.get('source_review_id',r.get('id')) is None for r in rows)})
        if len(records)>=limit:stop_reason='target_reached';break
        if time.monotonic()>deadline:stop_reason='time_budget';break
        # Static embedded reviews cannot establish a new review page; never inflate them per click.
        if read_method=='embedded_jsonld':stop_reason='embedded_sample_only';break
        if not rows:stop_reason='no_accessible_reviews';break
        if page and len(records)==before_records:stop_reason='repeated_source_ids';break
        next_selectors={
            'shopee':'.product-ratings .shopee-page-controller .shopee-icon-button--right',
            'lazada':'#module_product_review button.next-next,.mod-reviews button.next-next',
            'tiktok_shop':'[data-testid="reviews-next"]',
        }
        buttons=driver.find_elements(By.CSS_SELECTOR,next_selectors[platform])
        available=next((b for b in buttons if b.is_displayed() and b.is_enabled() and b.get_attribute('aria-disabled')!='true'),None)
        if available is None:stop_reason='pagination_unavailable';break
        # Explicitly wait for the first review to change after pagination.
        before=page_signature(rendered.get('reviews',[]))
        available.click()
        def changed_reviews(d):
            next_rows=d.execute_script(DOM_SCRIPT,platform,limit).get('reviews') or []
            # Empty loading placeholders are NOT a successful page advance.
            return bool(next_rows) and page_signature(next_rows)!=before
        try:WebDriverWait(driver,4,poll_frequency=.5).until(changed_reviews)
        except TimeoutException:stop_reason='page_not_changed';break
    data['reviews']=list(records.values())[:limit]
    if records:
        if data['collection_status'] not in ('no_accessible_reviews','reviews_collected'):
            data['collection_warning']=data['collection_message']
            data['collection_stop_status']=data['collection_status']
        data['collection_status']='reviews_collected'
        data['collection_message']='Đã đọc mẫu review từ trang trình duyệt. Theo thứ tự trang, có giới hạn thời gian; không đảm bảo toàn bộ review của sản phẩm.'
        if data.get('collection_warning'):data['collection_message']+=' Đã dừng trang tiếp theo: '+data['collection_warning']
    data['pages_checked']=page+1
    data['browser_page_log']=page_log
    data['collection_stop_reason']=stop_reason
    data['read_method']=read_method
    data['sampling_method']='visible_review_pages_in_source_order' if read_method=='visible_dom' else 'embedded_structured_sample'
    data['missing_id_policy']='page_occurrences_preserved_identity_unverified'
    return data


def page_signature(rows):
    """New source IDs must count as a new page even when every text is equal."""
    return [(r.get('source_review_id',r.get('id')),r.get('author_id'),r.get('created_at'),r.get('text')) for r in rows]


def _create_driver(profile, proxy):
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    options=webdriver.ChromeOptions();options.page_load_strategy='eager'
    for arg in ['--headless=new','--disable-gpu','--disable-background-networking','--disable-sync','--disable-default-apps',
                    '--no-first-run','--disable-quic','--autoplay-policy=user-gesture-required',f'--user-data-dir={profile}',
                    f'--proxy-server={proxy}','--proxy-bypass-list=<-loopback>']:
        options.add_argument(arg)
    options.add_experimental_option('prefs',{'profile.managed_default_content_settings.images':2,'credentials_enable_service':False})
    if os.getenv('BROWSER_BINARY'):options.binary_location=os.environ['BROWSER_BINARY']
    # Browser errors only; no verbose WebDriver requests. The log lives in the
    # disposable profile and only allowlisted evidence can reach the API.
    service=Service(executable_path=os.getenv('BROWSER_DRIVER_PATH') or None,
                    log_output=str(Path(profile)/'chromedriver-startup.log'),
                    service_args=['--log-level=WARNING','--enable-chrome-logs'])
    if os.name=='nt':service.creation_flags=subprocess.CREATE_NO_WINDOW
    return webdriver.Chrome(service=service,options=options)


def worker(payload):
    from services.browser_proxy import PublicProxy
    url=payload['url'];identify_url(url)
    base=Path(os.getenv('BROWSER_TEMP_DIR',str(ROOT/'data/browser-temp')));base.mkdir(parents=True,exist_ok=True)
    with PublicProxy() as proxy,tempfile.TemporaryDirectory(prefix='collector-',dir=base,ignore_cleanup_errors=True) as profile:
        startup_log=Path(profile)/'chromedriver-startup.log'
        driver=None
        try:
            try:
                driver=_create_driver(profile,proxy)
            except Exception as exc:
                data=unavailable(url,'browser_start_failed','Chrome trên server chưa khởi động được; đây chưa phải lỗi quyền truy cập của sàn. Có thể dùng mục Thu thập từ Chrome để nhập review đang hiển thị trên trình duyệt của bạn.')
                data['diagnostics']=startup_failure(exc,startup_log)
                data['diagnostics']['configuration']=collector_configuration()
                return data
            return read_rendered(driver,url,min(int(payload.get('limit',1000)),20000))
        finally:
            if driver is not None:driver.quit()


def execute_payload(payload):
    try:return public_collection(worker(payload))
    except CollectionError as exc:return unavailable(payload['url'],exc.code,exc.message)
    except Exception as exc:
        result=unavailable(payload['url'],'browser_unavailable','Bộ đọc trình duyệt chưa hoàn tất; chưa có kết luận về sản phẩm.')
        result['diagnostics']={'stage':'worker','code':'worker_execution_failed','exception_type':type(exc).__name__}
        return public_collection(result)


if __name__=='__main__':
    payload=json.load(sys.stdin)
    print(json.dumps(execute_payload(payload),ensure_ascii=False))
