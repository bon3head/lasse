import json, hashlib, numpy as np, torch
from impl.recommender.embeddings import Specter2Encoder
enc = Specter2Encoder()
pool = json.load(open('../../audit/data/B1/pool.json'))
cards = sorted(pool['cards'], key=lambda c: c['arxiv_id'])
texts = [(c.get('title') or '') + enc.tokenizer.sep_token + (c.get('abstract') or '') for c in cards]
rows = []
for i in range(0, len(texts), 16):
    inp = enc.tokenizer(texts[i:i+16], padding=True, truncation=True, return_token_type_ids=False, max_length=512, return_tensors='pt')
    with torch.inference_mode():
        rows.append(enc.model(**inp).last_hidden_state[:, 0, :].numpy().astype('<f4'))
a = np.concatenate(rows); b = a.tobytes()
ref = np.frombuffer(open('../../audit/data/B1/vectors.f32','rb').read(), '<f4').reshape(356, 768)
h = hashlib.sha256(b).hexdigest()
print('batch16 sha256', h, 'equals 7669804a?', h.startswith('7669804a'), '-> toy bar', 'PASS' if h.startswith('7669804a') else 'FAIL')
print('max abs diff vs batch1', float(np.abs(a - ref).max()), 'rows differing', int((np.abs(a-ref).max(1) > 0).sum()))
