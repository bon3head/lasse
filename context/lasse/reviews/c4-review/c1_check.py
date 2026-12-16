# PR head c1e38013: verify commit shape, blob-verify the in-PR .b64 siblings, decode (newlines ignored), compare to tree/manifest/IHDR and to bfc5b3a4 decodes in pngs/.
import base64, binascii, hashlib, json, re, struct, sys
sys.path.insert(0, '/workspace'); sys.path.insert(0, '.')
from getblob import extract, bs
from j import load
AT = '/workspace/agent-tools/'
c = load(AT + sys.argv[1] + '.txt'); outs = sys.argv[2:]
print('commit', c['sha'], 'parents', [p['sha'] for p in c['parents']], 'nfiles', len(c['files']), 'stats', c['stats'])
for f in c['files']: print('  ', f['status'], f['filename'], f['sha'][:8])
b64blob = {f['filename'].split('/')[-1][:-4]: f['sha'] for f in c['files']}
tree = {e['path']: e for e in json.load(open('tree_head.json'))['tree']}
man = json.load(open('head/audit/data/C4/screens/manifest.json'))
allok = True
for m in man:
    name = m['file']; tb = tree['audit/data/C4/screens/' + name]
    txt = next((x for x in (extract(AT + f + '.txt', b64blob[name]) for f in outs) if x is not None), None)
    if txt is None: print('FAIL', name, 'b64 text != blob', b64blob[name][:8]); allok = False; continue
    lines = txt.split(b'\n')
    ascii_ok = all(ch < 128 for ch in txt) and b'\xef\xbf\xbd' not in txt
    core = txt.replace(b'\n', b'')
    alpha_ok = re.fullmatch(rb'[A-Za-z0-9+/]*={0,2}', core) is not None and len(core) % 4 == 0
    w76 = all(len(l) == 76 for l in lines[:-2]) if lines[-1] == b'' else all(len(l) == 76 for l in lines[:-1])
    raw = base64.b64decode(core, validate=True)
    blob_ok = bs(raw) == tb['sha'] and len(raw) == tb['size']
    s_ok = hashlib.sha256(raw).hexdigest() == m['sha256']
    png_ok = raw[:8] == b'\x89PNG\r\n\x1a\n' and raw[12:16] == b'IHDR' and binascii.crc32(raw[12:29]) == struct.unpack('>I', raw[29:33])[0]
    w, h = struct.unpack('>II', raw[16:24]); dim_ok = f'{w}x{h}' == m['viewport']
    same = raw == open('pngs/' + name, 'rb').read()
    ok = ascii_ok and alpha_ok and blob_ok and s_ok and png_ok and dim_ok and same
    allok &= ok
    print('PASS' if ok else 'FAIL', name, f'b64blob={b64blob[name][:8]} ascii={ascii_ok} alphabet={alpha_ok} w76={w76} lines={len(lines)}',
          f'| blob {bs(raw)[:8]}:{blob_ok} size {len(raw)} | sha256:{s_ok} | png:{png_ok} {w}x{h}:{dim_ok} | ==bfc5b3a4 decode:{same}')
print('C1E38013 SIBLINGS', 'PASS' if allok else 'FAIL')
