import sys,hashlib,re,os
def blob(b): return hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
src,want,out=sys.argv[1:4]
t=open(src,'rb').read()
cands=[t]
m=re.match(rb'<cursor_untrusted_data_\w+ source="[^"]*">\n',t)
body=t[m.end():] if m else t
ends=[body]
e=body.rfind(b'</cursor_untrusted_data')
if e>=0: ends=[body[:e]]
for b in ends:
  for pre in range(0,3):
    for suf in range(0,4):
      c=b[pre:len(b)-suf] if suf else b[pre:]
      cands.append(c)
for c in cands:
  if blob(c)==want:
    os.makedirs(os.path.dirname(out),exist_ok=True); open(out,'wb').write(c)
    print('OK',out,hashlib.sha256(c).hexdigest()); sys.exit()
print('NOMATCH',src,out)
