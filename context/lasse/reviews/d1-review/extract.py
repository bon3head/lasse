#!/usr/bin/env python3
"""extract.py <wrapped_file> <dest> <expected_git_blob_sha>: strip tool wrapper, verify git blob sha."""
import sys,hashlib,os
src,dest,exp=sys.argv[1:4]
b=open(src,'rb').read()
if b.startswith(b'<cursor_untrusted_data_1337'):
    h=b.index(b'>')+1
    body=b[h:]
    assert body.startswith(b'\n\n'),body[:10]
    body=body[2:]
    ft=b'</cursor_untrusted_data_1337>'
    assert body.endswith(ft); body=body[:-len(ft)]
else:
    body=b
def gs(x): return hashlib.sha1(b'blob %d\0'%len(x)+x).hexdigest()
for k in range(0,6):
    cand=body[:len(body)-k] if k else body
    if gs(cand).startswith(exp):
        os.makedirs(os.path.dirname(dest) or '.',exist_ok=True)
        open(dest,'wb').write(cand); print('OK',k,dest); sys.exit(0)
print('MISMATCH',dest); sys.exit(1)
