
import os
import json
import urllib.request
import urllib.parse
import urllib.error

from pathlib import Path
from collections import Counter, defaultdict
from datetime import date

USERNAME = "DRSTRANGE-cloud"

START_DATE = "2026-05-01"
END_DATE = "2026-12-14"

LOG_FILE = Path("weekend-activities.txt")
REPORT_FILE = Path("monthly-development-report.md")
IDEAS_FILE = Path("technical-learning-ideas.md")

API = "https://api.github.com"

TOKEN = os.getenv("GITHUB_TOKEN")


def github_get(endpoint):
    request = urllib.request.Request(
        API + endpoint,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "GitHub-Activity-Tracker",
            **(
                {"Authorization": f"Bearer {TOKEN}"}
                if TOKEN else {}
            ),
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        message = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"GitHub API error {error.code}: {message}"
        ) from error


def classify(repo, message):
    text = f"{repo} {message}".lower()

    categories = [
        ("Redis", ["redis", "bullmq", "pub/sub", "cache"]),
        ("MongoDB", ["mongodb", "mongoose", "mongo"]),
        ("Python", ["python", "fastapi", "flask"]),
        ("Pandas", ["pandas", "dataframe"]),
        ("NumPy", ["numpy", "numerical"]),
        ("AI/LLM", ["gemini", "groq", "llm", "rag", "embedding", "ai"]),
        ("Backend", ["api", "backend", "server", "auth", "database"]),
        ("Frontend", ["react", "next.js", "frontend", "ui", "css"]),
        ("DevOps", ["docker", "aws", "deployment", "ci/cd"]),
    ]

    for category, keywords in categories:
        if any(keyword in text for keyword in keywords):
            return category

    return "General Development"


def fetch_commits():
    commits = []

    print("Fetching GitHub commits...")

    for page in range(1, 11):
        query = urllib.parse.urlencode({
            "q": (
                f"author:{USERNAME} "
                f"committer-date:{START_DATE}..{END_DATE}"
            ),
            "sort": "committer-date",
            "order": "asc",
            "per_page": 100,
            "page": page,
        })

        data = github_get("/search/commits?" + query)
        items = data.get("items", [])

        if not items:
            break

        for item in items:
            repo = item.get("repository", {}).get("full_name", "")
            commit = item.get("commit", {})

            author = item.get("author") or {}
            message = commit.get("message", "").splitlines()[0]

            # Use the original commit author date.
            commit_date = (
                commit.get("author", {}).get("date", "")
            )[:10]

            sha = item.get("sha", "")[:7]

            try:
                date.fromisoformat(commit_date)
            except ValueError:
                continue

            commits.append({
                "date": commit_date,
                "repo": repo,
                "author": author.get("login", "Unknown"),
                "message": message,
                "sha": sha,
                "category": classify(repo, message),
                "url": item.get("html_url", ""),
            })

        print(
            f"Page {page}: {len(items)} commits retrieved"
        )

        if len(items) < 100:
            break

    return commits


def generate_log(commits):
    unique = {
        commit["sha"]: commit
        for commit in commits
    }

    commits = sorted(
        unique.values(),
        key=lambda item: (item["date"], item["sha"])
    )

    lines = []

    for item in commits:
        lines.append(
            f'{item["date"]}|'
            f'[{item["repo"]}] '
            f'[{item["category"]}] '
            f'{item["message"]} '
            f'({item["sha"]})'
        )

    LOG_FILE.write_text(
        "\n".join(lines) + ("\n" if lines else ""),
        encoding="utf-8",
    )

    print(f"\nVerified commits: {len(commits)}")
    print(f"Activity log: {LOG_FILE.resolve()}")

    return commits


def generate_monthly_report(commits):
    monthly = defaultdict(list)

    for item in commits:
        month = item["date"][:7]
        monthly[month].append(item)

    lines = [
        "# Monthly Development Report",
        "",
        f"Period: {START_DATE} to {END_DATE}",
        f"GitHub account: {USERNAME}",
        "",
        "This report contains retrieved GitHub commits only.",
        "",
    ]

    for month in sorted(monthly):
        entries = monthly[month]

        lines.extend([
            f"## {month}",
            "",
            f"Total commits: {len(entries)}",
            "",
        ])

        categories = Counter(
            item["category"] for item in entries
        )

        lines.append("### Technical areas")

        for category, count in categories.most_common():
            lines.append(f"- {category}: {count} commits")

        lines.extend(["", "### Repositories"])

        repos = sorted(set(item["repo"] for item in entries))

        for repo in repos:
            lines.append(f"- {repo}")

        lines.extend(["", "### Commit history"])

        for item in entries:
            lines.append(
                f'- **{item["date"]}** [{item["category"]}] '
                f'{item["message"]} '
                f'— {item["repo"]}'
            )

        lines.append("")

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print(f"Monthly report: {REPORT_FILE.resolve()}")


def generate_ideas():
    ideas = {
        "Redis": [
            "Build an API caching layer with TTL.",
            "Implement distributed rate limiting.",
            "Explore Redis Pub/Sub messaging.",
            "Implement BullMQ background jobs.",
            "Measure cache hit and miss ratios.",
        ],
        "MongoDB": [
            "Design optimized document schemas.",
            "Implement aggregation pipelines.",
            "Explore compound and text indexes.",
            "Build an analytics dashboard.",
            "Study transactions and pagination.",
        ],
        "Python": [
            "Build reusable FastAPI services.",
            "Explore asyncio and concurrent programming.",
            "Implement Python logging and testing.",
            "Build automated data processing scripts.",
        ],
        "Pandas and NumPy": [
            "Create a dataset cleaning pipeline.",
            "Explore vectorization and broadcasting.",
            "Analyze datasets using groupby and merge.",
            "Build statistical data summaries.",
        ],
        "AI and LLM": [
            "Build a document-based RAG application.",
            "Explore embedding-based semantic search.",
            "Implement structured LLM responses.",
            "Evaluate retrieval quality and latency.",
        ],
        "Project Ideas": [
            "GitHub contribution analytics dashboard.",
            "Redis-powered application monitoring system.",
            "MongoDB inventory analytics platform.",
            "Python-based automated data pipeline.",
            "AI-powered document search engine.",
        ],
    }

    lines = [
        "# Technical Learning and Project Ideas",
        "",
        "Suggested future work; not verified historical activities.",
        "",
    ]

    for category, topics in ideas.items():
        lines.append(f"## {category}")

        for topic in topics:
            lines.append(f"- {topic}")

        lines.append("")

    IDEAS_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print(f"Ideas file: {IDEAS_FILE.resolve()}")


def main():
    try:
        commits = fetch_commits()

        if not commits:
            print("No commits found in the specified period.")
            return

        commits = generate_log(commits)
        generate_monthly_report(commits)
        generate_ideas()

        print("\nActivity generation completed.")
        print("All historical entries originate from GitHub.")

    except (RuntimeError, urllib.error.URLError) as error:
        print(f"\nFailed: {error}")


if __name__ == "__main__":
    main()
