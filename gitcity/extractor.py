"""Extract commit data from a git repository."""

import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class Commit:
    hash: str
    short_hash: str
    author: str
    email: str
    date: datetime
    message: str
    files_changed: int
    insertions: int
    deletions: int
    paths: list[str] = field(default_factory=list)
    parents: list[str] = field(default_factory=list)
    branch_lane: int = 0  # assigned by layout engine


@dataclass
class RepoData:
    commits: list[Commit]
    authors: dict[str, str]  # email -> name
    time_span_days: float
    total_insertions: int
    total_deletions: int


def _run_git(repo_path: str, args: list[str]) -> str:
    result = subprocess.run(
        ["git", "-C", repo_path] + args,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        # Empty repo or other git error — return empty string
        if "does not have any commits" in result.stderr or "bad default revision" in result.stderr:
            return ""
        raise subprocess.CalledProcessError(
            result.returncode, result.args, result.stdout, result.stderr
        )
    return result.stdout


def extract(repo_path: str, max_commits: int = 5000) -> RepoData:
    """Extract commit history from a git repository."""
    repo_path = str(Path(repo_path).resolve())

    # Get commits with numstat for diff sizes
    fmt = "%H%x1f%h%x1f%an%x1f%ae%x1f%aI%x1f%s%x1f%P"
    log_output = _run_git(repo_path, [
        "log",
        f"--max-count={max_commits}",
        f"--format={fmt}",
        "--numstat",
        "--no-merges",  # we'll handle merges separately
    ])

    # Also get merge commits
    merge_output = _run_git(repo_path, [
        "log",
        f"--max-count={max_commits}",
        "--merges",
        f"--format={fmt}",
    ])

    commits = []
    authors: dict[str, str] = {}

    # Parse non-merge commits with numstat
    for line in log_output.strip().split("\n"):
        if not line.strip():
            continue
        # Commit header lines use \x1f separators
        if "\x1f" in line:
            parts = line.split("\x1f")
            if len(parts) >= 7 and len(parts[0]) == 40:
                commit = Commit(
                    hash=parts[0],
                    short_hash=parts[1],
                    author=parts[2],
                    email=parts[3],
                    date=datetime.fromisoformat(parts[4]),
                    message=parts[5][:80],
                    files_changed=0,
                    insertions=0,
                    deletions=0,
                    parents=parts[6].split() if parts[6] else [],
                )
                authors[commit.email] = commit.author
                commits.append(commit)
        # numstat lines are tab-separated: insertions\tdeletions\tpath
        elif "\t" in line and commits:
            parts = line.split("\t")
            if len(parts) >= 3:
                try:
                    ins = int(parts[0]) if parts[0] != "-" else 0
                    dels = int(parts[1]) if parts[1] != "-" else 0
                    commits[-1].insertions += ins
                    commits[-1].deletions += dels
                    commits[-1].files_changed += 1
                    commits[-1].paths.append(parts[2])
                except (ValueError, IndexError):
                    pass

    # Parse merge commits
    for line in merge_output.strip().split("\n"):
        if not line.strip():
            continue
        parts = line.split("\x1f")
        if len(parts) >= 7 and len(parts[0]) == 40:
            commit = Commit(
                hash=parts[0],
                short_hash=parts[1],
                author=parts[2],
                email=parts[3],
                date=datetime.fromisoformat(parts[4]),
                message=parts[5][:80],
                files_changed=0,
                insertions=0,
                deletions=0,
                parents=parts[6].split() if parts[6] else [],
            )
            authors[commit.email] = commit.author
            commits.append(commit)

    # Sort by date
    commits.sort(key=lambda c: c.date)

    # Calculate time span
    if commits:
        time_span = (commits[-1].date - commits[0].date).total_seconds() / 86400
    else:
        time_span = 0

    return RepoData(
        commits=commits,
        authors=authors,
        time_span_days=max(time_span, 1),
        total_insertions=sum(c.insertions for c in commits),
        total_deletions=sum(c.deletions for c in commits),
    )
