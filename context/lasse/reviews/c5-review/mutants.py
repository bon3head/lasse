import shutil, subprocess, os, sys, tempfile
from pathlib import Path
R = Path('/workspace/c5-review')
BASE_ENV = {'PATH':'/workspace/c1-review/node22/bin:/workspace/c1-review/venv/bin:/usr/bin:/bin','LANG':'C.UTF-8','TMPDIR':'/tmp/c5home'}
API='mvp/meta-ai-v0/impl/backend/api_settings.py'
FEED='mvp/meta-ai-v0/impl/backend/api_feed.py'
PROF='mvp/meta-ai-v0/impl/backend/api_profile.py'
MOD='mvp/meta-ai-v0/impl/swipe-ui/src/settings/model.js'
IDX='mvp/meta-ai-v0/impl/swipe-ui/src/settings/index.js'
PY=(['python3','-m','pytest','impl/backend/tests/test_api_settings.py','-q','-x','-p','no:cacheprovider'],'mvp/meta-ai-v0')
JS=(['node','--test','tests/v2/c5_settings.test.mjs','tests/v2/c5_support.test.mjs'],'mvp/meta-ai-v0/impl/swipe-ui')
LIVE=(['node','--test','tests/v2/c5_live.test.mjs'],'mvp/meta-ai-v0/impl/swipe-ui')
M=[
 ('V1','PUT invalid -> 400: ValidationError swallowed as 200',API,[('    except ValidationError as exc:\n        return _error(400, str(exc))','    except ValidationError as exc:\n        return 200, settings')],[PY]),
 ('V2','GET no profile -> 404: returns 200 {}',API,[('        return _error(404, "no profile")\n    return 200, profile["settings"]','        return 200, {}\n    return 200, profile["settings"]')],[PY]),
 ('V3','persistence toy (R10 item 3): stored exploration_on forced True, response says False',API,[('{**profile, "settings": settings}','{**profile, "settings": {**settings, "exploration_on": True}}')],[PY,LIVE]),
 ('V4','stale 48h boundary: >= becomes >',API,[('finished >= now - STALE_AFTER','finished > now - STALE_AFTER')],[PY]),
 ('V5','by_source 5 keys: github dropped',API,[('INGEST_SOURCES = ("arxiv", "hf", "openalex", "s2", "github")','INGEST_SOURCES = ("arxiv", "hf", "openalex", "s2")')],[PY]),
 ('V6','export shape: handoff_outcomes key renamed',API,[('"handoff_outcomes": store.list','"outcomes": store.list')],[PY]),
 ('V7','delete user rows only: also deletes other users',API,[('    req["store"].delete_user(USER_ID)\n','    req["store"].delete_user(USER_ID)\n    for p in req["store"].list("user_profile"):\n        req["store"].delete_user(p["user_id"])\n')],[PY]),
 ('V8','delete confirm exact: strip() accepted',API,[('confirm != DELETE_CONFIRM','confirm.strip() != DELETE_CONFIRM')],[PY]),
 ('V9','sources_on ["hf"] next feed: source presence ignored',FEED,[('elif name in PAPER_SOURCES and sources.get(name) is not None:','elif name in PAPER_SOURCES:')],[PY]),
 ('V10','feed_size next feed: setting ignored (8)',PROF,[('        profile["settings"]["feed_size"],\n','        8,\n')],[PY]),
 ('V11','default_agent round-trip UI: draft forced generic',MOD,[('    default_agent: settings.default_agent,\n','    default_agent: \'generic\',\n')],[JS,LIVE]),
 ('V12','UI empty Never run: banner on any never-run source',MOD,[('neverRun: rows.every((r) => r.never)','neverRun: rows.some((r) => r.never)')],[JS,LIVE]),
 ('V13','UI error 500+Retry: status 500 ignored',IDX,[("      if (!statusRes.ok) return show(renderError(`The server answered ${statusRes.status}.`));\n",'')],[JS,LIVE]),
 ('V14','flag default-off: ui_v2 false still mounts',IDX,[('if (ctx.flags && ctx.flags.ui_v2 === false) {','if (false) {')],[JS]),
 ('V15','UI export round-trip: downloaded bytes altered',IDX,[('download(exportFilename(clock()), text);','download(exportFilename(clock()), text.trim() + "\\n");')],[JS,LIVE]),
 ('V16','UI delete confirm: sends lowercase',IDX,[('body: JSON.stringify({ confirm: DELETE_WORD }),','body: JSON.stringify({ confirm: DELETE_WORD.toLowerCase() }),')],[JS,LIVE]),
]
def run(d,c):
    with tempfile.TemporaryDirectory(dir='/tmp/c5home') as h:
        env=dict(BASE_ENV,HOME=h)
        r=subprocess.run(c[0],cwd=d/c[1],env=env,capture_output=True,text=True,timeout=600)
        left=os.listdir(h)
    return r.returncode==0, left
sel=sys.argv[1:]
for mid,name,f,edits,cmds in M:
    if sel and mid not in sel: continue
    d=R/('mut_'+mid); shutil.rmtree(d,ignore_errors=True); shutil.copytree(R/'run1',d)
    p=d/f; s=p.read_text()
    for old,new in edits:
        n=s.count(old); assert n==1,(mid,old,n); s=s.replace(old,new,1)
    p.write_text(s)
    res=[run(d,c) for c in cmds]
    killed=[not ok for ok,_ in res]
    print(('KILLED  ' if any(killed) else 'SURVIVED'),mid,name,'|',' ; '.join(('fail' if k else 'pass')+':'+c[0][-1].split('/')[-1]+('' if not l else ' HOME-WRITTEN:'+repr(l)) for k,(ok,l),c in zip(killed,res,cmds)),flush=True)
    shutil.rmtree(d)
