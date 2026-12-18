"""Model-free check that exact Hermes source can use existing Windows dependency environment."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import threading
import sys
import time
import sqlite3
from urllib.parse import urlparse

root = Path(__file__).resolve().parent
src = root / "hermes-source-overlay"
base = Path(os.environ.get("CAPABILITY_WINDOWS_BASE", str(Path(os.environ["LOCALAPPDATA"]) / "HermesBench")))
second = Path(os.environ.get("CAPABILITY_WINDOWS_SECONDARY", str(base)))
ptr = base / "cuda-dec14/hermes-python.ready" if sys.argv[1] == "A" else second / "architecture-sweep-b13435/native-runner/hermes-python.ready"
python = ptr.read_text(encoding="ascii").strip()
case = root / "overlay-stub-case"
case.mkdir(exist_ok=True)
home = root / "overlay-stub-home"
home.mkdir(exist_ok=True)
(case / "resume-probe.txt").write_text("CONTINUATION-FILE-READY", encoding="utf-8")
old_cfg=json.loads((home/"config.yaml").read_text())
old_port=urlparse(old_cfg["model"]["base_url"]).port
with sqlite3.connect((home/"state.db").resolve().as_uri()+"?mode=ro",uri=True,timeout=3) as db:
    resume=db.execute("SELECT id FROM sessions WHERE parent_session_id IS NULL ORDER BY started_at LIMIT 1").fetchone()[0]
    with sqlite3.connect(root/"overlay-continuation-v3-before.sqlite") as copy:db.backup(copy)
calls = []
model_id = "overlay-stub"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def payload(self, value):
        data = json.dumps(value).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.payload({"object":"list","data":[{"id":model_id,"object":"model","created":1,"owned_by":"mock","context_length":65536}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        tool = next((t for t in body.get("tools",[]) if t.get("function",{}).get("name")=="read_file"), None)
        tool_turn = tool is not None and not calls
        calls.append({"tool":tool is not None,"tool_turn":tool_turn,"reasoning":body.get("reasoning_effort"),"model":body.get("model")})
        call = {"id":"call_overlay","type":"function","function":{"name":"read_file","arguments":json.dumps({"path":"resume-probe.txt"})}}
        delta = {"role":"assistant","content":None,"tool_calls":[{"index":0,**call}]} if tool_turn else {"role":"assistant","content":"OVERLAY-READY"}
        reason = "tool_calls" if tool_turn else "stop"
        if body.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type","text/event-stream")
            self.end_headers()
            events = [{"id":"mock-1","object":"chat.completion.chunk","created":1,"model":model_id,"choices":[{"index":0,"delta":delta,"finish_reason":None}]},
                      {"id":"mock-1","object":"chat.completion.chunk","created":1,"model":model_id,"choices":[{"index":0,"delta":{},"finish_reason":reason}]},
                      {"id":"mock-1","object":"chat.completion.chunk","created":1,"model":model_id,"choices":[],"usage":{"prompt_tokens":100,"completion_tokens":20,"total_tokens":120}}]
            for event in events:
                self.wfile.write(("data: "+json.dumps(event)+"\n\n").encode())
                self.wfile.flush()
            self.wfile.write(b"data: [DONE]\n\n")
        else:
            self.payload({"id":"mock-1","object":"chat.completion","created":1,"model":model_id,"choices":[{"index":0,"message":{"role":"assistant","content":None if tool_turn else "OVERLAY-READY",**({"tool_calls":[call]} if tool_turn else {})},"finish_reason":reason}],"usage":{"prompt_tokens":100,"completion_tokens":20,"total_tokens":120}})


server = ThreadingHTTPServer(("127.0.0.1",old_port),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
route={"provider":"custom","base_url":f"http://127.0.0.1:{server.server_port}/v1","api_mode":"chat_completions","api_key":"local-bench","fallback_providers":[]}
cfg={"model":{**route,"default":model_id,"context_length":65536},"agent":{"reasoning_effort":"medium","max_turns":4,"run_budget_seconds":30},"terminal":{"backend":"local"},"mcp_servers":{},"fallback_providers":[],"plugins":{"enabled":[]},"gateway":{"unmanaged_idle_exit_seconds":10}}

env={k:os.environ[k] for k in ("PATH","PATHEXT","SYSTEMROOT","SYSTEMDRIVE","COMSPEC","WINDIR","USERPROFILE","TEMP","TMP","APPDATA","LOCALAPPDATA","USERNAME","NUMBER_OF_PROCESSORS") if k in os.environ}
env.update(HERMES_HOME=str(home),HERMES_INSTALL_STATE_DIR=str(home/"install-state"),HERMES_DISABLE_LAZY_INSTALLS="1",PYTHONPATH=str(src),PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1",NO_PROXY="127.0.0.1,localhost")
cmd=[python,"-B","-m","hermes_cli.main","chat","--cli","--oneshot","--format","stream-json","--resume",resume,"-q","Continue the prior stub case. Read resume-probe.txt and say OVERLAY-READY."]
events_path=root/"overlay-continuation-v3-events.private.log"
errors_path=root/"overlay-continuation-v3-errors.private.log"
try:
    with events_path.open("wb") as out, errors_path.open("wb") as err:
        p=subprocess.Popen(cmd,env=env,cwd=case,stdout=out,stderr=err)
        try:
            code=p.wait(timeout=50)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill.exe","/PID",str(p.pid),"/T","/F"],capture_output=True,timeout=15)
            p.wait(timeout=10)
            code=None
finally:
    server.shutdown()
raw=events_path.read_text(encoding="utf-8",errors="replace")
events=[]
for line in raw.splitlines():
    try: events.append(json.loads(line))
    except ValueError: pass
tools=[str(e.get("name")) for e in events if isinstance(e,dict) and e.get("type")=="tool_use"]
result={"exit_code":code,"stub_request_count":len(calls),"tool_calls":tools,"final_marker":"OVERLAY-READY" in raw,"calls":calls}
result["pass"]=code==0 and len(calls)>=2 and "read_file" in tools and result["final_marker"] and "CONTINUATION-FILE-READY" in raw
(root/"overlay-continuation-v3-smoke.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result),flush=True)
if not result["pass"]:
    print(errors_path.read_text(encoding="utf-8",errors="replace")[-4000:],flush=True)
