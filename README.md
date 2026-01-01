# Stale File Finder

Quick tool to hunt down old files that haven't been touched in ages. Useful for cleaning up logs, temp files, backups, or just figuring out what's been sitting around collecting digital dust.

## Why I Made This

I kept running into directories with gigabytes of old log files and forgotten backups. This script helps me find them quickly before running cleanup scripts or just manually deleting stuff.

## Quick Start

```bash
python stale_file_finder.py /path/to/search -d 30
```

That'll find everything in `/path/to/search` that hasn't been modified in the last 30 days.

## Options

| Flag | Description | Default |
|------|-------------|---------|
| `directory` | Directory to scan (required) | - |
| `-d, --days` | Days since last modification | 30 |
| `-e, --extensions` | Filter by file extensions | all files |
| `--min-size` | Minimum file size in bytes | 0 |
| `--max-size` | Maximum file size in bytes | unlimited |
| `-v, --verbose` | Show file sizes and full timestamps | off |
| `--delete` | Actually delete the files | off |
| `--dry-run` | Show what would be deleted | off |

## Examples

Find old log files:
```bash
python stale_file_finder.py /var/log -d 90 -e .log .gz
```

Find large stale files (over 100MB, older than 60 days):
```bash
python stale_file_finder.py ~/projects --min-size 104857600 -d 60 -v
```

Preview deletion without actually deleting:
```bash
python stale_file_finder.py /tmp/backups -d 7 --dry-run --delete
```

Actually delete (you'll get a confirmation prompt):
```bash
python stale_file_finder.py /tmp/cache -d 14 --delete
```

## Notes

- Skips hidden files and directories (anything starting with `.`)
- Shows relative paths from the search directory
- Sorts results by modification date (oldest first)
- The `--delete` flag will ask for confirmation unless you use `--dry-run`

## Requirements

Python 3.7+ (uses `pathlib` and f-strings). No external dependencies.
