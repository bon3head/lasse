#!/bin/bash
# usage: t.sh TREE pytest-args...   (no external network: own net namespace with loopback only)
T=$1; shift
export PYTHONDONTWRITEBYTECODE=1 HOME=$(mktemp -d) LASSE_HOME=$(mktemp -d)
unset LASSE_FLAGS
cd /workspace/a2-review/$T/mvp/meta-ai-v0 && exec unshare -rn sh -c 'ip link set lo up 2>/dev/null || python3 -c 1; exec /workspace/a1-review/venv/bin/python -m pytest -p no:cacheprovider -q "$@"' sh "$@"
