#!/usr/bin/env python3
"""PR doctor: oas32 PR test の失敗に自動反応する。
- 1回目の失敗: 自動リトライ(フレーク対策)
- 2回目以降: ログから原因を抜き出してPRに診断コメント。dependabotのPRなら @dependabot recreate も投稿
環境変数: GH_TOKEN, RUN_ID, RUN_ATTEMPT, RUN_CONCLUSION, PR_NUMBERS (カンマ区切り), REPO
"""
import json, os, re, subprocess, sys

def gh(*args, capture=True):
    r = subprocess.run(["gh"] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        print(f"gh {' '.join(args[:2])} failed: {r.stderr[:200]}", file=sys.stderr)
    return r.stdout.strip() if capture else ""

repo = os.environ["REPO"]
run_id = os.environ["RUN_ID"]
attempt = int(os.environ.get("RUN_ATTEMPT", "1"))
conclusion = os.environ.get("RUN_CONCLUSION", "")
prs = [x for x in os.environ.get("PR_NUMBERS", "").split(",") if x]

if conclusion != "failure" or not prs:
    print(f"nothing to do (conclusion={conclusion}, prs={len(prs)})")
    sys.exit(0)

print(f"failure on run {run_id} attempt {attempt}, PRs: {prs}")

if attempt == 1:
    gh("run", "rerun", run_id, "-R", repo)
    print("rerun triggered (attempt 1 -> flaky check)")
    sys.exit(0)

if attempt >= 4:
    print("attempt >= 4, giving up on automation")
    sys.exit(0)

# 2-3回目: ログから診断
log = gh("run", "view", run_id, "-R", repo, "--log-failed")
errors = []
for line in log.splitlines():
    if re.search(r"ERROR|FAILURE|Could not resolve|COMPILATION|Tests run:.*Failures: [1-9]", line):
        clean = re.sub(r"^.*Z\s*", "", line).strip()
        if clean and len(clean) > 20 and clean not in errors:
            errors.append(clean)
errors = errors[:5]
if not errors:
    errors = ["(ログから原因行を抽出できませんでした。run を直接確認してください)"]

diag = "🔧 **PR doctor 自動診断** (run %s, %d回目の失敗)\n\n推定原因:\n%s\n\nrun: https://github.com/%s/actions/runs/%s" % (
    run_id, attempt, "\n".join("- `%s`" % e[:220] for e in errors), repo, run_id)

for pr in prs:
    # 同じ run へのコメント済みかチェック
    existing = gh("pr", "view", pr, "-R", repo, "--json", "comments", "--jq", ".comments[].body")
    if f"run {run_id}," in existing:
        print(f"PR #{pr}: already diagnosed")
        continue
    gh("pr", "comment", pr, "-R", repo, "--body", diag)
    print(f"PR #{pr}: diagnosis posted")
    info = gh("pr", "view", pr, "-R", repo, "--json", "author", "--jq", ".author.login")
    if "dependabot" in info and "@dependabot recreate" not in existing:
        gh("pr", "comment", pr, "-R", repo, "--body", "@dependabot recreate")
        print(f"PR #{pr}: recreate requested")
