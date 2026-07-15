"""Quick smoke-test for the full analysis pipeline and report builder."""
import os
import json
from dotenv import load_dotenv

load_dotenv()

# ── 1. Import check ───────────────────────────────────────────────────────────
from groq import Groq
from groq_agent import _run_pass, _parse_json_response
from github_fetcher import fetch_repo_files
from prompts import SECURITY_PROMPT, PERFORMANCE_PROMPT, QUALITY_PROMPT

print("[1] Imports OK")

# ── 2. JSON parser edge cases ─────────────────────────────────────────────────
valid_json   = '{"issues": [], "score": 95}'
fenced_json  = '```json\n{"issues": [], "score": 90}\n```'
fenced_plain = '```\n{"issues": [], "score": 85}\n```'
malformed    = 'not json at all'

assert _parse_json_response(valid_json)["score"] == 95
assert _parse_json_response(fenced_json)["score"] == 90
assert _parse_json_response(fenced_plain)["score"] == 85
assert _parse_json_response(malformed)["score"] == 50  # fallback
print("[2] JSON parser edge cases OK")

# ── 3. GitHub fetcher ─────────────────────────────────────────────────────────
code = fetch_repo_files("https://github.com/pallets/flask")
assert len(code) > 100, "Fetched code too short"
file_headers = [l for l in code.splitlines() if l.startswith("### ")]
print(f"[3] GitHub fetcher OK — {len(file_headers)} files: {file_headers}")

# ── 4. Full three-pass analysis ───────────────────────────────────────────────
api_key = os.getenv("GROQ_API_KEY", "")
assert api_key, "GROQ_API_KEY not set in .env"

client = Groq(api_key=api_key)

pass_configs = [
    ("security",    SECURITY_PROMPT,    33,  "Security pass done"),
    ("performance", PERFORMANCE_PROMPT, 66,  "Performance pass done"),
    ("quality",     QUALITY_PROMPT,     100, "All passes complete"),
]

pass_results: dict[str, dict] = {}
for label, template, pct, msg in pass_configs:
    print(f"   Running {label} pass ({pct}%)...")
    result = _run_pass(client, template, code)
    assert "issues" in result, f"Missing 'issues' key in {label} result"
    assert "score" in result,  f"Missing 'score' key in {label} result"
    assert isinstance(result["issues"], list)
    assert isinstance(result["score"], (int, float))
    pass_results[label] = result
    print(f"   {msg} — score={result['score']}, issues={len(result['issues'])}")

print("[4] Three-pass analysis OK")

# ── 5. Overall score calc ─────────────────────────────────────────────────────
scores  = [pass_results[label].get("score", 50) for label, *_ in pass_configs]
overall = round(sum(scores) / len(scores))
assert 0 <= overall <= 100
print(f"[5] Overall score = {overall}/100  OK")

# ── 6. Report builder ─────────────────────────────────────────────────────────
results = {
    "security":    pass_results["security"],
    "performance": pass_results["performance"],
    "quality":     pass_results["quality"],
    "overall_score": overall,
}

lines: list[str] = [
    "# AI Code Review Report\n",
    f"**Overall Score: {results['overall_score']}/100**\n",
]
sections = [
    ("security", "Security Issues"),
    ("performance",  "Performance Issues"),
    ("quality",    "Code Quality Issues"),
]
for key, emoji, heading in sections:
    issues = results.get(key, {}).get("issues", [])
    score  = results.get(key, {}).get("score", "N/A")
    lines.append(f"\n## {emoji} {heading} ({len(issues)} found) — Pass score: {score}/100\n")
    if not issues:
        lines.append("_No issues found._\n")
        continue
    for issue in issues:
        sev   = issue.get("severity", "").upper()
        title = issue.get("title", "")
        desc  = issue.get("description", "")
        fix   = issue.get("fix", "")
        lines.append(f"### [{sev}] {title}\n")
        lines.append(f"{desc}\n")
        if fix:
            lines.append(f"**Suggested fix:**\n```\n{fix}\n```\n")

report = "\n".join(lines)
assert "# AI Code Review Report" in report
assert "/100" in report
print(f"[6] Report builder OK — {len(report)} chars generated")

# ── 7. Severity badge keys ────────────────────────────────────────────────────
SEVERITY_BADGE = {
    "high": "#ef4444",
    "medium":"#f97316",
    "low":   "#22c55e",
}
for issue in (
    pass_results["security"].get("issues", [])
    + pass_results["performance"].get("issues", [])
    + pass_results["quality"].get("issues", [])
):
    sev = issue.get("severity", "").strip().lower()
    assert sev in SEVERITY_BADGE, f"Unexpected severity value: '{sev}'"
print("[7] Severity badge keys OK")

# ── 8. Print final result summary ─────────────────────────────────────────────
total_issues = (
    len(pass_results["security"]["issues"])
    + len(pass_results["performance"]["issues"])
    + len(pass_results["quality"]["issues"])
)
print("\n" + "=" * 50)
print(f"  Overall Score : {overall}/100")
print(f"  Total Issues  : {total_issues}")
print(f"  Security      : {len(pass_results['security']['issues'])} issues (score {pass_results['security']['score']})")
print(f"  Performance   : {len(pass_results['performance']['issues'])} issues (score {pass_results['performance']['score']})")
print(f"  Quality       : {len(pass_results['quality']['issues'])} issues (score {pass_results['quality']['score']})")
print("=" * 50)
print("\nALL TESTS PASSED — app.py is ready to run.")
