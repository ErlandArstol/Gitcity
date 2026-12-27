"""Map commit data to 3D city layout."""

import hashlib
from dataclasses import dataclass

from .extractor import Commit, RepoData


@dataclass
class Building:
    """A single building in the city."""
    x: float  # time axis
    y: float  # height (diff size)
    z: float  # lane (branch)
    width: float
    depth: float
    color: str  # hex color from author
    commit: Commit
    is_merge: bool


@dataclass
class City:
    buildings: list[Building]
    roads: list[dict]  # road segments between buildings
    bounds: dict  # x_min, x_max, z_min, z_max
    authors: dict[str, dict]  # email -> {name, color, commit_count}


# Distinct vibrant color palette for authors (neon night-city style)
AUTHOR_COLORS = [
    "#ff2d55", "#2d9bff", "#2dff7a", "#ffb02d", "#b26bff",
    "#00e5ff", "#ff6b2d", "#5d8bff", "#ff2da1", "#2dffdd",
    "#a8ff2d", "#ff4d2d", "#ff2d2d", "#ffe52d", "#ff8b2d",
    "#e52dff", "#2dd4ff", "#2dffb0", "#ff9b2d", "#ff5d8b",
]


def _author_color(email: str, author_index: dict[str, int]) -> str:
    """Assign a consistent color to each author."""
    if email not in author_index:
        author_index[email] = len(author_index)
    idx = author_index[email]
    return AUTHOR_COLORS[idx % len(AUTHOR_COLORS)]


GENERIC_DIRS = {"src", "lib", "app", "pkg", "source", "code", "."}


def _path_district(path: str) -> str:
    """Extract a meaningful district name from a file path.

    Uses the first directory component, unless it's a generic container
    like 'src' or 'lib', in which case it uses the second component.
    """
    parts = [p for p in path.split("/") if p]
    if not parts:
        return "(root)"
    if len(parts) == 1:
        return "(root)"
    first = parts[0]
    if first in GENERIC_DIRS and len(parts) > 2:
        return f"{first}/{parts[1]}"
    return first


def _detect_lanes(commits: list[Commit]) -> dict[str, int]:
    """Assign each commit to a 'district' lane based on file paths.

    Commits that touch the same areas of the codebase are placed in the
    same lane (district of the city). This creates visually meaningful
    neighborhoods: the 'core' district, the 'tests' district, etc.

    Merge commits are placed on lane 0 (the central boulevard).
    """
    if not commits:
        return {}

    # Count path prefixes across all commits to find major districts
    prefix_counts: dict[str, int] = {}
    for commit in commits:
        for path in commit.paths:
            prefix = _path_district(path)
            prefix_counts[prefix] = prefix_counts.get(prefix, 0) + 1

    # Keep top N districts, rest go to 'misc'
    MAX_DISTRICTS = 12
    sorted_prefixes = sorted(prefix_counts.items(), key=lambda x: -x[1])
    top_prefixes = {p for p, _ in sorted_prefixes[:MAX_DISTRICTS]}

    # Assign lane numbers to districts (sorted by frequency for stability)
    district_lanes: dict[str, int] = {}
    for i, (prefix, _) in enumerate(sorted_prefixes[:MAX_DISTRICTS]):
        district_lanes[prefix] = i
    misc_lane = len(district_lanes)

    lane_map: dict[str, int] = {}

    for commit in commits:
        if len(commit.parents) > 1:
            # Merge commits go on the central boulevard
            lane_map[commit.hash] = 0
            continue

        if not commit.paths:
            lane_map[commit.hash] = 0
            continue

        # Find the dominant district for this commit's paths
        commit_prefixes: dict[str, int] = {}
        for path in commit.paths:
            prefix = _path_district(path)
            if prefix not in top_prefixes:
                prefix = "(misc)"
            commit_prefixes[prefix] = commit_prefixes.get(prefix, 0) + 1

        dominant = max(commit_prefixes.items(), key=lambda x: x[1])[0]
        lane_map[commit.hash] = district_lanes.get(dominant, misc_lane)

    return lane_map


def _hash_to_float(h: str) -> float:
    """Deterministic pseudo-random float from a hash string."""
    return int(hashlib.md5(h.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def layout(data: RepoData, max_height: float = 50.0) -> City:
    """Generate city layout from repo data."""
    if not data.commits:
        return City(buildings=[], roads=[], bounds={}, authors={})

    commits = data.commits
    lane_map = _detect_lanes(commits)
    author_index: dict[str, int] = {}

    # Time range for X axis
    t_min = commits[0].date.timestamp()
    t_max = commits[-1].date.timestamp()
    t_range = max(t_max - t_min, 1)

    # X spans 0-200 units
    X_SCALE = 200.0
    # Z lane spacing
    Z_SPACING = 8.0
    # Max diff for height normalization
    max_diff = max((c.insertions + c.deletions for c in commits), default=1)
    max_diff = max(max_diff, 1)

    buildings: list[Building] = []
    author_stats: dict[str, dict] = {}

    for commit in commits:
        # X: time position
        x = ((commit.date.timestamp() - t_min) / t_range) * X_SCALE

        # Z: lane position with slight jitter for visual interest
        lane = lane_map.get(commit.hash, 0)
        jitter = (_hash_to_float(commit.hash) - 0.5) * 2.0
        z = lane * Z_SPACING + jitter

        # Y: height from diff size (log scale for better distribution)
        diff = commit.insertions + commit.deletions
        is_merge = len(commit.parents) > 1
        if is_merge:
            # Merges are low, wide plazas
            y = 1.5
            width = 4.0
            depth = 4.0
        else:
            import math
            y = max(1.0, (math.log(1 + diff) / math.log(1 + max_diff)) * max_height)
            width = 1.5 + _hash_to_float(commit.hash + "w") * 1.5
            depth = 1.5 + _hash_to_float(commit.hash + "d") * 1.5

        color = _author_color(commit.email, author_index)

        # Track author stats
        if commit.email not in author_stats:
            author_stats[commit.email] = {
                "name": commit.author,
                "color": color,
                "commit_count": 0,
                "total_diff": 0,
            }
        author_stats[commit.email]["commit_count"] += 1
        author_stats[commit.email]["total_diff"] += diff

        buildings.append(Building(
            x=x,
            y=y,
            z=z,
            width=width,
            depth=depth,
            color=color,
            commit=commit,
            is_merge=is_merge,
        ))

    # Build road network: connect each commit to its parents
    roads: list[dict] = []
    building_by_hash = {b.commit.hash: b for b in buildings}
    for b in buildings:
        for parent_hash in b.commit.parents:
            parent_b = building_by_hash.get(parent_hash)
            if parent_b:
                roads.append({
                    "x1": parent_b.x,
                    "z1": parent_b.z,
                    "x2": b.x,
                    "z2": b.z,
                    "is_merge": b.is_merge,
                })

    # Center Z axis around 0 for visual balance
    if buildings:
        z_center = (min(b.z for b in buildings) + max(b.z for b in buildings)) / 2
        for b in buildings:
            b.z -= z_center
        for road in roads:
            road["z1"] -= z_center
            road["z2"] -= z_center

    # Calculate bounds
    all_x = [b.x for b in buildings]
    all_z = [b.z for b in buildings]
    bounds = {
        "x_min": min(all_x) - 5,
        "x_max": max(all_x) + 5,
        "z_min": min(all_z) - 5,
        "z_max": max(all_z) + 5,
        "y_max": max((b.y for b in buildings), default=10) + 5,
    }

    return City(
        buildings=buildings,
        roads=roads,
        bounds=bounds,
        authors=author_stats,
    )
