import re,sys,glob,os
files=['/workspace/hp-reseal/NOMINATIONS.md','/home/box/agent-data/verdict-u7-hp2-inbox/NOMINATIONS_R2.md']+[p for p in glob.glob('/workspace/hp-reseal/**/*',recursive=True) if os.path.isfile(p)]
blob=''
for f in files:
    try: blob+=open(f,errors='ignore').read().lower()+'\n'
    except Exception: pass
def norm(s): return re.sub(r'\s+',' ',s.lower()).strip()
nb=norm(blob)
def excluded(aid,title):
    bare=aid.split('v')[0]
    return bare in blob or (len(title)>8 and norm(title) in nb)
if __name__=='__main__':
    print('files_read',sum(os.path.exists(f) for f in files))
