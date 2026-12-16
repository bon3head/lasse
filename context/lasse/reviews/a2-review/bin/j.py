import sys,json,re
def load(p):
    s=open(p,encoding='utf-8').read()
    i=s.find('{'); j=s.rfind('}')
    return json.loads(s[i:j+1])
