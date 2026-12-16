import json,hashlib,base64,struct,os,re
H='inp/C1/head/audit/data/C1/screens/'
t={e['path']:e['sha'] for e in json.load(open('inp/C1/headtree.json'))['tree'] if e['type']=='blob'}
man=json.load(open(H+'manifest.json'))
sums={l.split()[1].lstrip('*'):l.split()[0] for l in open(H+'SHA256SUMS') if l.strip()}
ents=man if isinstance(man,list) else man.get('entries',man.get('screens'))
print('manifest type',type(man).__name__, 'n',len(ents))
ok=0
for f in sorted(x for x in os.listdir(H) if x.endswith('.b64')):
    raw=open(H+f,'rb').read(); png=base64.b64decode(raw.strip(),validate=True)
    name=f[:-4]; p='audit/data/C1/screens/'+name
    blob=hashlib.sha1(b'blob %d\0'%len(png)+png).hexdigest(); s=hashlib.sha256(png).hexdigest()
    me=[e for e in ents if os.path.basename(e['file'])==name]
    sig=png[:8]==b'\x89PNG\r\n\x1a\n'; ihdr=png[12:16]==b'IHDR'; w,h=struct.unpack('>II',png[16:24])
    vp=re.search(r'__(\d+)x(\d+)\.png',name).groups()
    one_line=raw.count(b'\n')<=1
    good = blob==t[p] and len(me)==1 and me[0]['sha256']==s and sums.get(name)==s and sig and ihdr and (str(w),str(h))==vp
    ok+=good
    print(name, 'blob',blob==t[p], 'man',len(me)==1 and me[0]['sha256']==s, 'sums',sums.get(name)==s, 'IHDR %dx%d'%(w,h), 'vp',vp, 'oneline',one_line, s[:8])
    open('blobs/'+blob,'wb').write(png)
print('OK %d/7'%ok)
print(json.dumps(ents[0])[:600]); print(sorted(sums))
