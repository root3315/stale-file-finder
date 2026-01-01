#!/usr/bin/env python3
"""
Stale File Finder - Find files that haven't been modified in a specified time period.
"""

import argparse
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Tuple


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find files that haven't been modified in a specified time period."
    )
    parser.add_argument(
        "directory",
        type=str,
        help="Directory to search for stale files"
    )
    parser.add_argument(
        "-d", "--days",
        type=int,
        default=30,
        help="Number of days since last modification (default: 30)"
    )
    parser.add_argument(
        "-e", "--extensions",
        type=str,
        nargs="+",
        help="File extensions to filter (e.g., .log .tmp .bak)"
    )
    parser.add_argument(
        "--min-size",
        type=int,
        default=0,
        help="Minimum file size in bytes"
    )
    parser.add_argument(
        "--max-size",
        type=int,
        help="Maximum file size in bytes"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed output including file sizes"
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="Delete found stale files (use with caution)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting"
    )
    return parser.parse_args()


def get_file_mtime(filepath: Path) -> datetime:
    try:
        mtime = os.path.getmtime(filepath)
        return datetime.fromtimestamp(mtime)
    except OSError:
        return datetime.now()


def is_file_stale(filepath: Path, cutoff_date: datetime) -> bool:
    try:
        mtime = get_file_mtime(filepath)
        return mtime < cutoff_date
    except Exception:
        return False


def matches_extension(filepath: Path, extensions: List[str]) -> bool:
    if not extensions:
        return True
    file_ext = filepath.suffix.lower()
    return file_ext in [ext.lower() for ext in extensions]


def matches_size_criteria(filepath: Path, min_size: int, max_size: int) -> bool:
    try:
        size = filepath.stat().st_size
        if size < min_size:
            return False
        if max_size is not None and size > max_size:
            return False
        return True
    except OSError:
        return False


def find_stale_files(
    directory: Path,
    cutoff_date: datetime,
    extensions: List[str],
    min_size: int,
    max_size: int
) -> List[Tuple[Path, datetime, int]]:
    stale_files = []
    
    if not directory.exists():
        print(f"Error: Directory '{directory}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    if not directory.is_dir():
        print(f"Error: '{directory}' is not a directory.", file=sys.stderr)
        sys.exit(1)
    
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        
        for filename in files:
            if filename.startswith('.'):
                continue
            
            filepath = Path(root) / filename
            
            if not filepath.is_file():
                continue
            
            if not matches_extension(filepath, extensions):
                continue
            
            if not matches_size_criteria(filepath, min_size, max_size):
                continue
            
            if is_file_stale(filepath, cutoff_date):
                try:
                    mtime = get_file_mtime(filepath)
                    size = filepath.stat().st_size
                    stale_files.append((filepath, mtime, size))
                except OSError:
                    continue
    
    return stale_files


def format_size(size_bytes: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def print_results(
    stale_files: List[Tuple[Path, datetime, int]],
    verbose: bool,
    directory: Path
) -> None:
    if not stale_files:
        print("No stale files found.")
        return
    
    print(f"\nFound {len(stale_files)} stale file(s):\n")
    
    total_size = 0
    for filepath, mtime, size in sorted(stale_files, key=lambda x: x[1]):
        rel_path = filepath.relative_to(directory) if filepath.is_relative_to(directory) else filepath
        if verbose:
            print(f"  {rel_path}")
            print(f"    Modified: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"    Size: {format_size(size)}")
        else:
            print(f"  {rel_path} (modified: {mtime.strftime('%Y-%m-%d')})")
        total_size += size
    
    print(f"\nTotal size: {format_size(total_size)}")


def delete_files(
    stale_files: List[Tuple[Path, datetime, int]],
    dry_run: bool
) -> int:
    deleted_count = 0
    deleted_size = 0
    
    for filepath, mtime, size in stale_files:
        if dry_run:
            print(f"Would delete: {filepath}")
            deleted_count += 1
            deleted_size += size
        else:
            try:
                filepath.unlink()
                print(f"Deleted: {filepath}")
                deleted_count += 1
                deleted_size += size
            except OSError as e:
                print(f"Error deleting {filepath}: {e}", file=sys.stderr)
    
    action = "Would delete" if dry_run else "Deleted"
    print(f"\n{action} {deleted_count} file(s), {format_size(deleted_size)} total.")
    return deleted_count


def main() -> None:
    args = parse_args()
    
    directory = Path(args.directory).resolve()
    cutoff_date = datetime.now() - timedelta(days=args.days)
    
    print(f"Searching for files not modified in the last {args.days} days...")
    print(f"Directory: {directory}")
    print(f"Cutoff date: {cutoff_date.strftime('%Y-%m-%d')}")
    
    if args.extensions:
        print(f"Extensions: {', '.join(args.extensions)}")
    if args.min_size:
        print(f"Minimum size: {args.min_size} bytes")
    if args.max_size:
        print(f"Maximum size: {args.max_size} bytes")
    
    stale_files = find_stale_files(
        directory=directory,
        cutoff_date=cutoff_date,
        extensions=args.extensions or [],
        min_size=args.min_size,
        max_size=args.max_size
    )
    
    if args.delete or args.dry_run:
        if stale_files:
            if args.delete and not args.dry_run:
                confirm = input(f"\nDelete {len(stale_files)} file(s)? (yes/no): ")
                if confirm.lower() != 'yes':
                    print("Operation cancelled.")
                    sys.exit(0)
            delete_files(stale_files, args.dry_run)
        else:
            print("\nNo files to delete.")
    else:
        print_results(stale_files, args.verbose, directory)


if __name__ == "__main__":
    main()
