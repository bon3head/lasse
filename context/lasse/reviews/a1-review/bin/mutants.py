import shutil,subprocess,os,sys
S='mvp/meta-ai-v0/impl/backend/store/store.py'; F='mvp/meta-ai-v0/impl/backend/store/flags.py'; A='mvp/meta-ai-v0/impl/backend/api_v2.py'
M={
 'M1_canon_no_sort(both sides)':(S,'sort_keys=True, separators','sort_keys=False, separators'),
 'M2_store_doc_not_canonical':(S,'        doc = canonical_json(obj)\n','        doc = json.dumps(obj).encode("utf-8")\n'),
 'M3_validate_noop':(S,'    validator = _validators()[kind]\n','    return\n    validator = _validators()[kind]\n'),
 'M4_TOY_paper_missing_id_accepted':(S,'    validator = _validators()[kind]\n','    if kind == "paper" and "id" not in obj:\n        return\n    validator = _validators()[kind]\n'),
 'M5_no_unknown_paper_check':(S,'        self._check_papers(kind, obj)\n','\n'),
 'M6_dup_outcome_overwrites':(S,'        if existing:\n            raise DuplicateOutcome((package_sha256, user_id))\n','        if existing:\n            self.db.execute("DELETE FROM handoff_outcomes WHERE package_sha256=? AND user_id=?",(package_sha256,user_id))\n'),
 'M7_dup_outcome_raises_but_replaces':(S,'        if existing:\n            raise DuplicateOutcome((package_sha256, user_id))\n','        if existing:\n            with self.db:\n                self.db.execute("UPDATE handoff_outcomes SET doc=? WHERE package_sha256=? AND user_id=?",(doc,package_sha256,user_id))\n            raise DuplicateOutcome((package_sha256, user_id))\n'),
 'M8_flags_unknown_returns_false':(F,'        raise ValueError("unknown flag: {}".format(name))','        return False'),
 'M9_flags_substring_match':(F,'    return name in active','    return any(name in a or a in name for a in active)'),
 'M10_fault_ungated':(A,'fault = query.get("_fault") if qa else None','fault = query.get("_fault")'),
 'M11_health_omits_loaded':(A,'        loaded.append(name)\n','\n'),
 'M12_partial_write_before_validate(feed)':(S,'        _validate(kind, obj)\n','        if kind == "feed":\n            with self.db:\n                self.db.execute("INSERT OR REPLACE INTO feeds (feed_id, doc) VALUES (?, ?)", (obj.get("feed_id","?"), b"{}"))\n        _validate(kind, obj)\n'),
 'M13_pkg_hash_check_removed':(S,'            if declared != expected:\n','            if False:\n'),
}
for name,(f,a,b) in M.items():
    d='/workspace/a1-review/mut'; shutil.rmtree(d,ignore_errors=True); shutil.copytree('/workspace/a1-review/head',d)
    p=os.path.join(d,f); s=open(p).read(); assert a in s,name; open(p,'w').write(s.replace(a,b,1))
    env={k:v for k,v in os.environ.items() if k not in('LASSE_FLAGS','LASSE_QA')}
    r=subprocess.run([sys.executable,'-m','pytest','impl/backend/tests/test_store_v2.py','impl/backend/tests/test_api_v2.py','-q','-p','no:cacheprovider'],cwd=d+'/mvp/meta-ai-v0',capture_output=True,text=True,env=env)
    last=[l for l in r.stdout.splitlines() if 'passed' in l or 'failed' in l or 'error' in l][-1:]
    print(('KILLED ' if r.returncode else 'SURVIVED'),name,'|',last[0] if last else r.stdout[-200:])
