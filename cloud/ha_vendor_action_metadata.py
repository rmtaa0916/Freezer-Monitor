"""Optional privacy-preserving observation of an existing Xiaomi action in its subprocess."""
import asyncio
import importlib.util
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

FLAG = "FREEZER_VENDOR_ACTION_DIAGNOSTICS"
SIDECAR = "CW_VENDOR_ACTION_METADATA_PATH"
MAX_METADATA = 4096
KEYS = {"action","started_mono_ns","completed_mono_ns","raised","vendor_code","out_count",
        "out_shape","first_item_https","out_item_2_present","out_item_3_present","out_item_4_present"}

def summarize(action,result,started_ns,completed_ns,raised=False):
    d=result if isinstance(result,dict) else {}
    out=d.get("out")
    items=out if isinstance(out,list) else []
    def present(i):
        return len(items)>i and items[i] is not None and items[i]!=""
    first=items[0] if items else None
    try:
        https=type(first) is str and urlsplit(first).scheme=="https" and bool(urlsplit(first).hostname)
    except (ValueError,TypeError):
        https=False
    code=d.get("code")
    return {"action":action,"started_mono_ns":started_ns,"completed_mono_ns":completed_ns,
            "raised":bool(raised),"vendor_code":code if type(code) is int and abs(code)<=1000000 else None,
            "out_count":min(len(items),64),"out_shape":"list" if isinstance(out,list) else "absent" if out is None else "other",
            "first_item_https":bool(https),"out_item_2_present":bool(present(1)),
            "out_item_3_present":bool(present(2)),"out_item_4_present":bool(present(3))}

def write_metadata(path,value):
    if not path:return
    try:
        data=json.dumps(value,separators=(",",":")).encode()
        if len(data)>MAX_METADATA:return
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"wb") as out:out.write(data)
    except OSError:pass

def read_metadata(path,started_ns,ended_ns,expected):
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,"rb") as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or stat.S_IMODE(st.st_mode)!=0o600:return None
            data=f.read(MAX_METADATA+1)
        if len(data)>MAX_METADATA:return None
        d=json.loads(data)
        if not isinstance(d,dict) or set(d)!=KEYS or d["action"]!=expected:return None
        a,b=d["started_mono_ns"],d["completed_mono_ns"]
        if not (type(a) is type(b) is int and started_ns<=a<=b<=ended_ns):return None
        if d["vendor_code"] is not None and (type(d["vendor_code"]) is not int or abs(d["vendor_code"])>1000000):return None
        if type(d["out_count"]) is not int or not 0<=d["out_count"]<=64:return None
        if d["out_shape"] not in ("list","absent","other"):return None
        if any(type(d[k]) is not bool for k in ("raised","first_item_https","out_item_2_present","out_item_3_present","out_item_4_present")):return None
        return {"vendor_action":d["action"],"vendor_code":d["vendor_code"],"vendor_action_ms":round((b-a)/1e6),
                "vendor_helper_tail_ms":round((ended_ns-b)/1e6),"vendor_out_count":d["out_count"],
                "vendor_out_shape":d["out_shape"],"vendor_action_raised":d["raised"],
                "vendor_first_https":d["first_item_https"],"vendor_out2_present":d["out_item_2_present"],
                "vendor_out3_present":d["out_item_3_present"],"vendor_out4_present":d["out_item_4_present"]}
    except (OSError,ValueError,TypeError,KeyError):return None

def run_helper(python,helper,*,project,env,timeout,stop=False,trace=None,runner=subprocess.run):
    original=[str(python),str(helper)]+(["--stop"] if stop else [])
    standard=dict(cwd=str(project),env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                  stderr=subprocess.DEVNULL,timeout=timeout,check=False)
    if env.get(FLAG)!="1":return runner(original,**standard)
    # Private temporary sidecar; no original stdout/stderr or signed URL is retained.
    try:
        td=tempfile.TemporaryDirectory(prefix="cw-vendor-action-")
    except OSError:
        return runner(original,**standard)
    with td as tmp:
        sidecar=pathlib.Path(tmp)/"action.json"
        child_env=dict(env);child_env[SIDECAR]=str(sidecar)
        cmd=[str(python),str(pathlib.Path(__file__).resolve()),str(helper)]+(["--stop"] if stop else [])
        began=time.monotonic_ns()
        try:
            return runner(cmd,**dict(standard,env=child_env))
        finally:
            ended=time.monotonic_ns()
            metadata=read_metadata(sidecar,began,ended,"stop" if stop else "start")
            if metadata is not None and trace is not None:
                try:trace.note("vendor_action",**metadata)
                except Exception:pass

def observe_helper(original_path,stop=False):
    spec=importlib.util.spec_from_file_location("cw_observed_xiaomi_helper",original_path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    client=module.MIoTHttpClient
    original=client.action_async
    async def observed(self,*args,**kwargs):
        action="stop" if kwargs.get("siid")==7 and kwargs.get("aiid")==2 else "start" if kwargs.get("siid")==7 and kwargs.get("aiid")==1 else None
        if action is None:return await original(self,*args,**kwargs)
        began=time.monotonic_ns();result=None;raised=False
        try:
            result=await original(self,*args,**kwargs);return result
        except BaseException:
            raised=True;raise
        finally:
            try:write_metadata(os.environ.get(SIDECAR),summarize(action,result,began,time.monotonic_ns(),raised))
            except Exception:pass
    client.action_async=observed
    try:asyncio.run(module.main(stop_only=stop))
    finally:client.action_async=original

if __name__=="__main__":
    observe_helper(sys.argv[1],"--stop" in sys.argv[2:])
