import shutil, subprocess, sys, os
from pathlib import Path
R = Path('/workspace/c2-review')
ENV = dict(os.environ, PATH='/workspace/c1-review/node22/bin:/workspace/c1-review/venv/bin:/usr/bin:/bin')
ENV.pop('LASSE_FLAGS', None); ENV.pop('LASSE_QA', None)
API='mvp/meta-ai-v0/impl/backend/api_feed.py'; FEED='mvp/meta-ai-v0/impl/swipe-ui/src/feed.js'
DECK='mvp/meta-ai-v0/impl/swipe-ui/src/SwipeDeck.js'; GEST='mvp/meta-ai-v0/impl/swipe-ui/src/gestures.js'
PY=(['python3','-m','pytest','impl/backend/tests/test_api_feed.py','-q','-p','no:cacheprovider'],'mvp/meta-ai-v0')
JS=(['node','--test','tests/v2/c2_feed.test.mjs','tests/v2/c2_gestures.test.mjs'],'mvp/meta-ai-v0/impl/swipe-ui')
LIVE=(['node','--test','tests/v2/c2_live.test.mjs'],'mvp/meta-ai-v0/impl/swipe-ui')
M=[
 ('M1 L207/L208 backend: one POST writes swipe_event twice',API,'    store.put("swipe_event", event)\n    return event','    store.put("swipe_event", event)\n    store.put("swipe_event", event)\n    return event',[PY,LIVE]),
 ('M2 L208 client double-fire: deck calls onSwipe twice',DECK,'    this.onSwipe(direction, card, action);\n','    this.onSwipe(direction, card, action);\n    this.onSwipe(direction, card, action);\n',[JS]),
 ('M3 L207 one input -> one POST: requestsForAction returns 2 event POSTs',FEED,"  return [{\n    method: 'POST',\n    path: EVENTS_PATH,","  return [{ method: 'POST', path: EVENTS_PATH, body: {} }, {\n    method: 'POST',\n    path: EVENTS_PATH,",[JS]),
 ('M4 Undo bar: undo of save writes no reversal',API,'{"save": "unsave", "like"','{"save": None, "like"',[PY,LIVE]),
 ('M5 idempotency: get_meta check skipped',API,'    seen = store.get_meta(clean["paper_id"], meta_key)\n','    seen = None\n',[PY,LIVE]),
 ('M6 explore label: never shown',FEED,'card.is_explore ?',"card.is_explore === 'never' ?",[JS]),
 ('M7 sources_on: filter is a no-op',API,'def _filter_by_sources(store: Store, feed: Dict[str, Any], sources_on: List[str]) -> Dict[str, Any]:\n','def _filter_by_sources(store: Store, feed: Dict[str, Any], sources_on: List[str]) -> Dict[str, Any]:\n    return feed\n',[PY]),
 ('M8 empty state text changed',FEED,"export const EMPTY_TITLE = 'No more papers right now';","export const EMPTY_TITLE = 'Nothing here';",[JS]),
 ('M9 error state: Retry button dropped',FEED,'<button type="button" data-action="retry">Retry</button>','',[JS]),
 ('M10 gesture: left swipe posts v1 dismiss',GEST,'return action === null ? null : (V2_ACTION_ALIASES[action] ?? action);','return action;',[JS]),
]
def run(d,c):
    r=subprocess.run(c[0],cwd=d/c[1],env=ENV,capture_output=True,text=True)
    return r.returncode==0, (r.stdout+r.stderr).strip().splitlines()[-1:] 
for name,f,old,new,cmds in M:
    d=R/('mut_'+name.split()[0]); shutil.rmtree(d,ignore_errors=True); shutil.copytree(R/'head',d)
    p=d/f; s=p.read_text(); n=s.count(old); assert n==1,(name,n)
    p.write_text(s.replace(old,new,1))
    res=[run(d,c) for c in cmds]
    killed=[not ok for ok,_ in res]
    print(('KILLED  ' if any(killed) else 'SURVIVED'),name,'|',' ; '.join(('fail' if k else 'pass')+':'+' '.join(c[0][-1:])+' '+str(t) for k,(ok,t),c in zip(killed,res,cmds)),flush=True)
    shutil.rmtree(d)
