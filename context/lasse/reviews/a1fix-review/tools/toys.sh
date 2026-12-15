#!/usr/bin/env bash
# toys.sh: RULINGS_6 item 3 toys (P1,P2,F1,F2,F3) against a copy of the verified head checkout.
# Usage: toys.sh <test_file_to_use> <label>
set -u
R=/workspace/a1fix-review; TF=$1; LBL=$2
for toy in P1 P2 F1 F2 F3; do
  W=$R/runs/$LBL/$toy; rm -rf "$W"; mkdir -p "$W"
  cp -a $R/head/. "$W/"
  M=$W/mvp/meta-ai-v0; B=$M/impl/backend
  cp "$TF" $B/tests/test_api_v2.py
  case $toy in
    P2) cp $R/overlay_c4/api_detail.py $B/ ;;
    F1) python3 - "$B/api_v2.py" <<'PY'
import sys;p=sys.argv[1];s=open(p).read();a="    return loaded, routes\n";assert s.count(a)==1;open(p,'w').write(s.replace(a,"    return list(MODULES), routes\n"))
PY
    ;;
    F2) python3 - "$B/api_v2.py" <<'PY'
import sys;p=sys.argv[1];s=open(p).read();a="    return loaded, routes\n";assert s.count(a)==1;open(p,'w').write(s.replace(a,"    return [], routes\n"))
PY
    ;;
    F3) cp $R/overlay_c4/api_detail.py $B/; python3 - "$B/api_v2.py" <<'PY'
import sys;p=sys.argv[1];s=open(p).read();a='"modules": _req["loaded_modules"]';assert s.count(a)==1;open(p,'w').write(s.replace(a,'"modules": []'))
PY
    ;;
  esac
  (cd $M && $R/venv/bin/python -m pytest impl/backend/tests/test_api_v2.py -p no:cacheprovider -q -rfE --junitxml=$W/junit.xml > $W/out.txt 2>&1; echo "exit=$?" >> $W/out.txt)
  echo "== $LBL $toy: $(grep -E '^[0-9]+ (passed|failed)|passed|failed|error' $W/out.txt | tail -1) | $(tail -1 $W/out.txt)"
  grep -E '^(FAILED|ERROR)' $W/out.txt | sed 's/^/   /'
done
