import json
def load(p):
    s=open(p).read()
    i=s.find('{'); j=s.find('[')
    st=min(x for x in (i,j) if x>=0)
    return json.loads(s[st:s.rfind(']' if s[st]=='[' else '}')+1])
