"""Print only yes/no: does any sealed bar-3 URL, repo slug, or commit sha (full or 7+ char prefix) appear in the given files?"""
import json, sys, re
S = json.load(open('/workspace/d2-bar3-sealed/set.json'))
items = S['items'] if isinstance(S, dict) else S
needles = set()
for it in items:
    u = it['url'].rstrip('/'); slug = re.sub(r'^https?://(www\.)?github\.com/', '', u).removesuffix('.git')
    needles |= {u.lower(), slug.lower()}
    sha = it['commit_sha'].lower(); needles |= {sha, sha[:7]}
hit = any(n in open(f, 'rb').read().decode('utf-8', 'replace').lower() for f in sys.argv[1:] for n in needles)
print('sealed identifier present:', 'yes' if hit else 'no')
