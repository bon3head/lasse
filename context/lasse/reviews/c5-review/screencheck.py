import json,hashlib,sys,struct
from pathlib import Path
d=Path(sys.argv[1]); m=json.loads((d/'manifest.json').read_text()); bad=[]
need={(s,v) for s in ('normal','empty','error') for v in ('390x844','1280x800')}
have={(e['state'],e['viewport']) for e in m if e['screen']=='settings'}
bad+= [('missing',x) for x in need-have]
for e in m:
    b=(d/e['file']).read_bytes()
    if hashlib.sha256(b).hexdigest()!=e['sha256']: bad.append(('hash',e['file']))
    w,h=struct.unpack('>II',b[16:24]); 
    if b[:8]!=b'\x89PNG\r\n\x1a\n' or f'{w}x{h}'!=e['viewport']: bad.append(('ihdr',e['file'],w,h))
print('FAIL' if bad else 'PASS',bad); sys.exit(1 if bad else 0)
