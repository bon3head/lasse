#!/usr/bin/env python3
"""unwrap.py SRC DEST EXPECTED_BLOB_SHA -> strip connector wrapper, write DEST, verify git blob sha."""
import hashlib, sys
src, dest, want = sys.argv[1], sys.argv[2], sys.argv[3]
b = open(src, 'rb').read()
cands = [b]
i = b.find(b'>\n\n'); j = b.rfind(b'\n</')
if b.startswith(b'<') and i > 0 and j > i:
    inner = b[i+3:j]
    cands = [inner, inner + b'\n', inner.rstrip(b'\n'), inner.rstrip(b'\n') + b'\n'] + cands
for c in cands:
    h = hashlib.sha1(b'blob %d\0' % len(c) + c).hexdigest()
    if h.startswith(want):
        import os; os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
        open(dest, 'wb').write(c); print('OK', h[:8], dest); sys.exit(0)
print('MISMATCH', want, dest); sys.exit(1)
