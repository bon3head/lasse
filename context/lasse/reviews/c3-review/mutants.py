import shutil, subprocess, os, sys
from pathlib import Path
R = Path('/workspace/c3-review')
ENV = dict(os.environ, PATH='/workspace/c1-review/node22/bin:/workspace/c1-review/venv/bin:/usr/bin:/bin')
ENV.pop('LASSE_FLAGS', None); ENV.pop('LASSE_QA', None)
API='mvp/meta-ai-v0/impl/backend/api_library.py'
MOD='mvp/meta-ai-v0/impl/swipe-ui/src/library/model.js'
IDX='mvp/meta-ai-v0/impl/swipe-ui/src/library/index.js'
REN='mvp/meta-ai-v0/impl/swipe-ui/src/library/render.js'
PY=(['python3','-m','pytest','impl/backend/tests/test_api_library.py','-q','-x','-p','no:cacheprovider'],'mvp/meta-ai-v0')
JS=(['node','--test','tests/v2/c3_library.test.mjs','tests/v2/c3_support.test.mjs'],'mvp/meta-ai-v0/impl/swipe-ui')
LIVE=(['node','--test','tests/v2/c3_live.test.mjs'],'mvp/meta-ai-v0/impl/swipe-ui')
M=[
 # (id, bar, file, [(old,new)...], cmds)
 ('K1','toy/unsave: unsave event written as skip (item persists)',API,[('"action": "unsave",','"action": "skip",')],[PY,LIVE]),
 ('K2','default 1: unsaved paper -> 409 not 404',API,[('_error(404, "paper is not saved")','_error(409, "paper is not saved")')],[PY]),
 ('K3','default 1: unknown paper -> 400 not 404',API,[('_error(404, "unknown paper")','_error(400, "unknown paper")')],[PY]),
 ('K4','default 1: unknown-paper guard dropped (falls to not-saved path)',API,[('    if store.get("paper", paper_id) is None:\n        return _error(404, "unknown paper")\n','')],[PY]),
 ('K5','default 2: saved_at = first save ever (not reset by unsave)',API,[('    state: Dict[str, Dict[str, str]] = {}\n','    state: Dict[str, Dict[str, str]] = {}\n    first: Dict[str, Dict[str, str]] = {}\n'),('state.setdefault(event["paper_id"], {"saved_at": event["ts"], "rec_version": event["rec_version"]})','state.setdefault(event["paper_id"], first.setdefault(event["paper_id"], {"saved_at": event["ts"], "rec_version": event["rec_version"]}))')],[PY]),
 ('K6','default 2: rec_version from newest save, not the save that set saved_at',API,[('state.setdefault(event["paper_id"], {"saved_at": event["ts"], "rec_version": event["rec_version"]})','state.setdefault(event["paper_id"], {"saved_at": event["ts"]})["rec_version"] = event["rec_version"]')],[PY]),
 ('K7','unsave shape: rank 2',API,[('UNSAVE_RANK = 1','UNSAVE_RANK = 2')],[PY]),
 ('K8','filter: abstract ignored',API,[('paper.get("abstract", ""), ','')],[PY]),
 ('K9','filter: exact match not substring',API,[('needle in str(text).casefold()','needle == str(text).casefold()')],[PY]),
 ('K10','sort: default sort listed_at',API,[('query.get("sort", "saved_at")','query.get("sort", "listed_at")')],[PY]),
 ('K11','sort: default order asc',API,[('query.get("order", "desc")','query.get("order", "asc")')],[PY]),
 ('K12','sort: listed_at order inverted only',API,[('_when(item["paper"]["listed_at"]), reverse=order == "desc"','_when(item["paper"]["listed_at"]), reverse=order == "asc"')],[PY]),
 ('K13','shape: item lacks saved_at',API,[('items.append({"paper": paper, "saved_at": saved["saved_at"]})','items.append({"paper": paper})')],[PY,JS]),
 ('K14','UI: Generate handoff -> #/detail/',MOD,[('return `#/handoff/${encodeURIComponent(paperId)}`;','return `#/detail/${encodeURIComponent(paperId)}`;')],[JS]),
 ('K15','UI: handoff click does not navigate',IDX,[('      navigate(handoffHash(target.dataset','      void (target.dataset')],[JS]),
 ('K16','UI empty: text changed',REN,[('<p>Nothing saved yet</p>','<p>No saved papers</p>')],[JS]),
 ('K17','UI empty: Go to feed link -> #/',REN,[('<a href="#/feed">Go to feed</a>','<a href="#/">Go to feed</a>')],[JS]),
 ('K18','UI error: Retry does not refetch',IDX,[('      event.preventDefault?.();\n      run();\n','      event.preventDefault?.();\n')],[JS]),
 ('K19','UI unsave: list not reloaded after unsave',IDX,[('      await run({ spinner: false });\n','')],[JS,LIVE]),
 ('K20','UI filter: q not sent',MOD,[("if (q.trim() !== '') params.set('q', q.trim());",'')],[JS,LIVE]),
 ('K21','UI sort: order select ignored',IDX,[("else if (role === 'order') setQuery({ order: event.target.value }, { immediate: true });",'')],[JS]),
 ('K22','flag: ui_v2 false still mounts',IDX,[('if (ctx.flags && ctx.flags.ui_v2 === false) {','if (false) {')],[JS]),
]
def run(d,c):
    r=subprocess.run(c[0],cwd=d/c[1],env=ENV,capture_output=True,text=True,timeout=600)
    return r.returncode==0, (r.stdout+r.stderr).strip().splitlines()[-1:]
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
    print(('KILLED  ' if any(killed) else 'SURVIVED'),mid,name,'|',' ; '.join(('fail' if k else 'pass')+':'+c[0][-1].split('/')[-1] for k,(ok,t),c in zip(killed,res,cmds)),flush=True)
    shutil.rmtree(d)
