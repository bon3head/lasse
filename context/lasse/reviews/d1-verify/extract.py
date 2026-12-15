import sys,hashlib,re,os
src,blob,size,out=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]
b=open(src,'rb').read()
m=re.match(rb'<cursor_untrusted_data_1337 source="[^"]*">',b); assert m
body=b[m.end():]
end=body.rfind(b'</cursor_untrusted_data_1337>'); body=body[:end]
def gh(x): return hashlib.sha1(b'blob %d\0'%len(x)+x).hexdigest()
cands=[]
for a in range(0,4):
  for z in range(0,4):
    if a+z>len(body): continue
    c=body[a:len(body)-z]
    if body[:a].strip(b'\n')==b'' and body[len(body)-z:].strip(b'\n')==b'':
      cands.append((a,z,c))
for suffix in [b'',b'\n']:
  for a,z,c in cands:
    x=c+suffix
    if gh(x)==blob:
      open(out,'wb').write(x); print('OK',a,z,repr(suffix),len(x),hashlib.sha256(x).hexdigest()); sys.exit(0)
print('NOMATCH', [ (a,z,len(c)) for a,z,c in cands ], size); sys.exit(1)
