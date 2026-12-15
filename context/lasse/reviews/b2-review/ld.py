import json,sys
def ld(p):
    t=open(p,encoding='utf-8').read().split('\n')
    t=[l for l in t if not l.startswith('<cursor_untrusted') and not l.startswith('</cursor_untrusted')]
    s='\n'.join(t); i=min(x for x in (s.find('{'),s.find('[')) if x>=0)
    return json.JSONDecoder().raw_decode(s[i:])[0]
