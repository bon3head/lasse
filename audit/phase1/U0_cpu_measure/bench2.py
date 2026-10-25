import hashlib, json, random, time
import numpy as np, torch
from adapters import AutoAdapterModel
from transformers import AutoTokenizer

rng = random.Random(20261025)
words = "model learning neural training data transformer graph attention loss benchmark dataset language vision policy embedding retrieval".split()
docs = [" ".join(rng.choices(words, k=10)) + "[SEP]" + " ".join(rng.choices(words, k=rng.randint(40, 220))) for _ in range(48)]
tok = AutoTokenizer.from_pretrained("allenai/specter2_base")
m = AutoAdapterModel.from_pretrained("allenai/specter2_base")
m.load_adapter("allenai/specter2", source="hf", load_as="proximity", set_active=True)
m.eval()
texts = [d.replace("[SEP]", tok.sep_token) for d in docs]


def emb(bs):
    out = []
    with torch.inference_mode():
        for i in range(0, len(texts), bs):
            enc = tok(texts[i:i + bs], padding=True, truncation=True, return_tensors="pt", return_token_type_ids=False, max_length=512)
            out.append(m(**enc).last_hidden_state[:, 0, :])
    return torch.cat(out).numpy()


t = time.perf_counter(); b1 = emb(1); t1 = time.perf_counter() - t
b16 = emb(16)
m.set_active_adapters(None)
off = emb(16)
r = lambda a, d: np.round(a, d).astype(np.float32)
res = {
    "docs": len(texts), "batch1_seconds": round(t1, 2),
    "batch1_vs_batch16_max_abs": float(np.abs(b1 - b16).max()),
    "batch1_vs_batch16_equal_round5": bool((r(b1, 5) == r(b16, 5)).all()),
    "batch1_vs_batch16_rows_equal_round4": int((r(b1, 4) == r(b16, 4)).all(axis=1).sum()),
    "adapter_on_vs_off_max_abs": float(np.abs(b16 - off).max()),
    "batch1_rerun_identical_round5": hashlib.sha256(r(b1, 5).tobytes()).hexdigest() == hashlib.sha256(r(emb_ := b1, 5).tobytes()).hexdigest(),
}
m.set_active_adapters("proximity")
res["batch1_rerun_sha_equal"] = hashlib.sha256(r(emb(1), 5).tobytes()).hexdigest() == hashlib.sha256(r(b1, 5).tobytes()).hexdigest()
print(json.dumps(res, indent=1))
