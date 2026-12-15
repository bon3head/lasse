import json,os,sys,copy,hashlib,sqlite3,tempfile,pathlib,importlib
sys.path.insert(0,os.getcwd()); sys.path.insert(0,'/workspace/a1-review/probe/audit/data/A1'); sys.path.insert(0,'/workspace/a1-review/probe')
from impl.backend.store import Store, ValidationError, UnknownPaper, DuplicateOutcome
from jsonschema import Draft202012Validator, FormatChecker
def C(x): return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
import importlib.util
spec=importlib.util.spec_from_file_location('fx','/workspace/a1-review/probe/audit/data/A1/fixtures.py'); fx=importlib.util.module_from_spec(spec); spec.loader.exec_module(fx)
print('fixture fns:',[n for n in dir(fx) if not n.startswith('_')])
S=pathlib.Path('/workspace/a1-review/probe/spec/schemas')
V={k:Draft202012Validator(json.load(open(S/f'{k}.schema.json')),format_checker=FormatChecker()) for k in ['paper','repo','user_profile','swipe_event','feed','handoff_package','handoff_outcome']}
r=fx.all_fixtures() if hasattr(fx,'all_fixtures') else None
print(type(r))
def chk(name,ok,info=''): print(('OK  ' if ok else 'BAD '),name,info)
d=tempfile.mkdtemp(); st=Store(os.path.join(d,'s.db'))
p=fx.paper(); st.put('paper',p)
recs={'paper':(p,p['id']),'repo':(fx.repo(),None),'user_profile':(fx.user_profile(),'u1'),'feed':(fx.feed(),None),'handoff_package':(fx.handoff_package(),None)}
recs['repo']=(recs['repo'][0],recs['repo'][0]['id']); recs['feed']=(recs['feed'][0],recs['feed'][0]['feed_id']); hp=recs['handoff_package'][0]; recs['handoff_package']=(hp,hp['package_sha256'])
ho=fx.handoff_outcome(hp['package_sha256']); 
for k,(o,key) in recs.items():
    if k!='paper': st.put(k,o)
st.put('handoff_outcome',ho); recs['handoff_outcome']=(ho,Store.outcome_key(hp['package_sha256'],'u1'))
se=fx.swipe_event(); st.put('swipe_event',se)
for k,(o,key) in recs.items():
    raw=st.raw(k,key); g=st.get(k,key); errs=list(V[k].iter_errors(json.loads(raw)))
    chk(f'{k} raw==indep canonical, get==input, schema-valid(+format)', raw==C(o) and g==o and not errs, [e.message for e in errs][:2])
sl=st.list('swipe_event'); chk('swipe list round-trip + schema', sl==[se] and not list(V['swipe_event'].iter_errors(sl[0])))
# unicode/float/escaping paper
q=copy.deepcopy(p); q['id']='2401.99999'; q['title']='Ünïcödé — "quotes" \\ back\nslash 日本語 😀'; q['abstract']='x</script> \u2028 e=1e-07 0.1'
# float field?
fl=[k for k,v in p.items() if isinstance(v,float)]; print('float fields in paper fixture:',fl)
if 'embedding_ref' in q and isinstance(q['embedding_ref'],dict): pass
hp2=hashlib.sha256(C({k:v for k,v in q.items() if k!='ingest_sha256'})).hexdigest()
try:
    st.put('paper',q); chk('unicode/escape paper byte-identical', st.raw('paper',q['id'])==C(q) and st.get('paper',q['id'])==q)
except Exception as e: chk('unicode paper put',False,repr(e))
# Paper missing id
bad=copy.deepcopy(p); bad.pop('id'); n0=st.db.execute('select count(*) from papers').fetchone()[0]
try: st.put('paper',bad); chk('missing id raises',False)
except ValidationError: chk('missing id raises ValidationError', st.db.execute('select count(*) from papers').fetchone()[0]==n0)
# writes nothing for every kind, all tables
def snap(): return {t:st.db.execute(f'select count(*) from {t}').fetchone()[0] for t in ['papers','repos','user_profiles','swipe_events','feeds','handoff_packages','handoff_outcomes','meta']}
s0=snap()
for k,(o,key) in list(recs.items())+[('swipe_event',(se,None))]:
    for f in V[k].schema['required']:
        b=copy.deepcopy(o); b.pop(f)
        try: st.put(k,b); chk(f'{k} missing {f}',False,'accepted')
        except ValidationError: pass
        except Exception as e: chk(f'{k} missing {f}',False,repr(e))
chk('every kind x every required field -> ValidationError, all table counts unchanged', snap()==s0)
# unknown paper variants
for k,o in [('swipe_event',fx.swipe_event('9999.0000')),('feed',fx.feed('9999.0000')),('handoff_package',fx.handoff_package('9999.0000'))]:
    s0=snap()
    try: st.put(k,o); chk(f'{k} unknown paper',False,'accepted')
    except UnknownPaper: chk(f'{k} unknown paper -> UnknownPaper, nothing written',snap()==s0)
    except Exception as e: chk(f'{k} unknown paper',False,repr(e))
# tampered package sha
t=copy.deepcopy(hp); t['package_sha256']='0'*64
try: st.put('handoff_package',t); chk('bad package_sha',False)
except ValidationError: chk('bad package_sha256 -> ValidationError',True)
except Exception as e: chk('bad package_sha256',False,repr(e))
# duplicate outcome
ho2=copy.deepcopy(ho); ho2['status']=[s for s in V['handoff_outcome'].schema['properties']['status'].get('enum',[ho['status']]) if s!=ho['status']][0] if V['handoff_outcome'].schema['properties']['status'].get('enum') else ho['status']
try: st.put('handoff_outcome',ho2); chk('dup outcome',False)
except DuplicateOutcome: chk('dup outcome raises, first kept', st.get('handoff_outcome',recs['handoff_outcome'][1])==ho)
# list filter + insertion order
r2=fx.repo(); r2['id']='zzz-first'; 
st2=Store(':memory:'); a=fx.repo(); a['id']='o/b-repo'; b2=fx.repo(); b2['id']='o/a-repo'; st2.put('repo',a); st2.put('repo',b2); st2.put('repo',a)
chk('list insertion order (upsert keeps position)', [x['id'] for x in st2.list('repo')]==['o/b-repo','o/a-repo'])
chk('list filter', [x['id'] for x in st2.list('repo',id='o/a-repo')]==['o/a-repo'])
# meta per ruling 2
try:
    st.set_meta(p['id'],'event_id:abc',{'feed_id':'f1','rank':1}); g=st.get_meta(p['id'],'event_id:abc'); chk('set_meta(pid,key,dict) per ruling 2',True,repr(g))
except Exception as e: chk('set_meta(pid,key,dict) per ruling 2',False,repr(e))
try:
    st.set_meta(p['id'],'k2','{"rank":1}'); chk('set_meta with JSON string works; get_meta returns',True,repr(st.get_meta(p['id'],'k2')))
except Exception as e: chk('set_meta str',False,repr(e))
# delete_user
st.delete_user('u1'); chk('delete_user clears u1', st.get('user_profile','u1') is None and st.list('swipe_event',user_id='u1')==[] and st.list('feed',user_id='u1')==[] and st.list('handoff_outcome',user_id='u1')==[])
# flags
from impl.backend.store import flags
os.environ['LASSE_FLAGS']='rec_v3'; chk('rec_v3 only', flags.all_flags()=={n:(n=='rec_v3') for n in flags.FLAG_NAMES}, flags.all_flags())
os.environ['LASSE_FLAGS']=' rec_v3 , handoff '; chk('whitespace tolerant', flags.enabled('handoff'))
del os.environ['LASSE_FLAGS']
