import sys,json
def load(f):
    d=open(f).read()
    lines=[l for l in d.split('\n') if not l.startswith('<cursor_untrusted') and not l.startswith('</cursor_untrusted') and l.strip()]
    s='\n'.join(lines)
    i=min([x for x in (s.find('{'),s.find('[')) if x>=0])
    return json.JSONDecoder().raw_decode(s[i:])[0]
