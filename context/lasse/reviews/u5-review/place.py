# usage: place.py <toolfile> <repo_path> <expected_blob_sha> [root]
import sys,hashlib,os
tf,path,exp=sys.argv[1:4]; root=sys.argv[4] if len(sys.argv)>4 else '/workspace/u5-review/head'
b=open(tf,'rb').read()
pre=b'<cursor_untrusted_data_redacted source="CallDynamicTool">\n\n'; suf=b'\n\n</cursor_untrusted_data_redacted>'
cands=[]
import re
m=re.match(rb'<[a-z_0-9]+ source="[^"]*">\n\n',b)
if m:
    body=b[m.end():]
    body=re.sub(rb'\n\n</[a-z_0-9]+>\n?$',b'',body)
if m:
    cands=[body, body+b'\n', body.rstrip(b'\n'), body.rstrip(b'\n')+b'\n']
else: cands=[b]
for c in cands:
    if hashlib.sha1(b'blob %d\0'%len(c)+c).hexdigest().startswith(exp):
        p=os.path.join(root,path); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(c); print('OK',path,len(c)); sys.exit(0)
print('MISMATCH',path,[len(c) for c in cands]); sys.exit(1)
