
import subprocess
from pathlib import Path
from datetime import datetime

LOG_FILE = Path("weekend-activities.txt")

def run_git(args, env=None):
    subprocess.run(
        ["git", *args],
        check=True,
        env=env
    )

def main():
    if not LOG_FILE.exists():
        print("Create weekend-activities.txt first.")
        return

    entries = LOG_FILE.read_text(encoding="utf-8").splitlines()

    for entry in entries:
        if not entry.strip():
            continue

        try:
            date_str, activity = entry.split("|", 1)
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            print(f"Invalid entry: {entry}")
            continue

        print(f"{date_str}: {activity}")

    print("\nActivities validated.")
    print("Record and commit genuine work for the corresponding dates.")

if __name__ == "__main__":
    main()
