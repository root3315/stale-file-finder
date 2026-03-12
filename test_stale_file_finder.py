#!/usr/bin/env python3
"""Unit tests for stale_file_finder.py"""

import os
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from stale_file_finder import (
    find_stale_files,
    format_size,
    get_file_mtime,
    is_file_stale,
    matches_extension,
    matches_size_criteria,
    print_results,
)


class TestGetFileMtime:
    def test_existing_file_returns_mtime(self, tmp_path):
        test_file = tmp_path / "test.txt"
        test_file.write_text("content")
        mtime = get_file_mtime(test_file)
        assert isinstance(mtime, datetime)
        assert abs((mtime - datetime.now()).total_seconds()) < 1

    def test_nonexistent_file_returns_now(self, tmp_path):
        nonexistent = tmp_path / "does_not_exist.txt"
        mtime = get_file_mtime(nonexistent)
        assert isinstance(mtime, datetime)
        assert abs((mtime - datetime.now()).total_seconds()) < 1


class TestIsFileStale:
    def test_file_older_than_cutoff_is_stale(self, tmp_path):
        test_file = tmp_path / "old.txt"
        test_file.write_text("content")
        old_time = time.time() - (100 * 24 * 60 * 60)
        os.utime(test_file, (old_time, old_time))
        cutoff = datetime.now() - timedelta(days=50)
        assert is_file_stale(test_file, cutoff) is True

    def test_file_newer_than_cutoff_is_not_stale(self, tmp_path):
        test_file = tmp_path / "new.txt"
        test_file.write_text("content")
        cutoff = datetime.now() - timedelta(days=50)
        assert is_file_stale(test_file, cutoff) is False

    def test_error_returns_false(self, tmp_path):
        nonexistent = tmp_path / "does_not_exist.txt"
        cutoff = datetime.now() - timedelta(days=50)
        assert is_file_stale(nonexistent, cutoff) is False


class TestMatchesExtension:
    def test_no_extensions_filter_returns_true(self, tmp_path):
        test_file = tmp_path / "test.txt"
        assert matches_extension(test_file, []) is True
        assert matches_extension(test_file, None) is True

    def test_matching_extension_returns_true(self, tmp_path):
        test_file = tmp_path / "test.log"
        assert matches_extension(test_file, [".log"]) is True
        assert matches_extension(test_file, [".txt", ".log", ".gz"]) is True

    def test_non_matching_extension_returns_false(self, tmp_path):
        test_file = tmp_path / "test.txt"
        assert matches_extension(test_file, [".log"]) is False

    def test_case_insensitive_matching(self, tmp_path):
        test_file = tmp_path / "test.TXT"
        assert matches_extension(test_file, [".txt"]) is True
        assert matches_extension(test_file, [".TXT"]) is True
        assert matches_extension(test_file, [".Txt"]) is True


class TestMatchesSizeCriteria:
    def test_file_within_size_range(self, tmp_path):
        test_file = tmp_path / "test.txt"
        test_file.write_text("12345")
        assert matches_size_criteria(test_file, 0, 100) is True
        assert matches_size_criteria(test_file, 5, 10) is True

    def test_file_below_min_size(self, tmp_path):
        test_file = tmp_path / "test.txt"
        test_file.write_text("123")
        assert matches_size_criteria(test_file, 100, 1000) is False

    def test_file_above_max_size(self, tmp_path):
        test_file = tmp_path / "test.txt"
        test_file.write_text("x" * 1000)
        assert matches_size_criteria(test_file, 0, 100) is False

    def test_no_max_size(self, tmp_path):
        test_file = tmp_path / "test.txt"
        test_file.write_text("x" * 10000)
        assert matches_size_criteria(test_file, 0, None) is True

    def test_nonexistent_file_returns_false(self, tmp_path):
        nonexistent = tmp_path / "does_not_exist.txt"
        assert matches_size_criteria(nonexistent, 0, 100) is False


class TestFindStaleFiles:
    def test_empty_directory_returns_empty_list(self, tmp_path):
        cutoff = datetime.now() - timedelta(days=30)
        result = find_stale_files(tmp_path, cutoff, [], 0, None)
        assert result == []

    def test_nonexistent_directory_exits(self, tmp_path):
        cutoff = datetime.now() - timedelta(days=30)
        nonexistent = tmp_path / "does_not_exist"
        with patch.object(sys, "exit", side_effect=SystemExit) as mock_exit:
            with patch.object(sys, "stderr") as mock_stderr:
                with pytest.raises(SystemExit):
                    find_stale_files(nonexistent, cutoff, [], 0, None)
                mock_exit.assert_called_once_with(1)

    def test_file_is_not_directory_exits(self, tmp_path):
        test_file = tmp_path / "file.txt"
        test_file.write_text("content")
        cutoff = datetime.now() - timedelta(days=30)
        with patch.object(sys, "exit", side_effect=SystemExit) as mock_exit:
            with pytest.raises(SystemExit):
                find_stale_files(test_file, cutoff, [], 0, None)
            mock_exit.assert_called_once_with(1)

    def test_finds_stale_files(self, tmp_path):
        old_file = tmp_path / "old.txt"
        old_file.write_text("old content")
        old_time = time.time() - (100 * 24 * 60 * 60)
        os.utime(old_file, (old_time, old_time))

        new_file = tmp_path / "new.txt"
        new_file.write_text("new content")

        cutoff = datetime.now() - timedelta(days=50)
        result = find_stale_files(tmp_path, cutoff, [], 0, None)

        assert len(result) == 1
        assert result[0][0] == old_file
        assert isinstance(result[0][1], datetime)
        assert isinstance(result[0][2], int)

    def test_filters_by_extension(self, tmp_path):
        old_log = tmp_path / "old.log"
        old_log.write_text("log")
        old_time = time.time() - (100 * 24 * 60 * 60)
        os.utime(old_log, (old_time, old_time))

        old_txt = tmp_path / "old.txt"
        old_txt.write_text("txt")
        os.utime(old_txt, (old_time, old_time))

        cutoff = datetime.now() - timedelta(days=50)
        result = find_stale_files(tmp_path, cutoff, [".log"], 0, None)

        assert len(result) == 1
        assert result[0][0] == old_log

    def test_filters_by_min_size(self, tmp_path):
        small_file = tmp_path / "small.txt"
        small_file.write_text("tiny")
        old_time = time.time() - (100 * 24 * 60 * 60)
        os.utime(small_file, (old_time, old_time))

        large_file = tmp_path / "large.txt"
        large_file.write_text("x" * 1000)
        os.utime(large_file, (old_time, old_time))

        cutoff = datetime.now() - timedelta(days=50)
        result = find_stale_files(tmp_path, cutoff, [], 500, None)

        assert len(result) == 1
        assert result[0][0] == large_file

    def test_filters_by_max_size(self, tmp_path):
        small_file = tmp_path / "small.txt"
        small_file.write_text("tiny")
        old_time = time.time() - (100 * 24 * 60 * 60)
        os.utime(small_file, (old_time, old_time))

        large_file = tmp_path / "large.txt"
        large_file.write_text("x" * 1000)
        os.utime(large_file, (old_time, old_time))

        cutoff = datetime.now() - timedelta(days=50)
        result = find_stale_files(tmp_path, cutoff, [], 0, 500)

        assert len(result) == 1
        assert result[0][0] == small_file

    def test_skips_hidden_files(self, tmp_path):
        hidden_file = tmp_path / ".hidden"
        hidden_file.write_text("hidden")
        old_time = time.time() - (100 * 24 * 60 * 60)
        os.utime(hidden_file, (old_time, old_time))

        visible_file = tmp_path / "visible.txt"
        visible_file.write_text("visible")
        os.utime(visible_file, (old_time, old_time))

        cutoff = datetime.now() - timedelta(days=50)
        result = find_stale_files(tmp_path, cutoff, [], 0, None)

        assert len(result) == 1
        assert result[0][0] == visible_file

    def test_skips_hidden_directories(self, tmp_path):
        hidden_dir = tmp_path / ".hidden_dir"
        hidden_dir.mkdir()
        hidden_file = hidden_dir / "file.txt"
        hidden_file.write_text("hidden")
        old_time = time.time() - (100 * 24 * 60 * 60)
        os.utime(hidden_file, (old_time, old_time))

        visible_dir = tmp_path / "visible_dir"
        visible_dir.mkdir()
        visible_file = visible_dir / "file.txt"
        visible_file.write_text("visible")
        os.utime(visible_file, (old_time, old_time))

        cutoff = datetime.now() - timedelta(days=50)
        result = find_stale_files(tmp_path, cutoff, [], 0, None)

        assert len(result) == 1
        assert result[0][0] == visible_file

    def test_searches_subdirectories(self, tmp_path):
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        old_file = subdir / "old.txt"
        old_file.write_text("old")
        old_time = time.time() - (100 * 24 * 60 * 60)
        os.utime(old_file, (old_time, old_time))

        cutoff = datetime.now() - timedelta(days=50)
        result = find_stale_files(tmp_path, cutoff, [], 0, None)

        assert len(result) == 1
        assert result[0][0] == old_file


class TestFormatSize:
    def test_bytes(self):
        assert format_size(500) == "500.0 B"
        assert format_size(0) == "0.0 B"

    def test_kilobytes(self):
        assert format_size(1024) == "1.0 KB"
        assert format_size(2048) == "2.0 KB"
        assert format_size(1536) == "1.5 KB"

    def test_megabytes(self):
        assert format_size(1024 * 1024) == "1.0 MB"
        assert format_size(2 * 1024 * 1024) == "2.0 MB"

    def test_gigabytes(self):
        assert format_size(1024 * 1024 * 1024) == "1.0 GB"
        assert format_size(2 * 1024 * 1024 * 1024) == "2.0 GB"

    def test_terabytes(self):
        large_size = 1024 * 1024 * 1024 * 1024
        assert format_size(large_size) == "1.0 TB"


class TestPrintResults:
    def test_empty_list_shows_no_files(self, tmp_path, capsys):
        print_results([], False, tmp_path)
        captured = capsys.readouterr()
        assert "No stale files found." in captured.out

    def test_single_file_output(self, tmp_path, capsys):
        test_file = tmp_path / "test.txt"
        mtime = datetime.now() - timedelta(days=100)
        stale_files = [(test_file, mtime, 1024)]
        print_results(stale_files, False, tmp_path)
        captured = capsys.readouterr()
        assert "Found 1 stale file(s)" in captured.out
        assert "test.txt" in captured.out

    def test_verbose_output_shows_size(self, tmp_path, capsys):
        test_file = tmp_path / "test.txt"
        mtime = datetime.now() - timedelta(days=100)
        stale_files = [(test_file, mtime, 2048)]
        print_results(stale_files, True, tmp_path)
        captured = capsys.readouterr()
        assert "Size:" in captured.out
        assert "2.0 KB" in captured.out

    def test_multiple_files_sorted_by_date(self, tmp_path, capsys):
        mtime1 = datetime.now() - timedelta(days=100)
        mtime2 = datetime.now() - timedelta(days=50)
        file1 = tmp_path / "older.txt"
        file2 = tmp_path / "newer.txt"
        stale_files = [(file1, mtime1, 100), (file2, mtime2, 200)]
        print_results(stale_files, False, tmp_path)
        captured = capsys.readouterr()
        assert "Found 2 stale file(s)" in captured.out
        older_pos = captured.out.find("older.txt")
        newer_pos = captured.out.find("newer.txt")
        assert older_pos < newer_pos

    def test_shows_total_size(self, tmp_path, capsys):
        mtime = datetime.now() - timedelta(days=100)
        stale_files = [(tmp_path / "a.txt", mtime, 1024), (tmp_path / "b.txt", mtime, 1024)]
        print_results(stale_files, False, tmp_path)
        captured = capsys.readouterr()
        assert "Total size:" in captured.out
        assert "2.0 KB" in captured.out
