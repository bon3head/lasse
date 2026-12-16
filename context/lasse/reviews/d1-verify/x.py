# usage: x.py SRC OUT [BLOB]  -- strip MCP wrapper if present; verify git blob if given
import sys,re,hashlib,json,os
src,out=sys.argv[1],sys.argv[2]; blob=sys.argv[3] if len(sys.argv)>3 else None
b=open(src,'rb').read()
m=re.match(rb'<cursor_untrusted_data_1337 source="[^"]*">\n\n',b)
if m:
  b=b[m.end():]; t=b.rfind(b'\n\n</cursor_untrusted_data_'); assert t>=0; b=b[:t]
gh=lambda x: hashlib.sha1(b'blob %d\0'%len(x)+x).hexdigest()
if blob:
  if gh(b)!=blob:
    # retry without wrapper assumption on trailing newline variants
    for c in (b+b'\n', b.rstrip(b'\n'), b.rstrip(b'\n')+b'\n'):
      if gh(c)==blob: b=c; break
    else: print('BLOB MISMATCH',out,gh(b),blob); sys.exit(1)
else: json.loads(b)
os.makedirs(os.path.dirname(out) or '.',exist_ok=True); open(out,'wb').write(b); print('ok',out,len(b))
