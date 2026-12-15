import sys,hashlib
def gh(b): return hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
src,dst,want=sys.argv[1],sys.argv[2],sys.argv[3]
raw=open(src,'rb').read()
cands=[raw]
o=b'<cursor_untrusted_data_1337 source="CallDynamicTool">'; c=b'</cursor_untrusted_data_1337>'
if raw.startswith(o):
    body=raw[len(o):]
    if body.rstrip().endswith(c): body=body.rstrip()[:-len(c)]
    for i in range(0,4):
        for j in range(0,6):
            b=body[i:len(body)-j if j else None]
            cands.append(b)
for b in cands:
    if gh(b)==want:
        open(dst,'wb').write(b); print('OK',dst); sys.exit(0)
print('NOMATCH',dst); open(dst,'wb').write(raw); sys.exit(1)
