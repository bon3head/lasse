import json,os,sys
pkg=json.load(open(sys.argv[1]))
strs=[]
def walk(x,path=''):
  if isinstance(x,str): strs.append((path,x))
  elif isinstance(x,dict): [walk(v,path+'.'+k) for k,v in x.items()]
  elif isinstance(x,list): [walk(v,path+f'[{i}]') for i,v in enumerate(x)]
walk(pkg)
raw=open(sys.argv[1],encoding='utf-8').read()
print('fenced ``` in raw:', '```' in raw, ' ~~~:', '~~~' in raw)
files={}
for r,_,fs in os.walk(sys.argv[2]):
  for f in fs:
    p=os.path.join(r,f)
    try: files[p]=open(p,encoding='utf-8').read()
    except: pass
N=40; hits=[]
for path,s in strs:
  for p,t in files.items():
    for i in range(0,max(0,len(s)-N+1)):
      if s[i:i+N] in t:
        # extend
        j=i+N
        while j<len(s) and s[i:j+1] in t: j+=1
        hits.append((path,p,s[i:j])); break
print('strings',len(strs),'files',len(files),'hits',len(hits))
for h in hits: print(h)
