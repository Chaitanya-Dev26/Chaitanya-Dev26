"""Rewrite the merged pull request counts in README.md.

Each count sits between markers, so the text around it stays as written:
  <!-- merged:owner/repo -->8<!-- /merged -->   merged PRs by AUTHOR in that repo
  <!-- merged:total -->8<!-- /merged -->        the sum of every repo marked in the file
If GitHub cannot be asked, nothing is written and the run fails.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

AUTHOR = "Chaitanya-Dev26"
MARK = re.compile(r"(<!-- merged:([\w.-]+(?:/[\w.-]+)?) -->)(\d+)(<!-- /merged -->)")


def merged_in(repo: str) -> int:
    q = f"repo:{repo} is:pr is:merged author:{AUTHOR}"
    req = urllib.request.Request("https://api.github.com/search/issues?per_page=1&q=" + urllib.parse.quote(q))
    req.add_header("Accept", "application/vnd.github+json")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("incomplete_results"):
        raise RuntimeError(f"GitHub gave an incomplete count for {repo}")
    return int(data["total_count"])


def main(path: str) -> None:
    text = open(path, encoding="utf-8").read()
    repos = sorted({m.group(2) for m in MARK.finditer(text) if m.group(2) != "total"})
    if not repos:
        sys.exit("No <!-- merged:owner/repo --> markers found")
    counts = {repo: merged_in(repo) for repo in repos}
    counts["total"] = sum(counts.values())
    for name, n in counts.items():
        print(f"{name}: {n} merged")
    new = MARK.sub(lambda m: f"{m.group(1)}{counts[m.group(2)]}{m.group(4)}", text)
    if new != text:
        open(path, "w", encoding="utf-8").write(new)
        print("README.md updated")
    else:
        print("Counts unchanged")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "README.md")
