"""CLI commands and argument parsing."""

import argparse
from pathlib import Path
from typing import List, Optional


def parse_arguments(args: Optional[List[str]] = None) -> argparse.Namespace:
    """
    Parse command line arguments for video frame extractor.

    Args:
        args: List of command line arguments. If None, uses sys.argv.

    Returns:
        argparse.Namespace: Parsed arguments with input, output, mode, and workers.

    Raises:
        SystemExit: If required arguments are missing or validation fails.
    """
    parser = argparse.ArgumentParser(
        description="Extract frames from video files for robot learning datasets.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract frames with default settings (mode B, 4 workers)
  python -m src.cli.commands --input data/inputs --output data/outputs

  # Extract frames with separate output mode and 8 workers
  python -m src.cli.commands --input data/inputs --output data/outputs --mode A --workers 8
        """
    )

    # Required arguments
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Input directory containing episode folders with video files"
    )

    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output directory for extracted frames"
    )

    # Optional arguments
    parser.add_argument(
        "--mode",
        type=str,
        default="B",
        choices=["A", "B"],
        help="Output mode: A (separate directories per camera) or B (shared directory). Default: B"
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of parallel workers for processing. Default: 4"
    )

    # Parse arguments
    parsed_args = parser.parse_args(args)

    # Validate workers is positive
    if parsed_args.workers <= 0:
        parser.error("--workers must be a positive integer (> 0)")

    # Validate input path exists and is a directory
    if not parsed_args.input.exists():
        parser.error(f"--input directory does not exist: {parsed_args.input}")
    if not parsed_args.input.is_dir():
        parser.error(f"--input must be a directory, not a file: {parsed_args.input}")

    # Validate output parent directory exists or is creatable
    output_parent = parsed_args.output.parent
    if not output_parent.exists():
        parser.error(f"--output parent directory does not exist: {output_parent}")

    return parsed_args
