#!/usr/bin/env python3
"""Maven 依存を OSV querybatch で照合。deps.txt(複数可)を読む。"""
import json, re, sys, urllib.request, glob

def collect(paths):
    deps = set()
    for p in paths:
        try:
            for line in open(p, encoding="utf-8", errors="replace"):
                m = re.match(r"\s*([\w.\-]+):([\w.\-]+):[\w.\-]+:([\w.\-]+)(?::(\w+))?", line)
                if m: deps.add(m.groups())
        except FileNotFoundError: pass
    return sorted(deps)

def query_batch(deps, chunk=100):
    out = []
    for i in range(0, len(deps), chunk):
        qs = [{"package": {"name": f"{g}:{a}", "ecosystem": "Maven"}, "version": v} for g, a, v, _s in deps[i:i+chunk]]
        body = json.dumps({"queries": qs}).encode()
        req = urllib.request.Request("https://api.osv.dev/v1/querybatch", data=body, headers={"Content-Type": "application/json"})
        try:
            res = json.load(urllib.request.urlopen(req, timeout=60))
            out.extend(res.get("results", [{}] * len(qs)))
        except Exception as e:
            print(f"batch {i} error: {e}", file=sys.stderr)
            out.extend([{}] * len(qs))
    return out

def main():
    paths = glob.glob("**/deps.txt", recursive=True) + glob.glob("deps.txt")
    deps = collect(set(paths))
    print(f"deps: {len(deps)}", file=sys.stderr)
    results = query_batch(deps)
    findings = []
    for (g, a, v, scope), res in zip(deps, results):
        for vuln in (res or {}).get("vulns") or []:
            findings.append({"dep": f"{g}:{a}", "version": v, "scope": scope or "compile", "id": vuln.get("id"),
                             "severity": vuln.get("database_specific", {}).get("severity", "?"),
                             "summary": (vuln.get("summary") or "")[:150]})
    json.dump(findings, open("osv-findings.json", "w"), indent=1, ensure_ascii=False)
    print(f"findings: {len(findings)}")
    seen = set()
    for x in findings:
        k = x["dep"] + x["id"]
        if k in seen: continue
        seen.add(k)
        print(f"  [{x['severity']}] ({x['scope']}) {x['dep']} {x['version']} -> {x['id']}")
    return 1 if findings else 0

sys.exit(main())
