#!/usr/bin/env python3
"""
Audit genuine GitHub commit activity for DRSTRANGE-cloud.

Read-only:
- Fetches public, non-fork repositories owned by the account.
- Audits commits on each repository's default branch and (if present) gh-pages.
- Uses GitHub's commit author attribution and author dates.
- Produces a CSV, a monthly Markdown report, and a separate forward-looking roadmap.
- Does not create, edit, backdate, or push Git commits.

Run:
    py github_activity_tracker.py
Optional date overrides:
    $env:START_DATE = "2026-05-01"
    $env:END_DATE = "2026-12-15"
"""

from __future__ import annotations

import csv
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

USERNAME = "DRSTRANGE-cloud"
START_DATE = date.fromisoformat(os.getenv("START_DATE", "2026-05-01"))
END_DATE = date.fromisoformat(os.getenv("END_DATE", "2026-12-15"))

OUTPUT_DIR = Path(".")
CSV_FILE = OUTPUT_DIR / "github-activity-log.csv"
REPORT_FILE = OUTPUT_DIR / "monthly-development-report.md"
ROADMAP_FILE = OUTPUT_DIR / "weekend-development-roadmap.md"

API_BASE = "https://api.github.com"
PER_PAGE = 100
REQUEST_DELAY_SECONDS = 0.15

# These are classification hints only. They do not claim a technology was used
# unless it appears in the commit message.
TECH_KEYWORDS = {
    "Python": ("python", "fastapi", "flask", "pytest", "pandas", "numpy"),
    "JavaScript/TypeScript": ("javascript", "typescript", "react", "next.js", "node", "express"),
    "Database": ("mongodb", "mongoose", "mysql", "postgres", "postgresql", "neon", "sql"),
    "Redis": ("redis", "cache", "caching", "queue"),
    "AI/LLM": ("gemini", "groq", "llm", "embedding", "rag", "prompt", "ai"),
    "Cloud/DevOps": ("docker", "compose", "aws", "vercel", "render", "ci", "workflow", "deploy"),
    "Testing/Quality": ("test", "pytest", "jest", "vitest", "lint", "typecheck", "coverage"),
    "Security/Auth": ("auth", "jwt", "oauth", "security", "cors", "permission"),
    "Frontend/UI": ("ui", "ux", "responsive", "css", "component", "layout", "accessibility"),
    "Documentation": ("readme", "docs", "documentation", "guide"),
}

WORK_KEYWORDS = {
    "Feature development": ("feat", "feature", "add", "implement", "create"),
    "Bug fixing": ("fix", "bug", "patch", "resolve", "correct"),
    "Refactoring": ("refactor", "cleanup", "clean up", "simplify", "restructure"),
    "Testing": ("test", "spec", "coverage"),
    "Documentation": ("docs", "readme", "document", "guide"),
    "Performance": ("performance", "optimize", "optimise", "cache", "speed"),
    "Infrastructure": ("ci", "cd", "deploy", "docker", "workflow", "config"),
}

# Suggestions only: these are deliberately kept separate from audited activity.
PROJECT_IDEAS = {
    "Redis-Learning": [
        "Build a small cache-aside service with TTL and explicit cache invalidation.",
        "Compare cache hit/miss latency using a repeatable benchmark script.",
        "Implement a Redis-backed rate limiter and test fixed-window versus sliding-window behavior.",
        "Document persistence, eviction policies, and failure behavior with reproducible examples.",
    ],
    "OrderSphere": [
        "Add integration tests for the order lifecycle and invalid state transitions.",
        "Add idempotency handling for repeated order-submission requests.",
        "Measure database query performance and document indexes that improve the slowest paths.",
        "Add structured logs and tests for SLA-breach detection.",
    ],
    "Handmade-Haven": [
        "Add tests for checkout, payment status transitions, and order ownership authorization.",
        "Review API validation and error handling for product, cart, and order routes.",
        "Test image upload limits, MIME validation, and failure cleanup.",
        "Document the end-to-end order lifecycle and payment edge cases.",
    ],
    "Criticizer": [
        "Add tests for OAuth callback failures, session expiry, and protected routes.",
        "Add resilient handling for external movie API timeouts and rate limits.",
        "Test chat-history persistence and ownership boundaries.",
        "Document provider fallback behavior and configuration.",
    ],
    "Cerevix-AI": [
        "Add tests for resume parsing edge cases and malformed uploads.",
        "Evaluate ATS scoring against a small, manually reviewed test set.",
        "Add timeout, retry, and provider-error handling for LLM requests.",
        "Document PDF generation limits and authentication boundaries.",
    ],
    "Sentinel-Axon": [
        "Add integration tests for event ingestion, incident creation, and outcome updates.",
        "Test API-key validation, workspace isolation, and malformed telemetry payloads.",
        "Add a reproducible local development setup with Docker Compose.",
        "Document event schema versioning and ingestion failure behavior.",
    ],
    "Portfolio": [
        "Add automated smoke tests for core routes and the contact flow.",
        "Audit accessibility, metadata, and image loading on mobile and desktop viewports.",
        "Document the architecture, deployment topology, and operational trade-offs.",
        "Add regression tests for the Q&A retrieval and citation-validation path.",
    ],
}

def api_get(path: str, params: dict[str, str] | None = None) -> Any:
    url = f"{API_BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "github-activity-audit/1.0",
    }

    # Public-repository audit: deliberately make unauthenticated requests.
    # No GitHub token is needed or read by this script.

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        if exc.code == 403 and "rate limit" in body.lower():
            raise RuntimeError(
                "GitHub API rate limit reached. Wait before running the audit again."
            ) from exc
        raise RuntimeError(f"GitHub API error {exc.code} for {url}: {body[:500]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error while requesting {url}: {exc}") from exc


def fetch_repositories() -> list[dict[str, Any]]:
    repositories: list[dict[str, Any]] = []
    page = 1

    while True:
        batch = api_get(
            f"/users/{USERNAME}/repos",
            {
                "type": "owner",
                "sort": "updated",
                "per_page": str(PER_PAGE),
                "page": str(page),
            },
        )
        if not batch:
            break

        for repo in batch:
            # Fork commits do not normally count toward the fork owner's graph
            # unless contributed back to the parent through an accepted PR.
            if repo.get("fork"):
                continue
            if repo.get("private"):
                continue
            repositories.append(repo)

        if len(batch) < PER_PAGE:
            break
        page += 1
        time.sleep(REQUEST_DELAY_SECONDS)

    return repositories


def fetch_repo_commits(repo: dict[str, Any]) -> list[dict[str, Any]]:
    owner = repo["owner"]["login"]
    name = repo["name"]
    default_branch = repo.get("default_branch")
    branches = [default_branch] if default_branch else []

    # GitHub also recognizes commits on gh-pages for contribution purposes.
    if "gh-pages" not in branches:
        branches.append("gh-pages")

    found: dict[str, dict[str, Any]] = {}

    for branch in branches:
        page = 1
        while True:
            params = {
                "author": USERNAME,
                "sha": branch,
                "since": f"{START_DATE.isoformat()}T00:00:00Z",
                "until": f"{END_DATE.isoformat()}T23:59:59Z",
                "per_page": str(PER_PAGE),
                "page": str(page),
            }

            try:
                batch = api_get(
                    f"/repos/{owner}/{name}/commits",
                    params,
                )
            except RuntimeError as exc:
                # gh-pages may not exist; don't fail the entire audit for it.
                if branch == "gh-pages" and "404" in str(exc):
                    break
                raise

            if not batch:
                break

            for item in batch:
                sha = item.get("sha")
                commit = item.get("commit", {})
                author_data = commit.get("author") or {}
                author_date_raw = author_data.get("date")
                if not sha or not author_date_raw:
                    continue

                try:
                    author_dt = datetime.fromisoformat(
                        author_date_raw.replace("Z", "+00:00")
                    )
                except ValueError:
                    continue

                author_day = author_dt.date()
                if not (START_DATE <= author_day <= END_DATE):
                    continue

                # Keep only commits GitHub attributes to the requested account.
                author_login = (item.get("author") or {}).get("login")
                if author_login and author_login.lower() != USERNAME.lower():
                    continue

                message = (commit.get("message") or "").splitlines()[0].strip()
                committer_data = commit.get("committer") or {}
                found[sha] = {
                    "sha": sha,
                    "short_sha": sha[:7],
                    "repository": repo["name"],
                    "repository_url": repo.get("html_url", ""),
                    "branch_checked": branch,
                    "author_date": author_dt.astimezone(timezone.utc).isoformat(),
                    "committer_date": committer_data.get("date", ""),
                    "weekday": author_dt.strftime("%A"),
                    "day_type": "Weekend" if author_dt.weekday() >= 5 else "Weekday",
                    "message": message,
                    "commit_url": item.get("html_url", ""),
                    "author_login": author_login or "",
                    "author_email": author_data.get("email", ""),
                }

            if len(batch) < PER_PAGE:
                break
            page += 1
            time.sleep(REQUEST_DELAY_SECONDS)

        time.sleep(REQUEST_DELAY_SECONDS)

    return list(found.values())


def classify(text_value: str, mapping: dict[str, tuple[str, ...]]) -> list[str]:
    value = text_value.lower()
    return [
        label
        for label, keywords in mapping.items()
        if any(keyword in value for keyword in keywords)
    ]


def write_csv(commits: list[dict[str, Any]]) -> None:
    fields = [
        "author_date", "day_type", "weekday", "repository", "branch_checked",
        "short_sha", "sha", "message", "commit_url", "repository_url",
        "author_login", "author_email", "committer_date",
    ]
    with CSV_FILE.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for commit in sorted(commits, key=lambda x: x["author_date"]):
            writer.writerow(commit)


def write_monthly_report(
    commits: list[dict[str, Any]],
    repositories: list[dict[str, Any]],
) -> None:
    by_month: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for commit in commits:
        by_month[commit["author_date"][:7]].append(commit)

    weekend_count = sum(c["day_type"] == "Weekend" for c in commits)
    weekday_count = len(commits) - weekend_count
    repo_counts = Counter(c["repository"] for c in commits)
    tech_counts: Counter[str] = Counter()
    work_counts: Counter[str] = Counter()

    for commit in commits:
        combined = f'{commit["repository"]} {commit["message"]}'
        tech_counts.update(classify(combined, TECH_KEYWORDS))
        work_counts.update(classify(commit["message"], WORK_KEYWORDS))

    lines = [
        f"# GitHub Development Activity Audit — {USERNAME}",
        "",
        f"**Audit window:** {START_DATE.isoformat()} to {END_DATE.isoformat()}",
        f"**Generated:** {datetime.now().astimezone().isoformat(timespec='seconds')}",
        "",
        "> This report is generated from GitHub API data. It records commits found on",
        "> repository default branches and `gh-pages` branches; it does not fabricate",
        "> activity. It is not a complete count of issues, pull requests, reviews, or",
        "> other contribution types shown on the GitHub profile graph.",
        "",
        "## Summary",
        "",
        f"- Public, non-fork repositories checked: **{len(repositories)}**",
        f"- Matching commits found: **{len(commits)}**",
        f"- Weekend commits: **{weekend_count}**",
        f"- Weekday commits: **{weekday_count}**",
        f"- Repositories with matching commits: **{len(repo_counts)}**",
        "",
        "## Monthly activity",
        "",
        "| Month | Commits | Weekend | Weekday | Repositories |",
        "|---|---:|---:|---:|---:|",
    ]

    month_cursor = date(START_DATE.year, START_DATE.month, 1)
    while month_cursor <= date(END_DATE.year, END_DATE.month, 1):
        month_key = month_cursor.strftime("%Y-%m")
        month_commits = by_month.get(month_key, [])
        wknd = sum(c["day_type"] == "Weekend" for c in month_commits)
        wkdy = len(month_commits) - wknd
        month_repos = len({c["repository"] for c in month_commits})
        lines.append(
            f"| {month_key} | {len(month_commits)} | {wknd} | {wkdy} | {month_repos} |"
        )
        if month_cursor.month == 12:
            month_cursor = date(month_cursor.year + 1, 1, 1)
        else:
            month_cursor = date(month_cursor.year, month_cursor.month + 1, 1)

    lines += ["", "## Repository activity", ""]
    if repo_counts:
        for repo, count in repo_counts.most_common():
            lines.append(f"- **{repo}:** {count} commit(s)")
    else:
        lines.append("No matching commits were returned for this audit window.")

    lines += ["", "## Technology signals from commit messages and repository names", ""]
    lines.append(
        "> These are keyword-based hints, not a verified inventory of technologies "
        "used in each code change."
    )
    if tech_counts:
        for label, count in tech_counts.most_common():
            lines.append(f"- {label}: {count} matching commit(s)")
    else:
        lines.append("- No technology keywords matched.")

    lines += ["", "## Work-type signals from commit messages", ""]
    if work_counts:
        for label, count in work_counts.most_common():
            lines.append(f"- {label}: {count} matching commit(s)")
    else:
        lines.append("- No work-type keywords matched.")

    lines += ["", "## Commit timeline", ""]
    if commits:
        for commit in sorted(commits, key=lambda x: x["author_date"]):
            lines.append(
                f'- `{commit["author_date"][:10]}` **{commit["repository"]}** '
                f'— {commit["message"] or "(no commit message)"} '
                f'([{commit["short_sha"]}]({commit["commit_url"]})) '
                f'— {commit["day_type"]}'
            )
    else:
        lines.append("No commits to display.")

    lines += [
        "",
        "## Contribution graph checks",
        "",
        "If a commit is missing from the GitHub contribution graph, verify that:",
        "- The commit email is associated with your GitHub account.",
        "- The commit is on the repository's default branch or `gh-pages`.",
        "- The repository is not a fork (unless the contribution was accepted upstream).",
        "- GitHub has had time to refresh the contribution graph.",
        "",
        "See GitHub's documentation: "
        "https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile",
        "",
    ]

    REPORT_FILE.write_text("\n".join(lines), encoding="utf-8")


def write_roadmap() -> None:
    lines = [
        "# Forward-Looking Weekend Development Roadmap",
        "",
        f"**Created:** {datetime.now().astimezone().date().isoformat()}",
        "",
        "> This is a plan for future work, not a record of completed work. "
        "Only add an item to a progress log after you actually complete it and "
        "commit the resulting change.",
        "",
        "## Suggested cadence",
        "",
        "- **Saturday:** one focused implementation task with a measurable outcome.",
        "- **Sunday:** tests, edge cases, documentation, and a short technical note.",
        "- **Weekdays:** optional small fixes or learning exercises when time permits.",
        "- Keep the cadence sustainable; do not create empty commits to fill the graph.",
        "",
    ]

    for project, tasks in PROJECT_IDEAS.items():
        lines += [f"## {project}", ""]
        for task in tasks:
            lines.append(f"- [ ] {task}")
        lines.append("")

    lines += [
        "## Definition of done for each weekend task",
        "",
        "1. A real code, test, configuration, or documentation change exists.",
        "2. The relevant test or validation command has been run.",
        "3. The commit message describes the actual change.",
        "4. The work is pushed to the correct repository branch.",
        "5. The README or project notes are updated when the change affects setup,",
        "   architecture, API behavior, or operational decisions.",
        "",
        "Suggested commit format:",
        "",
        "```text",
        "feat(redis): add cache-aside example with TTL",
        "fix(orders): reject invalid order state transition",
        "test(auth): cover expired refresh token",
        "docs(sentinel): document telemetry event schema",
        "```",
        "",
    ]

    ROADMAP_FILE.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    if END_DATE < START_DATE:
        raise SystemExit("END_DATE must be on or after START_DATE.")

    print(f"Auditing {USERNAME} from {START_DATE} through {END_DATE}...")
    print("This is a read-only audit. No GitHub data will be changed.")

    repositories = fetch_repositories()
    print(f"Found {len(repositories)} public, non-fork repositories.")

    all_commits: dict[str, dict[str, Any]] = {}
    for index, repo in enumerate(repositories, start=1):
        print(f"[{index}/{len(repositories)}] Checking {repo['name']}...")
        for commit in fetch_repo_commits(repo):
            all_commits[commit["sha"]] = commit

    commits = sorted(
        all_commits.values(),
        key=lambda item: item["author_date"],
    )

    write_csv(commits)
    write_monthly_report(commits, repositories)
    write_roadmap()

    weekend_count = sum(c["day_type"] == "Weekend" for c in commits)
    print("\nAudit complete.")
    print(f"Matching commits: {len(commits)}")
    print(f"Weekend commits: {weekend_count}")
    print(f"Weekday commits: {len(commits) - weekend_count}")
    print(f"Created: {CSV_FILE.resolve()}")
    print(f"Created: {REPORT_FILE.resolve()}")
    print(f"Created: {ROADMAP_FILE.resolve()}")
    print("\nReview the reports before using any information in a resume or portfolio.")


if __name__ == "__main__":
    main()
