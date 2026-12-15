import sys, json, copy, runpy, importlib.util
R = sys.argv[1]
events = []
def hook(ev, args):
    if ev == "open": events.append(("open", str(args[0]), args[1]))
    elif ev.startswith(("socket", "subprocess", "os.system", "os.exec", "os.spawn", "urllib", "http")): events.append((ev, str(args)[:80]))
    elif ev == "import": events.append(("import", args[0]))
sys.addaudithook(hook)
sys.argv = [R + "/audit/data/B2r_gen/gen_personas.py"]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit as e:
    print("exit", e.code)
opens = sorted({(e[1], e[2]) for e in events if e[0] == "open" and R in e[1] and not e[1].endswith((".pyc",)) and "__pycache__" not in e[1]})
print("repo-path opens:"); [print("  ", o) for o in opens]
print("other-sensitive events:", [e for e in events if e[0] not in ("open", "import")])
imps = sorted({e[1] for e in events if e[0] == "import"}); print("top imports:", sorted({i.split('.')[0] for i in imps}))
