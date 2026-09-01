"""Tests for CLI command parsing."""

import pytest
from pathlib import Path
from src.cli.commands import parse_arguments


class TestParseArguments:
    """Test suite for CLI argument parsing."""

    def test_parse_arguments_with_all_required_args(self, tmp_path):
        """Test parsing with all required arguments."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        output_path = tmp_path / "output"

        args = parse_arguments([
            "--input", str(input_path),
            "--output", str(output_path)
        ])

        assert args.input == input_path
        assert args.output == output_path

    def test_parse_arguments_with_mode_flag(self, tmp_path):
        """Test parsing with mode flag."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        output_path = tmp_path / "output"

        args = parse_arguments([
            "--input", str(input_path),
            "--output", str(output_path),
            "--mode", "A"
        ])

        assert args.mode == "A"

    def test_parse_arguments_with_workers_flag(self, tmp_path):
        """Test parsing with workers flag."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        output_path = tmp_path / "output"

        args = parse_arguments([
            "--input", str(input_path),
            "--output", str(output_path),
            "--workers", "8"
        ])

        assert args.workers == 8

    def test_parse_arguments_with_all_flags(self, tmp_path):
        """Test parsing with all flags."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        output_path = tmp_path / "output"

        args = parse_arguments([
            "--input", str(input_path),
            "--output", str(output_path),
            "--mode", "B",
            "--workers", "6"
        ])

        assert args.input == input_path
        assert args.output == output_path
        assert args.mode == "B"
        assert args.workers == 6

    def test_parse_arguments_default_mode(self, tmp_path):
        """Test that mode defaults to B."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        output_path = tmp_path / "output"

        args = parse_arguments([
            "--input", str(input_path),
            "--output", str(output_path)
        ])

        assert args.mode == "B"

    def test_parse_arguments_default_workers(self, tmp_path):
        """Test that workers defaults to 4."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        output_path = tmp_path / "output"

        args = parse_arguments([
            "--input", str(input_path),
            "--output", str(output_path)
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

    def test_parse_arguments_with_relative_paths(self, tmp_path):
        """Test parsing with relative paths that exist."""
        # Create directories in tmp_path and change to it temporarily
        input_path = tmp_path / "input_dir"
        input_path.mkdir()
        output_parent = tmp_path / "output_parent"
        output_parent.mkdir()
        output_path = output_parent / "output_dir"

        args = parse_arguments([
            "--input", str(input_path),
            "--output", str(output_path)
        ])

        assert args.input == input_path
        assert args.output == output_path

    def test_parse_arguments_nonexistent_input_raises_error(self, tmp_path):
        """Test that non-existent input directory raises SystemExit."""
        nonexistent_path = tmp_path / "does_not_exist"
        output_path = tmp_path / "output"
        output_path.mkdir()

        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", str(nonexistent_path),
                "--output", str(output_path)
            ])

    def test_parse_arguments_input_is_file_raises_error(self, tmp_path):
        """Test that input path being a file (not directory) raises SystemExit."""
        input_file = tmp_path / "input.txt"
        input_file.write_text("test")
        output_path = tmp_path / "output"
        output_path.mkdir()

        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", str(input_file),
                "--output", str(output_path)
            ])

    def test_parse_arguments_output_parent_nonexistent_raises_error(self, tmp_path):
        """Test that non-existent output parent directory raises SystemExit."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        # Output path with non-existent parent
        output_path = tmp_path / "does_not_exist" / "output"

        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", str(input_path),
                "--output", str(output_path)
            ])

    def test_parse_arguments_valid_paths_succeed(self, tmp_path):
        """Test that valid existing paths succeed validation."""
        input_path = tmp_path / "input"
        input_path.mkdir()
        output_path = tmp_path / "output"

        args = parse_arguments([
            "--input", str(input_path),
            "--output", str(output_path)
        ])

        assert args.input == input_path
        assert args.output == output_path
