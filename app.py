import streamlit as st
from groq import Groq, APIStatusError, AuthenticationError, RateLimitError

from groq_agent import _run_pass
from github_fetcher import fetch_repo_files
from prompts import SECURITY_PROMPT, PERFORMANCE_PROMPT, QUALITY_PROMPT

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="AI Code Reviewer", layout="wide", page_icon="🔍")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title(" Settings")
    st.divider()

    api_key_input = st.text_input(
        "Groq API Key",
        type="password",
        placeholder="gsk_...",
        value=st.session_state.get("groq_api_key", ""),
    )
    if api_key_input:
        st.session_state["groq_api_key"] = api_key_input

    st.markdown(" [Get a free key at console.groq.com](https://console.groq.com)")

    st.divider()
    st.markdown("### About")
    st.markdown(
        "**AI Code Reviewer** performs a three-pass analysis of your code:\n\n"
        "-  **Security** — vulnerabilities & hardcoded secrets\n"
        "-  **Performance** — bottlenecks & inefficiencies\n"
        "-  **Code Quality** — anti-patterns & bad practices\n\n"
        "Paste any code snippet or point to a public GitHub repo. "
        "The review is powered by **Groq** inference running "
        "**LLaMA 3.3 70B**."
    )

    if "last_results" in st.session_state:
        _r = st.session_state["last_results"]
        _total = (
            len(_r["security"].get("issues", []))
            + len(_r["performance"].get("issues", []))
            + len(_r["quality"].get("issues", []))
        )
        st.divider()
        st.markdown(f"** Last scan:** Found **{_total}** total issue{'s' if _total != 1 else ''} across 3 passes")

# ── Main page ─────────────────────────────────────────────────────────────────
st.title(" AI Code Reviewer")
st.caption("Powered by Groq + LLaMA 3.3")

tab_github, tab_paste = st.tabs([" GitHub URL", " Paste Code"])

with tab_github:
    repo_url = st.text_input(
        "GitHub Repository URL",
        placeholder="https://github.com/owner/repo",
        key="repo_url_input",
    )
    if st.button("Analyze", key="btn_github", type="primary", use_container_width=True):
        if not repo_url.strip():
            st.warning("Please enter a GitHub repository URL.")
        else:
            st.session_state["pending_source"] = ("github", repo_url.strip())
            st.session_state.pop("last_results", None)
            st.rerun()

with tab_paste:
    pasted_code = st.text_area(
        "Paste your code here",
        height=300,
        placeholder="# Paste your Python, JS, Go, Java, etc. code here…",
        key="paste_code_input",
    )
    if st.button("Analyze", key="btn_paste", type="primary", use_container_width=True):
        if not pasted_code.strip():
            st.warning("Please paste some code before analyzing.")
        else:
            st.session_state["pending_source"] = ("paste", pasted_code)
            st.session_state.pop("last_results", None)
            st.rerun()

# ── Helpers ───────────────────────────────────────────────────────────────────

_SEVERITY_BADGE: dict[str, str] = {
    "high": (
        '<span style="background:#ef4444;color:#fff;padding:2px 10px;'
        'border-radius:4px;font-size:0.75rem;font-weight:700;'
        'letter-spacing:0.05em">HIGH</span>'
    ),
    "medium": (
        '<span style="background:#f97316;color:#fff;padding:2px 10px;'
        'border-radius:4px;font-size:0.75rem;font-weight:700;'
        'letter-spacing:0.05em">MEDIUM</span>'
    ),
    "low": (
        '<span style="background:#22c55e;color:#fff;padding:2px 10px;'
        'border-radius:4px;font-size:0.75rem;font-weight:700;'
        'letter-spacing:0.05em">LOW</span>'
    ),
}


def _render_issues(issues: list[dict]) -> None:
    if not issues:
        st.success("No issues found!")
        return
    for idx, issue in enumerate(issues):
        severity = issue.get("severity", "low").strip().lower()
        badge = _SEVERITY_BADGE.get(severity, _SEVERITY_BADGE["low"])
        st.markdown(badge, unsafe_allow_html=True)
        st.markdown(f"**{issue.get('title', 'Untitled issue')}**")
        st.markdown(issue.get("description", ""))
        fix = issue.get("fix", "").strip()
        if fix:
            st.code(fix)
        if idx < len(issues) - 1:
            st.divider()


def _build_report(results: dict) -> str:
    lines: list[str] = [
        "# AI Code Review Report\n",
        f"**Overall Score: {results['overall_score']}/100**\n",
    ]
    sections = [
        ("security",     "Security Issues"),
        ("performance",  "Performance Issues"),
        ("quality",     "Code Quality Issues"),
    ]
    for key, heading in sections:
        issues = results.get(key, {}).get("issues", [])
        score  = results.get(key, {}).get("score", "N/A")
        lines.append(f"\n## {heading} ({len(issues)} found) — Pass score: {score}/100\n")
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
    return "\n".join(lines)


# ── Analysis execution ────────────────────────────────────────────────────────

if "pending_source" in st.session_state:
    api_key = st.session_state.get("groq_api_key", "")
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar before analyzing.")
        del st.session_state["pending_source"]
        st.stop()

    source_type, source_value = st.session_state["pending_source"]

    progress_bar = st.progress(0, text="Starting analysis…")

    with st.status("Fetching code…", expanded=True) as status:
        try:
            if source_type == "github":
                code = fetch_repo_files(source_value)
            else:
                code = source_value
            status.update(label="Code ready — running analysis passes…", state="running")
        except ValueError as exc:
            status.update(label="Failed to fetch code.", state="error")
            st.error(str(exc))
            del st.session_state["pending_source"]
            st.stop()

    try:
        client = Groq(api_key=api_key)
    except Exception as exc:
        st.error(f"Failed to initialize Groq client: {exc}")
        del st.session_state["pending_source"]
        st.stop()

    pass_configs = [
        ("security",    SECURITY_PROMPT,    33,  " Security pass done…"),
        ("performance", PERFORMANCE_PROMPT, 66,  "Performance pass done…"),
        ("quality",     QUALITY_PROMPT,     100, " All passes complete!"),
    ]

    pass_results: dict[str, dict] = {}
    try:
        for label, template, pct, msg in pass_configs:
            pass_results[label] = _run_pass(client, template, code)
            progress_bar.progress(pct, text=msg)
            st.toast(msg)
    except AuthenticationError:
        st.error(
            "Invalid Groq API key. "
            "Please check the key in the sidebar and try again."
        )
        del st.session_state["pending_source"]
        st.stop()
    except RateLimitError:
        st.error("Groq rate limit exceeded. Please wait a moment and try again.")
        del st.session_state["pending_source"]
        st.stop()
    except APIStatusError as exc:
        if exc.status_code == 413:
            st.error(
                "The code is too large for the Groq free tier (token limit exceeded). "
                "Try a smaller repo or paste a shorter snippet."
            )
        else:
            st.error(f"Groq API error ({exc.status_code}): {exc.message}")
        del st.session_state["pending_source"]
        st.stop()
    except Exception as exc:
        st.error(f"Unexpected error during analysis: {exc}")
        del st.session_state["pending_source"]
        st.stop()

    scores  = [pass_results[label].get("score", 50) for label, *_ in pass_configs]
    overall = round(sum(scores) / len(scores))

    st.session_state["last_results"] = {
        "security":    pass_results["security"],
        "performance": pass_results["performance"],
        "quality":     pass_results["quality"],
        "overall_score": overall,
    }
    st.session_state["show_balloons"] = overall >= 80
    del st.session_state["pending_source"]
    st.rerun()

# ── Results display ───────────────────────────────────────────────────────────

if "last_results" in st.session_state:
    results     = st.session_state["last_results"]
    sec_issues  = results["security"].get("issues", [])
    perf_issues = results["performance"].get("issues", [])
    qual_issues = results["quality"].get("issues", [])
    overall_score = results["overall_score"]

    if st.session_state.pop("show_balloons", False):
        st.balloons()

    st.divider()
    st.metric(label="Overall Score", value=f"{overall_score} / 100")

    if overall_score >= 80:
        st.success(
            f" Great job! Your code scored **{overall_score}/100** — "
            "looking clean and solid.",
            
        )
    elif overall_score < 50:
        st.warning(
            f" This code needs attention — scored **{overall_score}/100**. "
            "Review the issues below carefully.",
        )

    with st.expander(
        f" Security Issues ({len(sec_issues)} found)",
        expanded=bool(sec_issues),
    ):
        _render_issues(sec_issues)

    with st.expander(
        f" Performance Issues ({len(perf_issues)} found)",
        expanded=bool(perf_issues),
    ):
        _render_issues(perf_issues)

    with st.expander(
        f" Code Quality Issues ({len(qual_issues)} found)",
        expanded=bool(qual_issues),
    ):
        _render_issues(qual_issues)

    st.divider()
    col_dl, col_reset = st.columns(2)

    with col_dl:
        st.download_button(
            label=" Download Full Report (.md)",
            data=_build_report(results),
            file_name="code_review_report.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with col_reset:
        if st.button(" Analyze Another", use_container_width=True):
            st.session_state.pop("last_results", None)
            st.session_state.pop("show_balloons", None)
            st.rerun()
