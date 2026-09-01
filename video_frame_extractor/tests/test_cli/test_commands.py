"""Tests for CLI command parsing."""

import pytest
from pathlib import Path
from src.cli.commands import parse_arguments


class TestParseArguments:
    """Test suite for CLI argument parsing."""

    def test_parse_arguments_with_all_required_args(self):
        """Test parsing with all required arguments."""
        args = parse_arguments([
            "--input", "/path/to/input",
            "--output", "/path/to/output"
        ])

        assert args.input == Path("/path/to/input")
        assert args.output == Path("/path/to/output")

    def test_parse_arguments_with_mode_flag(self):
        """Test parsing with mode flag."""
        args = parse_arguments([
            "--input", "/path/to/input",
            "--output", "/path/to/output",
            "--mode", "A"
        ])

        assert args.mode == "A"

    def test_parse_arguments_with_workers_flag(self):
        """Test parsing with workers flag."""
        args = parse_arguments([
            "--input", "/path/to/input",
            "--output", "/path/to/output",
            "--workers", "8"
        ])

        assert args.workers == 8

    def test_parse_arguments_with_all_flags(self):
        """Test parsing with all flags."""
        args = parse_arguments([
            "--input", "/path/to/input",
            "--output", "/path/to/output",
            "--mode", "B",
            "--workers", "6"
        ])

        assert args.input == Path("/path/to/input")
        assert args.output == Path("/path/to/output")
        assert args.mode == "B"
        assert args.workers == 6

    def test_parse_arguments_default_mode(self):
        """Test that mode defaults to B."""
        args = parse_arguments([
            "--input", "/path/to/input",
            "--output", "/path/to/output"
        ])

        assert args.mode == "B"

    def test_parse_arguments_default_workers(self):
        """Test that workers defaults to 4."""
        args = parse_arguments([
            "--input", "/path/to/input",
            "--output", "/path/to/output"
        ])

        assert args.workers == 4

    def test_parse_arguments_missing_input_raises_error(self):
        """Test that missing input raises SystemExit."""
        with pytest.raises(SystemExit):
            parse_arguments(["--output", "/path/to/output"])

    def test_parse_arguments_missing_output_raises_error(self):
        """Test that missing output raises SystemExit."""
        with pytest.raises(SystemExit):
            parse_arguments(["--input", "/path/to/input"])

    def test_parse_arguments_invalid_mode_raises_error(self):
        """Test that invalid mode raises SystemExit."""
        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", "/path/to/input",
                "--output", "/path/to/output",
                "--mode", "C"
            ])

    def test_parse_arguments_negative_workers_raises_error(self):
        """Test that negative workers raises SystemExit."""
        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", "/path/to/input",
                "--output", "/path/to/output",
                "--workers", "-1"
            ])

    def test_parse_arguments_zero_workers_raises_error(self):
        """Test that zero workers raises SystemExit."""
        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", "/path/to/input",
                "--output", "/path/to/output",
                "--workers", "0"
            ])

    def test_parse_arguments_with_relative_paths(self):
        """Test parsing with relative paths."""
        args = parse_arguments([
            "--input", "input_dir",
            "--output", "output_dir"
        ])

        assert args.input == Path("input_dir")
        assert args.output == Path("output_dir")
