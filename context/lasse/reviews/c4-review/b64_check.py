# Screens leg via base64 siblings at bfc5b3a4: blob-verify .b64 text, decode, verify vs 9f6e58e3 tree + manifest + IHDR.
import base64, binascii, hashlib, json, re, struct, sys
sys.path.insert(0, '/workspace'); sys.path.insert(0, '.')
from getblob import extract, bs
from j import load
AT = '/workspace/agent-tools/'
commit = load(AT + sys.argv[1] + '.txt')            # get_commit bfc5b3a4
outs = sys.argv[2:]
b64blob = {f['filename'].split('/')[-1][:-4]: f['sha'] for f in commit['files']}  # name.png -> .b64 blob
tree = {e['path']: e for e in json.load(open('tree_head.json'))['tree']}
man = json.load(open('head/audit/data/C4/screens/manifest.json'))
allok = True
for m in man:
    name = m['file']; tb = tree['audit/data/C4/screens/' + name]
    txt = src = None
    for f in outs:
        x = extract(AT + f + '.txt', b64blob[name])
        if x is not None: txt, src = x, f; break
    if txt is None:
        print('FAIL', name, '.b64 text does not match its bfc5b3a4 blob', b64blob[name][:8]); allok = False; continue
    ascii_ok = all(c < 128 for c in txt) and b'\xef\xbf\xbd' not in txt
    core = txt.rstrip(b'\n')
    alpha_ok = re.fullmatch(rb'[A-Za-z0-9+/]*={0,2}', core) is not None and len(core) % 4 == 0
    try: raw = base64.b64decode(core, validate=True)
    except binascii.Error as e: print('FAIL', name, 'decode', e); allok = False; continue
    blob_ok = bs(raw) == tb['sha'] and len(raw) == tb['size']
    s_ok = hashlib.sha256(raw).hexdigest() == m['sha256']
    png_ok = raw[:8] == b'\x89PNG\r\n\x1a\n' and raw[12:16] == b'IHDR' and struct.unpack('>I', raw[8:12])[0] == 13
    w, h = struct.unpack('>II', raw[16:24])
    ihdr_crc_ok = binascii.crc32(raw[12:29]) == struct.unpack('>I', raw[29:33])[0]
    vw, vh = map(int, m['viewport'].split('x'))
    dim_ok = (w, h) == (vw, vh)
    ok = ascii_ok and alpha_ok and blob_ok and s_ok and png_ok and ihdr_crc_ok and dim_ok
    allok &= ok
    open('pngs/' + name, 'wb').write(raw)
    print('PASS' if ok else 'FAIL', name, f'b64blob={b64blob[name][:8]} ascii={ascii_ok} alphabet={alpha_ok} trailing_nl={txt.endswith(b"\n")}',
          f'| blob={bs(raw)[:8]}=={tb["sha"][:8]}:{blob_ok} size={len(raw)}/{tb["size"]}',
          f'| sha256:{s_ok} | png:{png_ok} ihdr_crc:{ihdr_crc_ok} {w}x{h} vs {m["viewport"]}:{dim_ok}')
print('SCREENS BAR', 'PASS' if allok else 'FAIL')
