"""Independent D1 bar 1-4 checker (Verdict). Does not import impl.handoff."""
import hashlib, json, re, sys
from pathlib import Path
import jsonschema, pypdf
R = Path(__file__).resolve().parent
def cj(x): return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
def norm(v):
    s = re.sub(r"[\s%]", "", v)
    if "." in s: s = s.rstrip("0").rstrip(".")
    return s
schema_raw = (R/"head/spec/schemas/handoff_package.schema.json").read_bytes()
assert hashlib.sha256(schema_raw).hexdigest().startswith("751446a4")
assert schema_raw == (R/"head/mvp/meta-ai-v0/impl/handoff/schema.json").read_bytes()
V = jsonschema.Draft202012Validator(json.loads(schema_raw))
NUM = re.compile(r"[-+−]?\d[\d,]*(?:\.\d+)?\s*%?|[-+−]?\.\d+\s*%?")
def corpus(root):
    out = []
    for p in sorted(Path(root).rglob("*")):
        if ".git" in p.parts or not p.is_file(): continue
        try: out.append(p.read_text(encoding="utf-8"))
        except Exception: pass
    return out
def strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)
repo_of = {"2610.06679v1": "tabalign", "2610.13118v1": "easagru", "2610.05879v1": "prior-fitted-language-model"}
for aid, rn in repo_of.items():
    raw = (R/f"head/audit/data/D1/packages/{aid}.json").read_bytes()
    pkg = json.loads(raw)
    pdf = (R/f"pdfs/{aid}.pdf").read_bytes()
    reader = pypdf.PdfReader(R/f"pdfs/{aid}.pdf")
    pages = [pg.extract_text() or "" for pg in reader.pages]
    res = {"file_sha256": hashlib.sha256(raw).hexdigest()[:8], "canonical_file": raw == cj(pkg) + b"\n"}
    res["b1_schema_errors"] = [e.message[:100] for e in V.iter_errors(pkg)]
    body = {k: v for k, v in pkg.items() if k != "package_sha256"}
    res["pkg_sha_ok"] = hashlib.sha256(cj(body)).hexdigest() == pkg["package_sha256"]
    res["pdf_sha_ok"] = pkg["paper"].get("pdf_sha256") == hashlib.sha256(pdf).hexdigest()
    res["pages"] = len(pages)
    tg = []
    for t in pkg["eval_targets"]:
        p = t["locator"]["page"]
        toks = {norm(m.group()) for m in NUM.finditer(pages[p-1])} if 1 <= p <= len(pages) else set()
        tg.append((t["metric"], t["value"], p, t["locator"]["anchor"], t.get("tolerance"), norm(t["value"]) in toks))
    res["b2_targets"] = tg
    res["b2_pass"] = len(tg) >= 1 and all(x[-1] for x in tg)
    cl = pkg["claims"]
    res["b3_claims"] = len(cl)
    res["b3_pass"] = len(cl) >= 1 and all(1 <= c["locator"]["page"] <= len(pages) and c["locator"].get("anchor") for c in cl)
    cr = pkg["provenance"]["code_reuse"]
    res["code_reuse"] = cr
    files = corpus(R/f"checkouts/{rn}")
    blob = "\x00".join(files)
    copies = []
    for s in strings({k: v for k, v in pkg.items() if k != "paper"}):
        if "```" in s: copies.append(("fence", s[:60])); continue
        for i in range(0, max(0, len(s) - 39)):
            if s[i:i+40] in blob: copies.append(("40c", s[i:i+40])); break
    res["copies_40c_or_fence"] = len(copies)
    res["copy_samples"] = copies[:3]
    res["gaps"] = len(pkg["gaps"])
    print(aid, json.dumps(res, ensure_ascii=False, indent=1))
