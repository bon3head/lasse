"""U0 CPU re-measure: SPECTER2 base + proximity adapter (active) vs SciNCL, 400 docs, batch 16, max_length 512."""
import hashlib, json, os, platform, random, sys, time

import torch
from adapters import AutoAdapterModel
from transformers import AutoModel, AutoTokenizer

torch.manual_seed(0)
rng = random.Random(20261025)
words = "model learning neural training data transformer graph attention loss benchmark dataset language vision reinforcement policy gradient embedding retrieval inference optimization".split()
docs = [{"title": " ".join(rng.choices(words, k=10)), "abstract": " ".join(rng.choices(words, k=180))} for _ in range(400)]


def run(tok, model, name):
    texts = [d["title"] + tok.sep_token + d["abstract"] for d in docs]
    model.eval()
    t0 = time.perf_counter()
    outs = []
    with torch.inference_mode():
        for i in range(0, len(texts), 16):
            enc = tok(texts[i:i + 16], padding=True, truncation=True, return_tensors="pt",
                      return_token_type_ids=False, max_length=512)
            outs.append(model(**enc).last_hidden_state[:, 0, :])
    dt = time.perf_counter() - t0
    vec = torch.cat(outs).numpy().round(6)
    ntok = len(tok(texts[0], truncation=True, max_length=512)["input_ids"])
    return {"model": name, "docs": len(texts), "seconds": round(dt, 2), "tokens_doc0": ntok,
            "vec_sha256": hashlib.sha256(vec.tobytes()).hexdigest(), "dim": int(vec.shape[1])}


res = {"host": {"cpu": platform.processor() or platform.machine(), "nproc": os.cpu_count(),
                "torch": torch.__version__, "threads": torch.get_num_threads(), "python": sys.version.split()[0]}}
tok = AutoTokenizer.from_pretrained("allenai/specter2_base")
m = AutoAdapterModel.from_pretrained("allenai/specter2_base")
m.load_adapter("allenai/specter2", source="hf", load_as="proximity", set_active=True)
res["active_adapters"] = str(m.active_adapters)
res["specter2_proximity"] = run(tok, m, "allenai/specter2_base+allenai/specter2(proximity, active)")
res["specter2_proximity_rerun"] = run(tok, m, "rerun")
tok2 = AutoTokenizer.from_pretrained("malteos/scincl")
res["scincl"] = run(tok2, AutoModel.from_pretrained("malteos/scincl"), "malteos/scincl")
print(json.dumps(res, indent=1))
