# Video Frame Extractor

视频帧提取工具，用于将VLA推理团队提供的H.264视频文件按原始帧率分解为PNG图像，供仿真团队使用。

A professional frame extraction tool for converting H.264 video files into PNG images at native frame rate for robot learning datasets.

## Features

- **Automatic Frame Rate Detection**: Extracts all frames at the video's native frame rate
- **Multi-Camera Support**: Processes four cameras in parallel (cam_high, cam_high_right, cam_left_wrist, cam_right_wrist)
- **Timestamp-Based Sorting**: Automatically sorts episodes by session timestamp
- **Image Processing**: Resizes frames to 224×224 using bilinear interpolation (consistent with VLA training preprocessing)
- **Frame Count Validation**: Validates frame counts across cameras, warns on inconsistencies, and uses minimum frame count
- **Flexible Output Modes**:
  - **Mode A**: Separate directories per episode
  - **Mode B**: Shared camera directories across episodes
- **Parallel Processing**: Multi-worker support for large-scale datasets
- **Comprehensive Logging**: Detailed file logs with real-time progress display

## Requirements

- Python 3.8+
- FFmpeg (must be installed and accessible in system PATH)
- Pillow (PIL)
- Pydantic

## Installation

### 1. Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**
Download FFmpeg from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH.

### 2. Install Python Dependencies

```bash
# Activate virtual environment (recommended)
source ../venv/bin/activate  # Linux/Mac
# or
../venv/Scripts/activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

## Quick Start (一键启动)

### For Non-Technical Users

**Windows:**
1. Put upstream data in `data/upstream_output/YYYYMMDD/`
2. Double-click `run.bat`
3. Results will be in `data/outputs/run_timestamp/`

**Linux/Mac:**
```bash
chmod +x run.sh
./run.sh
```

See [USER_GUIDE.md](USER_GUIDE.md) for detailed instructions.

---

## Usage

### Option 1: Quick Start (Recommended for most users)

Use the one-click script that handles data conversion automatically:

```bash
# Windows
run.bat

# Linux/Mac
./run.sh
```

### Option 2: Manual Workflow

If you have upstream data format from VLA team:

```bash
# Step 1: Convert upstream directory structure to standard format
python scripts/convert_upstream_structure.py data/upstream_output/20260824 data/inputs

# Step 2: Extract frames
python -m src --input data/inputs --output data/outputs --mode B --workers 4
```

### Option 3: Direct Processing (for standard format data)

If your data is already in standard format:

```bash
# Run with Python module syntax
python -m src --input data/inputs --output data/outputs

# Or run directly
python -m src.cli.commands --input data/inputs --output data/outputs
```

### Command Line Arguments

```bash
python -m src \
  --input <input_directory> \
  --output <output_directory> \
  --mode <A|B> \
  --workers <num_workers>
```

**Arguments:**

- `--input` (required): Input directory containing episode folders with video files
- `--output` (required): Output directory for extracted frames
- `--mode` (optional): Output mode - `A` for separate directories, `B` for shared directories (default: `B`)
- `--workers` (optional): Number of parallel workers (default: `4`)

### Examples

**Extract frames with default settings (Mode B, 4 workers):**
```bash
python -m src --input data/inputs --output data/outputs
```

**Extract frames with Mode A and 8 workers:**
```bash
python -m src --input data/inputs --output data/outputs --mode A --workers 8
```

**Process specific dataset:**
```bash
python -m src \
  --input /path/to/robot/videos \
  --output /path/to/processed/frames \
  --mode B \
  --workers 16
```

## Data Format Conversion

### Upstream Data Format (from VLA team)

If you receive data from the VLA team, it typically follows this structure:

```
upstream_output/
  YYYYMMDD/
    robot_id/
      orientation/
        status/
          trial_XX/
            session_YYYYMMDD_HHMMSS/
              vla_runs/
                vla_run_YYYYMMDD_HHMMSS/
                  videos/
                    cam_high.mp4
                    cam_high_right.mp4
                    cam_left_wrist.mp4
                    cam_right_wrist.mp4
```

**Use the conversion script to transform it:**

```bash
# Copy mode (safe, uses disk space)
python scripts/convert_upstream_structure.py data/upstream_output/20260824 data/inputs

# Symlink mode (saves disk space, requires permissions)
python scripts/convert_upstream_structure.py data/upstream_output/20260824 data/inputs --symlink
```

The script will:
- Find all complete sessions (with all 4 camera videos)
- Sort episodes by timestamp
- Assign sequential episode IDs (0, 1, 2, ...)
- Convert to standard format

---

## Input Directory Structure (Standard Format)

The tool expects input data in this standard structure:

```
inputs/
  episode_000/
    session_20260901_120000/
      cam_high.mp4
      cam_high_right.mp4
      cam_left_wrist.mp4
      cam_right_wrist.mp4
  episode_001/
    session_20260901_130000/
      cam_high.mp4
      cam_high_right.mp4
      cam_left_wrist.mp4
      cam_right_wrist.mp4
  ...
```

**Requirements:**
- Episode directories named `episode_XXX` (e.g., `episode_000`, `episode_001`)
- Session directories named `session_YYYYMMDD_HHMMSS` (e.g., `session_20260901_120000`)
- All four camera video files must be present in each session directory
- Video files must be named exactly: `cam_high.mp4`, `cam_high_right.mp4`, `cam_left_wrist.mp4`, `cam_right_wrist.mp4`

## Output Directory Structure

### Mode A: Separate Directories

Each episode has its own directory structure:

```
outputs/
  episode_000/
    observation.images.cam_high/
      frame_000000.png
      frame_000001.png
      ...
    observation.images.cam_high_right/
      frame_000000.png
      ...
    observation.images.cam_left_wrist/
    observation.images.cam_right_wrist/
  episode_001/
    observation.images.cam_high/
    ...
```

### Mode B: Shared Directories (Recommended)

All episodes share camera directories:

```
outputs/
  observation.images.cam_high/
    episode_000_frame_000000.png
    episode_000_frame_000001.png
    episode_001_frame_000000.png
    episode_001_frame_000001.png
    ...
  observation.images.cam_high_right/
    episode_000_frame_000000.png
    ...
  observation.images.cam_left_wrist/
  observation.images.cam_right_wrist/
```

**Naming Convention:**
- Mode A: `frame_NNNNNN.png` (6-digit frame number)
- Mode B: `episode_NNN_frame_NNNNNN.png` (3-digit episode, 6-digit frame)

## Processing Details

### Episode Processing Pipeline

1. **Discovery**: Scan input directory for episode folders
2. **Parsing**: Extract session timestamps from directory names
3. **Sorting**: Sort episodes by session timestamp (earliest to latest)
4. **ID Assignment**: Reassign sequential episode IDs (0, 1, 2, ...)
5. **Validation**: Check that all four camera videos exist
6. **Analysis**: Probe video metadata (resolution, FPS, frame count)
7. **Frame Count Validation**: Verify frame counts across cameras
8. **Extraction**: Extract frames from each camera video at native FPS
9. **Resizing**: Resize frames to 224×224 using bilinear interpolation
10. **Output**: Save processed frames to output directory

### Frame Count Validation

The system validates that all four cameras have consistent frame counts:

- **Equal Frame Counts**: Processing proceeds normally
- **Minor Differences (≤5%)**: Warning logged, processes minimum frame count
- **Major Differences (>5%)**: Warning logged, processes minimum frame count
- **Critical Issues**: Episode marked as failed if validation errors occur

### Image Processing

All frames are resized to 224×224 pixels using bilinear interpolation to match VLA training preprocessing requirements. This ensures consistency with the model training data.

## Logging

The system provides comprehensive logging:

### Console Output
- Real-time progress information
- Episode processing status
- Warning and error messages
- Summary statistics

### Log Files
- Location: `logs/extract_YYYYMMDD_HHMMSS.log`
- Content: Detailed processing logs for each episode
- Includes: timestamps, episode IDs, frame counts, processing times, errors, warnings

**Example Log Output:**
```
2026-09-01 12:00:00,123 INFO Starting video frame extraction pipeline
2026-09-01 12:00:00,124 INFO Input directory: data/inputs
2026-09-01 12:00:00,125 INFO Output directory: data/outputs
2026-09-01 12:00:00,126 INFO Output mode: B
2026-09-01 12:00:00,127 INFO Workers: 4
2026-09-01 12:00:15,456 INFO Episode 0: SUCCESS - 400 frames in 15.33s
2026-09-01 12:00:30,789 INFO Episode 1: SUCCESS - 400 frames in 15.33s
2026-09-01 12:00:30,790 INFO Processing complete: 2/2 episodes succeeded
2026-09-01 12:00:30,791 INFO Total frames extracted: 800
```

## Configuration

Configuration is managed through environment variables or the `Settings` class in `src/config/settings.py`.

### Available Settings

```python
# Camera names (must match video file names)
CAMERA_NAMES = ("cam_high", "cam_high_right", "cam_left_wrist", "cam_right_wrist")

# Target image size (width, height)
TARGET_SIZE = (224, 224)

# Maximum workers for parallel processing
MAX_WORKERS = 8

# FFmpeg paths (optional, uses system PATH by default)
FFMPEG_PATH = None
FFPROBE_PATH = None

# Logging configuration
LOG_LEVEL = "INFO"
LOG_DIR = "logs"
```

### Environment Variables

You can override settings using environment variables:

```bash
export TARGET_SIZE="256,256"
export LOG_LEVEL="DEBUG"
export FFMPEG_PATH="/usr/local/bin/ffmpeg"
```

## Error Handling

The system handles errors gracefully:

- **Missing Camera Files**: Episodes with missing cameras are skipped
- **FFmpeg Errors**: Logged with details, episode marked as failed
- **Frame Count Mismatches**: Warnings logged, processing continues with minimum frame count
- **File System Errors**: Detailed error messages with file paths
- **Unexpected Errors**: Caught and logged, processing continues with other episodes

**Exit Codes:**
- `0`: All episodes processed successfully
- `1`: One or more episodes failed

## Development

### Project Structure

```
video_frame_extractor/
  run.bat                    # One-click launcher (Windows)
  run.sh                     # One-click launcher (Linux/Mac)
  USER_GUIDE.md              # User guide for non-technical users
  scripts/
    convert_upstream_structure.py  # Upstream data converter
  src/
    cli/              # Command-line interface
    config/           # Configuration management
    core/             # Domain models and exceptions
    infrastructure/   # FFmpeg wrapper, logging
    repositories/     # File system operations
    services/         # Business logic services
  tests/
    test_cli/         # CLI tests
    test_config/      # Configuration tests
    test_core/        # Domain model tests
    test_infrastructure/  # Infrastructure tests
    test_repositories/    # Repository tests
    test_services/    # Service tests
    test_integration.py   # Integration tests
    test_main.py      # Main entry point tests
  docs/
    DESIGN.md         # Architecture documentation
  logs/               # Log files
  data/
    upstream_output/  # Upstream data from VLA team (not in repo)
    inputs/           # Converted standard format (temporary)
    outputs/          # Final extracted frames
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_integration.py

# Run specific test
pytest tests/test_integration.py::TestEndToEndPipelineIntegration::test_full_pipeline_mode_b_success
```

### Code Quality

```bash
# Type checking
mypy src/

# Code formatting
black src/ tests/

# Linting
flake8 src/ tests/
```

## Typical Workflow

### For Production Use

```bash
# 1. Download data from cloud to upstream_output
# (data downloaded to: data/upstream_output/20260824/)

# 2. Run one-click script
./run.bat  # Windows
# or
./run.sh   # Linux/Mac

# 3. Script will:
#    - Convert directory structure
#    - Extract frames
#    - Ask if you want to clean up temporary files
#    - Output to: data/outputs/run_TIMESTAMP/

# 4. Upload results to cloud or share with simulation team
```

### For Development/Debugging

```bash
# Convert data manually
python scripts/convert_upstream_structure.py data/upstream_output/20260824 data/inputs

# Extract with custom parameters
python -m src --input data/inputs --output data/outputs --mode A --workers 8

# Check logs
cat logs/video_frame_extractor_*.log

# Keep temporary files for debugging (don't clean up)
```

---

## Troubleshooting

### Upstream Data Not Found

**Error:** `未找到上游数据` or `No upstream data found`

**Solution:**
- Ensure data is placed in `data/upstream_output/YYYYMMDD/`
- Check that the date directory exists
- Verify the data structure matches the expected format

### FFmpeg Not Found

**Error:** `FFmpeg not found in system PATH`

**Solution:**
- Install FFmpeg: `sudo apt install ffmpeg` (Ubuntu) or `brew install ffmpeg` (macOS)
- Or set `FFMPEG_PATH` environment variable to FFmpeg binary location

### Permission Errors

**Error:** `Permission denied when writing to output directory`

**Solution:**
- Check output directory permissions
- Ensure the user has write access to the output directory
- Try running with appropriate permissions

### Out of Memory

**Error:** System runs out of memory during processing

**Solution:**
- Reduce `--workers` parameter
- Process episodes in smaller batches
- Ensure sufficient disk space for temporary files

### Frame Count Mismatches

**Warning:** `Frame count mismatch detected between cameras`

**Explanation:**
- This is a warning, not an error
- The system will use the minimum frame count across all cameras
- Indicates potential issues with video recording

## Performance

### Benchmarks

Typical performance on standard hardware:

- **Processing Speed**: ~30-50 frames/second per camera
- **Memory Usage**: ~500MB per worker
- **Disk I/O**: Dependent on storage speed

### Optimization Tips

1. **Increase Workers**: Use more workers for parallel processing (up to CPU core count)
2. **SSD Storage**: Use SSD for input/output directories
3. **Batch Size**: Process episodes in batches if dealing with very large datasets
4. **Target Size**: Consider if 224×224 is necessary; smaller sizes process faster

## Architecture

For detailed architecture documentation, see [docs/DESIGN.md](docs/DESIGN.md).

The system follows a layered architecture:
- **CLI Layer**: Command-line interface and argument parsing
- **Service Layer**: Business logic and workflow coordination
- **Domain Layer**: Core models and business rules
- **Infrastructure Layer**: External tool integration (FFmpeg, file system)

## License

[Your license information here]

## Contributing

[Your contribution guidelines here]

## Support

For issues, questions, or contributions, please contact the VLA team or open an issue in the project repository.
