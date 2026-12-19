"""Verify persistence across two independent API subprocesses."""
import os,socket,subprocess,sys,time,secrets
from contextlib import contextmanager
import requests

@contextmanager
def server(root):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    url=f"http://127.0.0.1:{port}"
    # A base interpreter avoids the extra Windows venv launcher process.
    env=dict(os.environ,NEXTGEN_HOME=str(root),PYTHONPATH=os.pathsep.join(sys.path))
    proc=subprocess.Popen([sys._base_executable,"-m","uvicorn","api:app","--host","127.0.0.1","--port",str(port),"--log-level","error"],env=env)
    try:
        for _ in range(200):
            if proc.poll() is not None:raise RuntimeError("Server exited early")
            try:
                if requests.get(url,timeout=1).ok:break
            except requests.RequestException:time.sleep(.5)
        else:raise TimeoutError("Server did not start")
        yield url
    finally:
        proc.terminate()
        proc.wait(20)

def test_real_restart(tmp_path):
    c=requests.Session()
    credentials=dict(name="restarttest",password=secrets.token_urlsafe(24))
    with server(tmp_path) as url:
        for op in ["register","login"]:c.post(url+"/auth/"+op,json=credentials).raise_for_status()
        q=c.post(url+"/import",data=dict(workspace="restart",sample="demo_it_service.csv")).json()
        q.update(workspace="restart")
        q.update(c.post(url+"/run",json=dict(q,op="ask",text="missing fields")).json())
    with server(tmp_path) as url:
        project=c.post(url+"/project",json=q).json()
        assert project["chat"][0]["tool"]=="quality" and project["quality"]["rows"]==300
