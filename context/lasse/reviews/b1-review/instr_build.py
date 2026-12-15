import sys, time, json, os
sys.argv = sys.argv  # passthrough
import torch
calls = []
orig = torch.nn.Module.__call__
import impl.recommender.embeddings as E
enc_cls = E.Specter2Encoder
_init = enc_cls.__init__
def init(self, *a, **k):
    _init(self, *a, **k)
    m = self.model if hasattr(self, 'model') else None
    def hook(mod, args, kwargs):
        ids = kwargs.get('input_ids', args[0] if args else None)
        calls.append(tuple(ids.shape))
    m.register_forward_pre_hook(hook, with_kwargs=True)
    print('threads', torch.get_num_threads(), 'det', torch.are_deterministic_algorithms_enabled(), file=sys.stderr)
enc_cls.__init__ = init
t = time.time()
try:
    E.main()
finally:
    print('ELAPSED_S', round(time.time() - t, 1), file=sys.stderr)
    print('FORWARD_CALLS', len(calls), 'BATCH_SIZES', sorted(set(c[0] for c in calls)), 'MAXLEN', max(c[1] for c in calls) if calls else None, file=sys.stderr)
