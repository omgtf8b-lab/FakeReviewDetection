"""Bounded public-site reader/collector trial with disposable Chrome and no authentication."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import uuid


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--chrome',type=Path,required=True)
    parser.add_argument('--driver',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    root=args.output.resolve()/('native-reader-'+uuid.uuid4().hex[:10]);root.mkdir(parents=True)
    if not args.chrome.is_file() or not args.driver.is_file():parser.error('Explicit Chrome/driver files required')
    os.environ.update(BROWSER_BINARY=str(args.chrome.resolve()),BROWSER_DRIVER_PATH=str(args.driver.resolve()),
        NO_PROXY='localhost,127.0.0.1',no_proxy='localhost,127.0.0.1')
    from scripts.check_public_products import URLS
    from services.browser_collector import _create_driver,read_rendered
    from services.browser_proxy import PublicProxy
    from services.browser_diagnostics import startup_failure
    from services.marketplaces import identify_url,parse_page
    from services.review_identity import prepare_collection
    capture=(Path(__file__).resolve().parents[3]/'browser-reader/capture.js').read_text(encoding='utf-8')
    results=[]
    for url in URLS:
        platform,_=identify_url(url)
        result={'platform':platform,'requested_url':url,'authentication_used':False}
        driver=None
        with tempfile.TemporaryDirectory(prefix='reader-profile-',dir=root,ignore_cleanup_errors=True) as profile:
            try:
                with PublicProxy() as proxy:
                    try:driver=_create_driver(profile,proxy)
                    except Exception as exc:
                        result.update(status='browser_start_failed',diagnostics=startup_failure(exc,Path(profile)/'chromedriver-startup.log'))
                        continue
                    result['browser_version']=driver.capabilities.get('browserVersion')
                    data=prepare_collection(read_rendered(driver,url,10))
                    result.update(status=data['collection_status'],collector_reviews=len(data['reviews']),
                        source_ids=sum(bool(r.get('source_review_id')) for r in data['reviews']),
                        author_ids=sum(bool(r.get('author_id')) for r in data['reviews']),
                        ratings=sum(r.get('rating') is not None for r in data['reviews']),
                        dates=sum(bool(r.get('created_at')) for r in data['reviews']),pages_checked=data.get('pages_checked'))
                    (root/(platform+'-collector.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
                    # Stop on access errors; never click login or CAPTCHA controls.
                    if data['collection_status']=='access_restricted':continue
                    identify_url(driver.current_url)
                    parse_page(driver.page_source,10)
                    driver.set_script_timeout(10)
                    reader=driver.execute_async_script(capture+"\nconst done=arguments[arguments.length-1];captureVisibleReviews().then(done).catch(()=>done({reader_status:'no_accessible_reviews'}));")
                    result['reader_reviews']=len(reader.get('reviews',[]))
                    result['reader_status']='reviews_collected' if reader.get('reviews') else 'no_accessible_reviews'
                    if reader.get('reviews'):(root/(platform+'-reader.json')).write_text(json.dumps(reader,ensure_ascii=False,indent=2),encoding='utf-8')
            except Exception as exc:
                result.update(status=result.get('status','reader_error'),exception_type=type(exc).__name__)
            finally:
                if driver is not None:
                    try:driver.quit()
                    except Exception:result['browser_cleanup']='quit_failed'
                results.append(result)
    report={'production_accessed':False,'database_accessed':False,'public_site_trial':True,'results':results}
    (root/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'result':str(root/'result.json'),**report},indent=2))


if __name__=='__main__':main()
