"""CLI entry point for GitCity."""

import argparse
import sys
from pathlib import Path

from .extractor import extract
from .layout import layout
from .render import render


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a 3D city from git history.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m gitcity /path/to/repo
  python -m gitcity /path/to/repo -o my-city.html
  python -m gitcity /path/to/repo --max-commits 10000
        """,
    )
    parser.add_argument(
        "repo",
        help="Path to the git repository",
    )
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="Output HTML file path (default: <repo-name>-city.html)",
    )
    parser.add_argument(
        "--max-commits",
        type=int,
        default=5000,
        help="Maximum number of commits to process (default: 5000)",
    )

    args = parser.parse_args()

    repo_path = Path(args.repo).resolve()
    if not repo_path.exists():
        print(f"Error: {repo_path} does not exist", file=sys.stderr)
        sys.exit(1)
    if not (repo_path / ".git").exists():
        print(f"Error: {repo_path} is not a git repository", file=sys.stderr)
        sys.exit(1)

    repo_name = repo_path.name
    output_path = args.output or f"{repo_name}-city.html"

    print(f"Extracting git history from {repo_path}...")
    data = extract(str(repo_path), max_commits=args.max_commits)
    if not data.commits:
        print("Error: no commits found in repository", file=sys.stderr)
        sys.exit(1)
    print(f"  {len(data.commits)} commits, {len(data.authors)} authors")
    print(f"  {data.time_span_days:.0f} days, +{data.total_insertions:,} −{data.total_deletions:,} lines")

    print("Laying out city...")
    city = layout(data)
    print(f"  {len(city.buildings)} buildings, {len(city.roads)} roads")

    print(f"Rendering to {output_path}...")
    render(data, city, repo_name, output_path)

    print(f"Done! Open {output_path} in a browser.")


if __name__ == "__main__":
    main()
