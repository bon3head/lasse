import json,sys
def load(f):
    s=open(f).read()
    lines=[l for l in s.split('\n') if not (l.startswith('<cursor_untrusted') or l.startswith('</cursor_untrusted'))]
    s='\n'.join(lines).strip()
    return json.loads(s)
