import re
import requests

ALLOWED_EXTENSIONS = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp", ".go"}

SKIP_PATTERNS = ["node_modules", "dist", ".lock", "__pycache__", ".min.js"]

TIMEOUT = 5

# Keep each request well under the Groq free-tier 12 k TPM limit.
# ~4.5 chars/token → 3 000 chars ≈ 670 tokens per file; 5 files ≈ 3 350 tokens.
# Adding prompt overhead (~500 tok) stays comfortably under 4 000 tokens/pass,
# so three sequential passes total ~12 000 tokens/minute.
_PER_FILE_CHAR_LIMIT = 3_000
_TOTAL_CHAR_LIMIT = 15_000


def _parse_owner_repo(repo_url: str) -> tuple[str, str]:
    match = re.fullmatch(
        r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?", repo_url.strip()
    )
    if not match:
        raise ValueError(
            f"Invalid GitHub URL: '{repo_url}'. "
            "Expected format: https://github.com/owner/repo"
        )
    return match.group(1), match.group(2)


def _is_allowed(path: str) -> bool:
    if any(skip in path for skip in SKIP_PATTERNS):
        return False
    return any(path.endswith(ext) for ext in ALLOWED_EXTENSIONS)


def fetch_repo_files(repo_url: str) -> str:
    owner, repo = _parse_owner_repo(repo_url)

    tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"
    try:
        tree_resp = requests.get(tree_url, timeout=TIMEOUT)
    except requests.exceptions.Timeout:
        raise ValueError(f"Request timed out while fetching the file tree for '{repo_url}'.")

    if tree_resp.status_code == 404:
        raise ValueError(
            f"Repository '{owner}/{repo}' not found. "
            "It may be private, misspelled, or does not exist."
        )
    if tree_resp.status_code != 200:
        raise ValueError(
            f"GitHub API returned status {tree_resp.status_code} for '{owner}/{repo}'."
        )

    tree_data = tree_resp.json()
    all_files = [
        item["path"]
        for item in tree_data.get("tree", [])
        if item.get("type") == "blob" and _is_allowed(item["path"])
    ]

    selected_files = sorted(all_files, key=len)[:5]

    parts: list[str] = []
    for path in selected_files:
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{path}"
        try:
            file_resp = requests.get(raw_url, timeout=TIMEOUT)
        except requests.exceptions.Timeout:
            raise ValueError(f"Request timed out while fetching '{path}'.")

        if file_resp.status_code != 200:
            raise ValueError(
                f"Failed to fetch '{path}' (status {file_resp.status_code})."
            )

        filename = path.split("/")[-1]
        content = file_resp.text[:_PER_FILE_CHAR_LIMIT]
        if len(file_resp.text) > _PER_FILE_CHAR_LIMIT:
            content += "\n# ... (truncated)"
        parts.append(f"### {filename} ###\n{content}")

    combined = "\n\n".join(parts)
    return combined[:_TOTAL_CHAR_LIMIT]
