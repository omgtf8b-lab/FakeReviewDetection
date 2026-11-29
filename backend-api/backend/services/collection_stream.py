"""Bounded JSON-lines page transport using the existing collection subprocess."""
import json,os,queue,subprocess,sys,threading,time
from pathlib import Path
MAX_LINE=16_000_000


class StreamError(Exception):pass


def consume_events(next_event,on_batch):
    """Consumer stays on caller thread so DB sessions never move to the pipe thread."""
    final=None
    while True:
        event=next_event()
        if event is None:break
        if not isinstance(event,dict) or event.get('event') not in ('page','result'):raise StreamError('collection_invalid_output')
        data=event.get('data')
        if not isinstance(data,dict) or not isinstance(data.get('reviews'),list):raise StreamError('collection_invalid_output')
        if event['event']=='page':
            if final is not None:raise StreamError('collection_invalid_output')
            on_batch(data) # persistence errors deliberately propagate to the job
        else:
            if final is not None:raise StreamError('collection_invalid_output')
            final=data
    if final is None:raise StreamError('collection_exit_failed')
    return final


def collect_streamed(url,limit,mode,on_batch,budget):
    flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    try:
        process=subprocess.Popen([sys.executable,'-m','services.collection_strategy','--stream'],
            cwd=Path(__file__).resolve().parents[1],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,encoding='utf-8',creationflags=flags,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
    except OSError:raise StreamError('collection_spawn_failed') from None
    events=queue.Queue(maxsize=2);done=threading.Event();deadline=time.monotonic()+budget
    def put(value):
        while not done.is_set():
            try:events.put(value,timeout=.2);return
            except queue.Full:pass
    def read_pipe():
        try:
            while not done.is_set():
                line=process.stdout.readline(MAX_LINE+1)
                if not line:break
                if len(line)>MAX_LINE:raise ValueError()
                put(json.loads(line))
        except Exception:put(StreamError('collection_invalid_output'))
        finally:put(None)
    thread=None
    try:
        try:
            process.stdin.write(json.dumps({'url':url,'limit':limit,'mode':mode}));process.stdin.close()
        except (OSError,UnicodeError):raise StreamError('collection_io_failed') from None
        thread=threading.Thread(target=read_pipe,daemon=True);thread.start()
        def next_event():
            remaining=deadline-time.monotonic()
            if remaining<=0:raise StreamError('collection_timeout')
            try:value=events.get(timeout=remaining)
            except queue.Empty:raise StreamError('collection_timeout') from None
            if isinstance(value,StreamError):raise value
            return value
        result=consume_events(next_event,on_batch)
        try:process.wait(timeout=max(.1,deadline-time.monotonic()))
        except subprocess.TimeoutExpired:raise StreamError('collection_timeout') from None
        if process.returncode!=0:raise StreamError('collection_exit_failed')
        return result
    finally:
        done.set()
        if process.poll() is None:
            if os.name=='nt':
                try:subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=flags,timeout=5)
                except (OSError,subprocess.TimeoutExpired):pass
            try:process.kill()
            except OSError:pass
        try:process.wait(timeout=2)
        except (OSError,subprocess.TimeoutExpired):pass
        if thread is not None:thread.join(timeout=1)
        for stream in (process.stdin,process.stdout):
            if stream:
                try:stream.close()
                except OSError:pass
