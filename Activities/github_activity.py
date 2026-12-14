
import subprocess
from pathlib import Path
from datetime import date

START_DATE = "2026-05-01"
END_DATE = "2026-12-14"

LOG_FILE = Path("weekend-activities.txt")
IDEAS_FILE = Path("technical-learning-ideas.md")

# Add the actual local paths of your Git repositories here.
# Paths can be absolute or relative to this script.
REPOSITORIES = [
    Path("."),
    Path("../Cerevix-AI"),
    Path("../Criticizer"),
    Path("../Sentinel-Axon"),
    Path("../Handmade-Haven"),
    Path("../OrderSphere"),
    Path("../Melofy"),
    Path("../React-Verb-Game"),
    Path("../BlogNest"),
    Path("../Personal-Portfolio"),
]

TECHNICAL_IDEAS = {
    "Python": [
        "Explore decorators, generators and context managers.",
        "Implement reusable utility modules and exception handling.",
        "Study asynchronous programming using asyncio.",
        "Build REST APIs with FastAPI and Pydantic.",
    ],
    "NumPy": [
        "Explore array broadcasting and vectorization.",
        "Compare NumPy operations with native Python loops.",
        "Study matrix operations and linear algebra.",
        "Implement numerical data transformations.",
    ],
    "Pandas": [
        "Clean datasets using DataFrame operations.",
        "Explore groupby, merge and pivot_table.",
        "Handle missing values and duplicate records.",
        "Build a CSV data analysis pipeline.",
    ],
    "MongoDB": [
        "Design normalized and embedded document schemas.",
        "Explore aggregation pipelines.",
        "Study compound indexes and query optimization.",
        "Implement pagination and filtering.",
        "Explore MongoDB transactions.",
    ],
    "Redis": [
        "Implement caching for frequently accessed API responses.",
        "Explore TTL-based cache expiration.",
        "Study cache invalidation strategies.",
        "Implement rate limiting with Redis.",
        "Explore Redis Pub/Sub and background job queues.",
    ],
    "Backend Engineering": [
        "Implement JWT authentication and refresh tokens.",
        "Explore API versioning and request validation.",
        "Add structured logging and centralized error handling.",
        "Study database connection pooling.",
        "Explore Docker and Docker Compose.",
    ],
    "AI and LLM Engineering": [
        "Build a semantic search pipeline using embeddings.",
        "Explore RAG architecture and retrieval evaluation.",
        "Implement structured LLM outputs.",
        "Compare model latency and token usage.",
        "Build an AI-powered document analysis prototype.",
    ],
    "Project Ideas": [
        "Redis-powered API analytics and caching dashboard.",
        "Python and Pandas-based GitHub activity analyzer.",
        "MongoDB-based inventory and order management system.",
        "FastAPI-based data processing service.",
        "AI-powered resume and job description matcher.",
        "Real-time application monitoring dashboard.",
        "Personal finance data visualization platform.",
        "Document search engine using RAG.",
    ],
}


def run_git(repo, args):
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None


def discover_commits():
    commits = set()

    for repo in REPOSITORIES:
        if not repo.exists():
            print(f"Skipping missing directory: {repo}")
            continue

        repo_name = run_git(repo, ["rev-parse", "--show-toplevel"])

        if not repo_name:
            print(f"Not a Git repository: {repo}")
            continue

        repo_name = Path(repo_name).name

        output = run_git(repo, [
            "log",
            "--all",
            "--no-merges",
            f"--since={START_DATE} 00:00:00",
            f"--until={END_DATE} 23:59:59",
            "--date=short",
            "--pretty=format:%ad%x09%an%x09%s%x09%h",
        ])

        if not output:
            continue

        for line in output.splitlines():
            parts = line.split("\t", 3)

            if len(parts) != 4:
                continue

            commit_date, author, message, commit_hash = parts

            try:
                date.fromisoformat(commit_date)
            except ValueError:
                continue

            # Preserve actual commit metadata.
            activity = (
                f"{commit_date}|[{repo_name}] "
                f"{author}: {message} ({commit_hash})"
            )
            commits.add(activity)

    return sorted(commits)


def generate_log():
    commits = discover_commits()

    if not commits:
        print("No matching Git commits found.")
        print("Check your repository paths and date range.")
        return

    LOG_FILE.write_text(
        "\n".join(commits) + "\n",
        encoding="utf-8",
    )

    print(f"\nGenerated {len(commits)} verified commit entries.")
    print(f"Saved to: {LOG_FILE.resolve()}")


def generate_ideas():
    sections = ["# Technical Learning and Project Ideas\n"]

    sections.append(
        "These are suggested learning topics and project ideas, "
        "not historical claims about completed work.\n"
    )

    for category, ideas in TECHNICAL_IDEAS.items():
        sections.append(f"\n## {category}\n")

        for idea in ideas:
            sections.append(f"- {idea}")

    IDEAS_FILE.write_text(
        "\n".join(sections) + "\n",
        encoding="utf-8",
    )

    print(f"Technical ideas saved to: {IDEAS_FILE.resolve()}")


def validate_log():
    if not LOG_FILE.exists():
        print("Create the activity log first.")
        return

    valid = 0
    invalid = 0

    for entry in LOG_FILE.read_text(
        encoding="utf-8"
    ).splitlines():

        if not entry.strip():
            continue

        try:
            date_str, activity = entry.split("|", 1)
            date.fromisoformat(date_str)

            if not activity.strip():
                raise ValueError("Empty activity")

            valid += 1
            print(f"{date_str}: {activity}")

        except ValueError:
            invalid += 1
            print(f"Invalid entry: {entry}")

    print(f"\nValidation complete: {valid} valid, {invalid} invalid.")


def main():
    generate_log()
    generate_ideas()
    validate_log()


if __name__ == "__main__":
    main()
