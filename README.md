# GitCity

**Generative art from git history.** Transform any git repository into a living, animated 3D city where every commit is a building, every author is a color, and every branch is a street.

![GitCity](https://img.shields.io/badge/git-city-4a8aff?style=flat-square)

## The Idea

A repository's commit history is a portrait of how software actually gets made — the messy merges, the Friday-afternoon spikes, the one developer who only writes one-line fixes. GitCity renders that history as a navigable 3D metropolis:

- **Buildings** = commits. Height is diff size (log scale). Color is author.
- **Districts** = areas of the codebase. Commits touching `src/core/` cluster together; `tests/` forms its own neighborhood.
- **Roads** = parent-child relationships between commits.
- **Plazas** = merge commits — low, wide, and glowing white.
- **Traffic** = particles flowing along roads, showing the flow of development.
- **Time** = the X axis. Scrub the timeline to watch the city grow.

## Quick Start

```bash
# Clone this repo
git clone <this-repo>
cd gitcity

# Generate a city from any git repository
python3 -m gitcity /path/to/your/repo

# Open the result
open your-repo-city.html  # macOS
xdg-open your-repo-city.html  # Linux
```

## Usage

```
python3 -m gitcity <repo-path> [options]
```

| Option | Description | Default |
|--------|-------------|---------|
| `repo` | Path to the git repository | (required) |
| `-o`, `--output` | Output HTML file path | `<repo-name>-city.html` |
| `--max-commits` | Maximum commits to process | `5000` |

### Examples

```bash
# Basic usage
python3 -m gitcity ~/code/my-project

# Custom output path
python3 -m gitcity ~/code/my-project -o city.html

# Limit to last 1000 commits for huge repos
python3 -m gitcity ~/code/linux --max-commits 1000
```

## Controls

Once you open the generated HTML file in a browser:

| Control | Action |
|---------|--------|
| **Drag** | Orbit the camera |
| **Scroll** | Zoom in/out |
| **Right-drag** | Pan |
| **Hover** | See commit details (hash, author, message, diff) |
| **Click** | Focus camera on a building |
| **Auto-rotate** | Toggle automatic camera rotation |
| **Replay growth** | Watch the city build itself from the first commit |
| **Reset view** | Return to the default camera angle |
| **Timeline** | Click anywhere to scrub through history |

## How It Works

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  extractor.py│────▶│  layout.py   │────▶│  render.py   │
│              │     │              │     │              │
│ Reads git    │     │ Maps commits │     │ Generates    │
│ log, parse   │     │ to 3D coords:│     │ self-contained│
│ commits,     │     │ X=time       │     │ HTML with    │
│ authors,     │     │ Y=diff size  │     │ Three.js     │
│ diffs        │     │ Z=district   │     │ scene        │
└──────────────┘     └──────────────┘     └──────────────┘
```

1. **Extractor** runs `git log` with `--numstat` to get commit metadata, authorship, and line counts.
2. **Layout** assigns each commit a 3D position:
   - **X**: timestamp (chronological, left to right)
   - **Y**: log-scaled diff size (insertions + deletions)
   - **Z**: district lane based on file paths (top-level directory, with special handling for generic dirs like `src/`)
   - **Color**: hashed from author email into a 20-color palette
3. **Renderer** generates a single HTML file with an embedded Three.js scene. The data is inlined as JSON — no server needed.

## Requirements

- Python 3.10+
- Git
- A modern browser with WebGL support (for viewing)
- Internet connection (for loading Three.js from CDN)

## Project Structure

```
gitcity/
├── __init__.py
├── __main__.py      # CLI entry point
├── extractor.py     # Git data extraction
├── layout.py        # 3D city layout algorithm
├── render.py        # HTML/Three.js generation
└── README.md
```

## License

MIT
