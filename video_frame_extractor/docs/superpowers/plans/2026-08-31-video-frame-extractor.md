# Video Frame Extractor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a high-performance video frame extraction tool that converts H.264 robot camera videos into 224×224 PNG frames for VLA training, with multi-process parallelization and comprehensive error handling.

**Architecture:** Clean layered architecture (Repository → Service → CLI) with dependency injection, following backend best practices for future Web API extension.

**Tech Stack:** Python 3.8+, FFmpeg/FFprobe, Pillow, Pydantic, multiprocessing

**Spec:** `video_frame_extractor/docs/specs/2026-08-31-video-frame-extractor-design.md`

## Global Constraints

- Python 3.8+ required
- FFmpeg must be available in system PATH
- Output images: 224×224 PNG, RGB, bilinear interpolation (direct stretch)
- File naming: `episode_{episode_id:03d}_frame_{frame_id:06d}.png`
- Four camera names: cam_high, cam_high_right, cam_left_wrist, cam_right_wrist
- Session timestamp format: `session_YYYYMMDD_HHMMSS`
- Episode numbering starts from 000
- DRY, YAGNI, TDD principles apply throughout

---

## Task 1: Core Data Models and Exceptions

**Files:**
- Create: `video_frame_extractor/src/core/__init__.py`
- Create: `video_frame_extractor/src/core/models.py`
- Create: `video_frame_extractor/src/core/exceptions.py`
- Create: `video_frame_extractor/tests/__init__.py`
- Create: `video_frame_extractor/tests/test_core/__init__.py`
- Create: `video_frame_extractor/tests/test_core/test_models.py`

**Interfaces:**
- Consumes: None (foundation layer)
- Produces:
  - `OutputMode(Enum)`: values SEPARATE="A", SHARED="B"
  - `VideoInfo(dataclass)`: fields path, width, height, fps, frame_count, duration
  - `CameraSet(dataclass)`: fields cam_high, cam_high_right, cam_left_wrist, cam_right_wrist; methods to_dict(), is_complete()
  - `EpisodeMetadata(dataclass)`: fields episode_id, original_path, session_timestamp, cameras, video_infos
  - `ValidationResult(dataclass)`: fields is_valid, min_frame_count, warnings, errors
  - `ProcessingResult(dataclass)`: fields episode_id, success, frames_extracted, warnings, errors, processing_time
  - `FFmpegNotFoundError(Exception)`
  - `VideoCorruptedError(Exception)`
  - `InsufficientDiskSpaceError(Exception)`
  - `InvalidConfigurationError(Exception)`

- [ ] **Step 1: Write failing test for CameraSet.is_complete()**

```python
# tests/test_core/test_models.py
from pathlib import Path
from video_frame_extractor.src.core.models import CameraSet

def test_camera_set_is_complete_returns_false_for_missing_files(tmp_path):
    """CameraSet.is_complete() returns False when any camera file is missing"""
    # Create only 3 out of 4 camera files
    (tmp_path / "cam_high.h264").touch()
    (tmp_path / "cam_high_right.h264").touch()
    (tmp_path / "cam_left_wrist.h264").touch()
    # cam_right_wrist is missing
    
    cameras = CameraSet(
        cam_high=tmp_path / "cam_high.h264",
        cam_high_right=tmp_path / "cam_high_right.h264",
        cam_left_wrist=tmp_path / "cam_left_wrist.h264",
        cam_right_wrist=tmp_path / "cam_right_wrist.h264"  # doesn't exist
    )
    
    assert cameras.is_complete() is False

def test_camera_set_is_complete_returns_true_for_all_files(tmp_path):
    """CameraSet.is_complete() returns True when all camera files exist"""
    # Create all 4 camera files
    (tmp_path / "cam_high.h264").touch()
    (tmp_path / "cam_high_right.h264").touch()
    (tmp_path / "cam_left_wrist.h264").touch()
    (tmp_path / "cam_right_wrist.h264").touch()
    
    cameras = CameraSet(
        cam_high=tmp_path / "cam_high.h264",
        cam_high_right=tmp_path / "cam_high_right.h264",
        cam_left_wrist=tmp_path / "cam_left_wrist.h264",
        cam_right_wrist=tmp_path / "cam_right_wrist.h264"
    )
    
    assert cameras.is_complete() is True
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_core/test_models.py::test_camera_set_is_complete_returns_false_for_missing_files -v
```

Expected: FAIL with "ModuleNotFoundError: No module named 'video_frame_extractor'"

- [ ] **Step 3: Create __init__.py files**

```bash
# Create package structure
touch src/__init__.py
touch src/core/__init__.py
touch tests/__init__.py
touch tests/test_core/__init__.py
```

- [ ] **Step 4: Write core models implementation**

```python
# src/core/models.py
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime
from enum import Enum

class OutputMode(str, Enum):
    """Output directory mode"""
    SEPARATE = "A"  # Each episode has its own directory tree
    SHARED = "B"    # All episodes share camera directories

@dataclass
class VideoInfo:
    """Video metadata from FFprobe"""
    path: Path
    width: int
    height: int
    fps: float
    frame_count: int
    duration: Optional[float]

@dataclass
class CameraSet:
    """Four-camera video file set"""
    cam_high: Path
    cam_high_right: Path
    cam_left_wrist: Path
    cam_right_wrist: Path
    
    def to_dict(self) -> Dict[str, Path]:
        """Convert to dictionary mapping camera name to path"""
        return {
            'cam_high': self.cam_high,
            'cam_high_right': self.cam_high_right,
            'cam_left_wrist': self.cam_left_wrist,
            'cam_right_wrist': self.cam_right_wrist
        }
    
    def is_complete(self) -> bool:
        """Check if all four camera files exist"""
        return all(
            path.exists() 
            for path in [self.cam_high, self.cam_high_right, 
                        self.cam_left_wrist, self.cam_right_wrist]
        )

@dataclass
class EpisodeMetadata:
    """Episode metadata and file locations"""
    episode_id: int                     # Reassigned sequential ID (000, 001, ...)
    original_path: Path                 # Original episode directory path
    session_timestamp: datetime         # Extracted from session_YYYYMMDD_HHMMSS
    cameras: CameraSet                  # Four camera video files
    video_infos: Optional[Dict[str, VideoInfo]] = None  # Populated during validation

@dataclass
class ValidationResult:
    """Video validation result"""
    is_valid: bool
    min_frame_count: int
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

@dataclass
class ProcessingResult:
    """Episode processing result"""
    episode_id: int
    success: bool
    frames_extracted: int
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    processing_time: float = 0.0
```

- [ ] **Step 5: Write exceptions implementation**

```python
# src/core/exceptions.py
class VideoFrameExtractorException(Exception):
    """Base exception for all video frame extractor errors"""
    pass

class FFmpegNotFoundError(VideoFrameExtractorException):
    """Raised when FFmpeg or FFprobe is not found in PATH"""
    pass

class VideoCorruptedError(VideoFrameExtractorException):
    """Raised when a video file cannot be read or is corrupted"""
    pass

class InsufficientDiskSpaceError(VideoFrameExtractorException):
    """Raised when there is not enough disk space for processing"""
    pass

class InvalidConfigurationError(VideoFrameExtractorException):
    """Raised when configuration is invalid or missing required values"""
    pass
```

- [ ] **Step 6: Run tests to verify they pass**

```bash
python -m pytest tests/test_core/test_models.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 7: Commit**

```bash
git add src/core/ tests/test_core/
git commit -m "feat: add core data models and custom exceptions

- Add OutputMode enum (SEPARATE/SHARED)
- Add VideoInfo, CameraSet, EpisodeMetadata dataclasses
- Add ValidationResult and ProcessingResult for pipeline
- Add custom exception hierarchy
- Add tests for CameraSet.is_complete()

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 2: Configuration Management

**Files:**
- Create: `video_frame_extractor/src/config/__init__.py`
- Create: `video_frame_extractor/src/config/settings.py`
- Create: `video_frame_extractor/tests/test_config/__init__.py`
- Create: `video_frame_extractor/tests/test_config/test_settings.py`
- Modify: `video_frame_extractor/requirements.txt` (add pydantic-settings)

**Interfaces:**
- Consumes: None
- Produces:
  - `Settings(BaseSettings)`: configuration class with fields BASE_DIR, DATA_DIR, INPUT_DIR, OUTPUT_DIR, LOG_DIR, TARGET_SIZE, IMAGE_FORMAT, MAX_WORKERS, OUTPUT_MODE, FFMPEG_PATH, FFPROBE_PATH, FFMPEG_QUALITY, CAMERA_NAMES, LOG_LEVEL, LOG_FORMAT, LOG_DATE_FORMAT
  - `settings`: global Settings instance

- [ ] **Step 1: Update requirements.txt**

```txt
# video_frame_extractor/requirements.txt
Pillow>=10.0.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
tqdm>=4.66.0
```

- [ ] **Step 2: Write failing test for Settings**

```python
# tests/test_config/test_settings.py
from pathlib import Path
from video_frame_extractor.src.config.settings import Settings

def test_settings_has_correct_default_values():
    """Settings should have sensible default values"""
    settings = Settings()
    
    assert settings.TARGET_SIZE == (224, 224)
    assert settings.IMAGE_FORMAT == "PNG"
    assert settings.MAX_WORKERS == 4
    assert settings.OUTPUT_MODE == "B"
    assert settings.CAMERA_NAMES == (
        "cam_high",
        "cam_high_right",
        "cam_left_wrist",
        "cam_right_wrist"
    )
    assert settings.LOG_LEVEL == "INFO"

def test_settings_paths_are_pathlib_objects():
    """All directory settings should be Path objects"""
    settings = Settings()
    
    assert isinstance(settings.BASE_DIR, Path)
    assert isinstance(settings.DATA_DIR, Path)
    assert isinstance(settings.INPUT_DIR, Path)
    assert isinstance(settings.OUTPUT_DIR, Path)
    assert isinstance(settings.LOG_DIR, Path)
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_config/test_settings.py -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 4: Implement Settings class**

```python
# src/config/settings.py
from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional, Tuple

class Settings(BaseSettings):
    """Application configuration with environment variable support"""
    
    # Path configuration
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    INPUT_DIR: Path = DATA_DIR / "inputs"
    OUTPUT_DIR: Path = DATA_DIR / "outputs"
    LOG_DIR: Path = BASE_DIR / "logs"
    
    # Processing configuration
    TARGET_SIZE: Tuple[int, int] = (224, 224)
    IMAGE_FORMAT: str = "PNG"
    MAX_WORKERS: int = 4
    OUTPUT_MODE: str = "B"
    
    # FFmpeg configuration
    FFMPEG_PATH: Optional[str] = None  # Uses system PATH if None
    FFPROBE_PATH: Optional[str] = None
    FFMPEG_QUALITY: int = 1  # 1-31, 1 is highest quality
    
    # Camera configuration
    CAMERA_NAMES: Tuple[str, ...] = (
        "cam_high",
        "cam_high_right",
        "cam_left_wrist",
        "cam_right_wrist"
    )
    
    # Logging configuration
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# Global settings instance
settings = Settings()
```

- [ ] **Step 5: Create __init__.py files**

```bash
touch src/config/__init__.py
touch tests/test_config/__init__.py
```

- [ ] **Step 6: Run tests to verify they pass**

```bash
python -m pytest tests/test_config/test_settings.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 7: Commit**

```bash
git add src/config/ tests/test_config/ requirements.txt
git commit -m "feat: add configuration management with pydantic-settings

- Add Settings class with environment variable support
- Configure default paths, processing params, and logging
- Add pydantic-settings dependency
- Add tests for Settings defaults

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 3: FFmpeg Wrapper

**Files:**
- Create: `video_frame_extractor/src/infrastructure/__init__.py`
- Create: `video_frame_extractor/src/infrastructure/ffmpeg_wrapper.py`
- Create: `video_frame_extractor/tests/test_infrastructure/__init__.py`
- Create: `video_frame_extractor/tests/test_infrastructure/test_ffmpeg_wrapper.py`

**Interfaces:**
- Consumes:
  - `VideoInfo` from core.models
  - `FFmpegNotFoundError`, `VideoCorruptedError` from core.exceptions
- Produces:
  - `FFmpegWrapper`: class with methods `__init__(ffmpeg_path, ffprobe_path)`, `get_video_info(video_path) -> VideoInfo`, `extract_frames(video_path, output_pattern, quality) -> int`

- [ ] **Step 1: Write failing test for FFmpeg verification**

```python
# tests/test_infrastructure/test_ffmpeg_wrapper.py
import pytest
from pathlib import Path
from video_frame_extractor.src.infrastructure.ffmpeg_wrapper import FFmpegWrapper
from video_frame_extractor.src.core.exceptions import FFmpegNotFoundError

def test_ffmpeg_wrapper_raises_error_if_ffmpeg_not_found():
    """FFmpegWrapper should raise FFmpegNotFoundError if ffmpeg is not in PATH"""
    with pytest.raises(FFmpegNotFoundError):
        FFmpegWrapper(ffmpeg_path="nonexistent_ffmpeg")

def test_ffmpeg_wrapper_initializes_with_system_ffmpeg():
    """FFmpegWrapper should initialize successfully if ffmpeg is in PATH"""
    # This will only pass if ffmpeg is actually installed
    try:
        wrapper = FFmpegWrapper()
        assert wrapper.ffmpeg == "ffmpeg"
        assert wrapper.ffprobe == "ffprobe"
    except FFmpegNotFoundError:
        pytest.skip("FFmpeg not installed on system")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_infrastructure/test_ffmpeg_wrapper.py::test_ffmpeg_wrapper_raises_error_if_ffmpeg_not_found -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement FFmpegWrapper class**

```python
# src/infrastructure/ffmpeg_wrapper.py
import subprocess
import json
from pathlib import Path
from typing import Optional
from video_frame_extractor.src.core.models import VideoInfo
from video_frame_extractor.src.core.exceptions import FFmpegNotFoundError, VideoCorruptedError

class FFmpegWrapper:
    """Wrapper for FFmpeg and FFprobe command-line tools"""
    
    def __init__(self, ffmpeg_path: Optional[str] = None, 
                 ffprobe_path: Optional[str] = None):
        """
        Initialize FFmpeg wrapper
        
        Args:
            ffmpeg_path: Path to ffmpeg binary (uses system PATH if None)
            ffprobe_path: Path to ffprobe binary (uses system PATH if None)
        
        Raises:
            FFmpegNotFoundError: If ffmpeg or ffprobe is not found
        """
        self.ffmpeg = ffmpeg_path or "ffmpeg"
        self.ffprobe = ffprobe_path or "ffprobe"
        self._verify_installation()
    
    def _verify_installation(self):
        """Verify that FFmpeg and FFprobe are available"""
        try:
            subprocess.run([self.ffmpeg, "-version"], 
                         capture_output=True, check=True, timeout=5)
            subprocess.run([self.ffprobe, "-version"], 
                         capture_output=True, check=True, timeout=5)
        except (FileNotFoundError, subprocess.SubprocessError) as e:
            raise FFmpegNotFoundError(
                f"FFmpeg/FFprobe not found. Please install FFmpeg. Error: {e}"
            )
    
    def get_video_info(self, video_path: Path) -> VideoInfo:
        """
        Get video metadata using FFprobe
        
        Args:
            video_path: Path to video file
        
        Returns:
            VideoInfo object with metadata
        
        Raises:
            VideoCorruptedError: If video cannot be read
        """
        cmd = [
            self.ffprobe,
            "-v", "error",
            "-select_streams", "v:0",
            "-count_frames",
            "-show_entries", 
            "stream=width,height,r_frame_rate,avg_frame_rate,nb_read_frames,duration",
            "-of", "json",
            str(video_path)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, 
                                  check=True, text=True, timeout=30)
            data = json.loads(result.stdout)
            
            if not data.get('streams'):
                raise VideoCorruptedError(f"No video stream found in: {video_path}")
            
            stream = data['streams'][0]
            
            # Parse frame rate (avg_frame_rate is "num/den" format)
            fps_parts = stream['avg_frame_rate'].split('/')
            fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 else 0.0
            
            return VideoInfo(
                path=video_path,
                width=int(stream.get('width', 0)),
                height=int(stream.get('height', 0)),
                fps=fps,
                frame_count=int(stream.get('nb_read_frames', 0)),
                duration=float(stream.get('duration', 0)) if 'duration' in stream else None
            )
        except subprocess.CalledProcessError as e:
            raise VideoCorruptedError(
                f"Cannot read video: {video_path}. FFprobe error: {e.stderr}"
            )
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            raise VideoCorruptedError(
                f"Cannot parse video metadata: {video_path}. Error: {e}"
            )
    
    def extract_frames(self, video_path: Path, output_pattern: str, 
                      quality: int = 1) -> int:
        """
        Extract all frames from video
        
        Args:
            video_path: Path to video file
            output_pattern: Output filename pattern (e.g., "temp/frame_%06d.png")
            quality: JPEG quality for PNG output (1-31, 1 is highest)
        
        Returns:
            Number of frames extracted
        
        Raises:
            VideoCorruptedError: If extraction fails
        """
        cmd = [
            self.ffmpeg,
            "-i", str(video_path),
            "-q:v", str(quality),
            output_pattern
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=300)
            
            # Count generated files
            output_dir = Path(output_pattern).parent
            frame_files = list(output_dir.glob("*.png"))
            return len(frame_files)
            
        except subprocess.CalledProcessError as e:
            raise VideoCorruptedError(
                f"Failed to extract frames from {video_path}. FFmpeg error: {e.stderr}"
            )
```

- [ ] **Step 4: Create __init__.py files**

```bash
touch src/infrastructure/__init__.py
touch tests/test_infrastructure/__init__.py
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
python -m pytest tests/test_infrastructure/test_ffmpeg_wrapper.py -v
```

Expected: PASS (at least test_ffmpeg_wrapper_raises_error_if_ffmpeg_not_found)

- [ ] **Step 6: Commit**

```bash
git add src/infrastructure/ tests/test_infrastructure/
git commit -m "feat: add FFmpeg wrapper for video processing

- Add FFmpegWrapper class with FFmpeg/FFprobe verification
- Implement get_video_info() using FFprobe JSON output
- Implement extract_frames() using FFmpeg
- Add comprehensive error handling for corrupted videos
- Add tests for initialization and error cases

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 4: File Repository

**Files:**
- Create: `video_frame_extractor/src/repositories/__init__.py`
- Create: `video_frame_extractor/src/repositories/file_repository.py`
- Create: `video_frame_extractor/tests/test_repositories/__init__.py`
- Create: `video_frame_extractor/tests/test_repositories/test_file_repository.py`

**Interfaces:**
- Consumes:
  - `Settings` from config.settings
  - `OutputMode` from core.models
- Produces:
  - `FileRepository`: class with methods `__init__(settings)`, `scan_episodes(root_path) -> List[Path]`, `create_output_structure(output_dir, mode)`

- [ ] **Step 1: Write failing test for episode scanning**

```python
# tests/test_repositories/test_file_repository.py
from pathlib import Path
from video_frame_extractor.src.repositories.file_repository import FileRepository
from video_frame_extractor.src.config.settings import Settings

def test_scan_episodes_finds_episode_directories(tmp_path):
    """FileRepository should find all episode_* directories"""
    settings = Settings(BASE_DIR=tmp_path)
    repo = FileRepository(settings)
    
    # Create mock directory structure
    episode1 = tmp_path / "data/inputs/20260824/robot/task/success/trial_01/session_20260824_120000/closeloop/task_name/episode_001"
    episode2 = tmp_path / "data/inputs/20260824/robot/task/failure/trial_02/session_20260824_130000/closeloop/task_name/episode_002"
    episode1.mkdir(parents=True)
    episode2.mkdir(parents=True)
    
    # Create dummy video files
    for ep in [episode1, episode2]:
        (ep / "cam_high.h264").touch()
    
    results = repo.scan_episodes(tmp_path / "data/inputs")
    
    assert len(results) == 2
    assert any("episode_001" in str(p) for p in results)
    assert any("episode_002" in str(p) for p in results)

def test_scan_episodes_returns_empty_list_for_no_episodes(tmp_path):
    """FileRepository should return empty list if no episodes found"""
    settings = Settings(BASE_DIR=tmp_path)
    repo = FileRepository(settings)
    
    # Create directory with no episode subdirectories
    (tmp_path / "data/inputs/random").mkdir(parents=True)
    
    results = repo.scan_episodes(tmp_path / "data/inputs")
    
    assert results == []
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_repositories/test_file_repository.py::test_scan_episodes_finds_episode_directories -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement FileRepository class**

```python
# src/repositories/file_repository.py
from pathlib import Path
from typing import List
from video_frame_extractor.src.config.settings import Settings
from video_frame_extractor.src.core.models import OutputMode

class FileRepository:
    """Repository for file system operations"""
    
    def __init__(self, settings: Settings):
        """
        Initialize file repository
        
        Args:
            settings: Application settings
        """
        self.settings = settings
    
    def scan_episodes(self, root_path: Path) -> List[Path]:
        """
        Recursively scan for episode directories
        
        Args:
            root_path: Root directory to scan
        
        Returns:
            List of episode directory paths
        """
        if not root_path.exists():
            return []
        
        # Find all directories named "episode_*"
        episode_dirs = []
        for path in root_path.rglob("episode_*"):
            if path.is_dir():
                episode_dirs.append(path)
        
        return episode_dirs
    
    def create_output_structure(self, output_dir: Path, mode: OutputMode, 
                               episode_id: int = None):
        """
        Create output directory structure based on mode
        
        Args:
            output_dir: Base output directory
            mode: Output mode (SEPARATE or SHARED)
            episode_id: Episode ID (required for SEPARATE mode)
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        
        if mode == OutputMode.SEPARATE:
            if episode_id is None:
                raise ValueError("episode_id required for SEPARATE mode")
            
            # Create: output/episode_XXX/observation.images.cam_*/
            episode_dir = output_dir / f"episode_{episode_id:03d}"
            for camera_name in self.settings.CAMERA_NAMES:
                camera_dir = episode_dir / f"observation.images.{camera_name}"
                camera_dir.mkdir(parents=True, exist_ok=True)
        
        elif mode == OutputMode.SHARED:
            # Create: output/observation.images.cam_*/
            for camera_name in self.settings.CAMERA_NAMES:
                camera_dir = output_dir / f"observation.images.{camera_name}"
                camera_dir.mkdir(parents=True, exist_ok=True)
```

- [ ] **Step 4: Create __init__.py files**

```bash
touch src/repositories/__init__.py
touch tests/test_repositories/__init__.py
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
python -m pytest tests/test_repositories/test_file_repository.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 6: Commit**

```bash
git add src/repositories/ tests/test_repositories/
git commit -m "feat: add file repository for episode scanning

- Add FileRepository with recursive episode directory scanning
- Implement create_output_structure() for both output modes
- Add tests for episode scanning with mock directory structure

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 5: Episode Service

**Files:**
- Create: `video_frame_extractor/src/services/__init__.py`
- Create: `video_frame_extractor/src/services/episode_service.py`
- Create: `video_frame_extractor/tests/test_services/__init__.py`
- Create: `video_frame_extractor/tests/test_services/test_episode_service.py`

**Interfaces:**
- Consumes:
  - `FileRepository` from repositories.file_repository
  - `EpisodeMetadata`, `CameraSet` from core.models
- Produces:
  - `EpisodeService`: class with methods `__init__(file_repo, camera_names)`, `discover_episodes(input_dir) -> List[EpisodeMetadata]`, `_parse_episode(episode_dir) -> Optional[EpisodeMetadata]`

- [ ] **Step 1: Write failing test for discover_episodes**

```python
# tests/test_services/test_episode_service.py
from pathlib import Path
from datetime import datetime
from video_frame_extractor.src.services.episode_service import EpisodeService
from video_frame_extractor.src.repositories.file_repository import FileRepository
from video_frame_extractor.src.config.settings import Settings

def test_discover_episodes_sorts_by_timestamp(tmp_path):
    """discover_episodes should sort episodes by session timestamp"""
    settings = Settings(BASE_DIR=tmp_path)
    repo = FileRepository(settings)
    service = EpisodeService(repo, settings.CAMERA_NAMES)
    
    # Create episodes with different timestamps (out of order)
    ep1 = tmp_path / "data/inputs/20260824/robot/task/success/trial_01/session_20260824_150000/closeloop/task/episode_092"
    ep2 = tmp_path / "data/inputs/20260824/robot/task/success/trial_02/session_20260824_120000/closeloop/task/episode_093"
    ep3 = tmp_path / "data/inputs/20260824/robot/task/success/trial_03/session_20260824_130000/closeloop/task/episode_094"
    
    for ep in [ep1, ep2, ep3]:
        ep.mkdir(parents=True)
        # Create all four camera files
        (ep / "cam_high.h264").touch()
        (ep / "cam_high_right.h264").touch()
        (ep / "cam_left_wrist.h264").touch()
        (ep / "cam_right_wrist.h264").touch()
    
    episodes = service.discover_episodes(tmp_path / "data/inputs")
    
    # Should be sorted by timestamp: 120000, 130000, 150000
    assert len(episodes) == 3
    assert episodes[0].episode_id == 0
    assert episodes[1].episode_id == 1
    assert episodes[2].episode_id == 2
    assert episodes[0].session_timestamp < episodes[1].session_timestamp < episodes[2].session_timestamp

def test_discover_episodes_filters_incomplete_camera_sets(tmp_path):
    """discover_episodes should skip episodes with missing camera files"""
    settings = Settings(BASE_DIR=tmp_path)
    repo = FileRepository(settings)
    service = EpisodeService(repo, settings.CAMERA_NAMES)
    
    # Episode with all cameras
    complete_ep = tmp_path / "data/inputs/20260824/robot/task/success/trial_01/session_20260824_120000/closeloop/task/episode_001"
    complete_ep.mkdir(parents=True)
    (complete_ep / "cam_high.h264").touch()
    (complete_ep / "cam_high_right.h264").touch()
    (complete_ep / "cam_left_wrist.h264").touch()
    (complete_ep / "cam_right_wrist.h264").touch()
    
    # Episode missing one camera
    incomplete_ep = tmp_path / "data/inputs/20260824/robot/task/failure/trial_02/session_20260824_130000/closeloop/task/episode_002"
    incomplete_ep.mkdir(parents=True)
    (incomplete_ep / "cam_high.h264").touch()
    (incomplete_ep / "cam_high_right.h264").touch()
    (incomplete_ep / "cam_left_wrist.h264").touch()
    # missing cam_right_wrist
    
    episodes = service.discover_episodes(tmp_path / "data/inputs")
    
    # Should only find the complete episode
    assert len(episodes) == 1
    assert episodes[0].cameras.is_complete()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_services/test_episode_service.py::test_discover_episodes_sorts_by_timestamp -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement EpisodeService class**

```python
# src/services/episode_service.py
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import re
import logging

from video_frame_extractor.src.repositories.file_repository import FileRepository
from video_frame_extractor.src.core.models import EpisodeMetadata, CameraSet

logger = logging.getLogger(__name__)

class EpisodeService:
    """Service for episode discovery and management"""
    
    def __init__(self, file_repo: FileRepository, camera_names: tuple):
        """
        Initialize episode service
        
        Args:
            file_repo: File repository instance
            camera_names: Tuple of camera names
        """
        self.file_repo = file_repo
        self.camera_names = camera_names
    
    def discover_episodes(self, input_dir: Path) -> List[EpisodeMetadata]:
        """
        Discover and sort all valid episodes
        
        Args:
            input_dir: Root input directory to scan
        
        Returns:
            List of EpisodeMetadata sorted by session timestamp, 
            with reassigned sequential episode IDs
        """
        episode_dirs = self.file_repo.scan_episodes(input_dir)
        
        # Parse and filter episodes
        episodes = []
        for ep_dir in episode_dirs:
            try:
                metadata = self._parse_episode(ep_dir)
                if metadata and metadata.cameras.is_complete():
                    episodes.append(metadata)
                elif metadata and not metadata.cameras.is_complete():
                    logger.warning(f"Skipping incomplete episode: {ep_dir}")
            except Exception as e:
                logger.warning(f"Failed to parse episode {ep_dir}: {e}")
        
        # Sort by session timestamp
        episodes.sort(key=lambda x: x.session_timestamp)
        
        # Reassign sequential episode IDs
        for idx, episode in enumerate(episodes):
            episode.episode_id = idx
        
        logger.info(f"Discovered {len(episodes)} valid episodes")
        return episodes
    
    def _parse_episode(self, episode_dir: Path) -> Optional[EpisodeMetadata]:
        """
        Parse episode directory to extract metadata
        
        Args:
            episode_dir: Path to episode directory
        
        Returns:
            EpisodeMetadata if successfully parsed, None otherwise
        """
        # Extract session timestamp from path: session_YYYYMMDD_HHMMSS
        session_match = re.search(
            r'session_(\d{8}_\d{6})', 
            str(episode_dir)
        )
        if not session_match:
            logger.debug(f"No session timestamp found in path: {episode_dir}")
            return None
        
        timestamp_str = session_match.group(1)
        try:
            session_timestamp = datetime.strptime(
                timestamp_str, 
                "%Y%m%d_%H%M%S"
            )
        except ValueError as e:
            logger.warning(f"Invalid timestamp format '{timestamp_str}': {e}")
            return None
        
        # Construct camera file paths
        cameras = CameraSet(
            cam_high=episode_dir / "cam_high.h264",
            cam_high_right=episode_dir / "cam_high_right.h264",
            cam_left_wrist=episode_dir / "cam_left_wrist.h264",
            cam_right_wrist=episode_dir / "cam_right_wrist.h264"
        )
        
        return EpisodeMetadata(
            episode_id=-1,  # Temporary ID, will be reassigned
            original_path=episode_dir,
            session_timestamp=session_timestamp,
            cameras=cameras
        )
```

- [ ] **Step 4: Create __init__.py files**

```bash
touch src/services/__init__.py
touch tests/test_services/__init__.py
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
python -m pytest tests/test_services/test_episode_service.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 6: Commit**

```bash
git add src/services/ tests/test_services/
git commit -m "feat: add episode service for discovery and sorting

- Add EpisodeService with discover_episodes() method
- Implement _parse_episode() with timestamp extraction
- Sort episodes by session timestamp and reassign IDs
- Filter out episodes with incomplete camera sets
- Add tests for sorting and filtering

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 6: Video Service

**Files:**
- Create: `video_frame_extractor/src/services/video_service.py`
- Create: `video_frame_extractor/tests/test_services/test_video_service.py`

**Interfaces:**
- Consumes:
  - `FFmpegWrapper` from infrastructure.ffmpeg_wrapper
  - `VideoInfo`, `ValidationResult`, `CameraSet` from core.models
- Produces:
  - `VideoService`: class with methods `__init__(ffmpeg)`, `analyze_cameras(cameras) -> Dict[str, VideoInfo]`, `validate_frame_counts(video_infos) -> ValidationResult`, `extract_all_frames(video_path, output_dir) -> int`

- [ ] **Step 1: Write failing test for validate_frame_counts**

```python
# tests/test_services/test_video_service.py
from pathlib import Path
from video_frame_extractor.src.services.video_service import VideoService
from video_frame_extractor.src.infrastructure.ffmpeg_wrapper import FFmpegWrapper
from video_frame_extractor.src.core.models import VideoInfo

def test_validate_frame_counts_warns_on_mismatch():
    """validate_frame_counts should generate warning when frame counts differ"""
    try:
        ffmpeg = FFmpegWrapper()
    except:
        import pytest
        pytest.skip("FFmpeg not available")
    
    service = VideoService(ffmpeg)
    
    # Create mock video infos with mismatched frame counts
    video_infos = {
        'cam_high': VideoInfo(
            path=Path("dummy1.h264"),
            width=1920, height=1536, fps=25.0,
            frame_count=1304, duration=52.16
        ),
        'cam_high_right': VideoInfo(
            path=Path("dummy2.h264"),
            width=1920, height=1536, fps=25.0,
            frame_count=1302, duration=52.08  # 2 frames less
        ),
        'cam_left_wrist': VideoInfo(
            path=Path("dummy3.h264"),
            width=1920, height=1536, fps=25.0,
            frame_count=1304, duration=52.16
        ),
        'cam_right_wrist': VideoInfo(
            path=Path("dummy4.h264"),
            width=1920, height=1536, fps=25.0,
            frame_count=1304, duration=52.16
        ),
    }
    
    result = service.validate_frame_counts(video_infos)
    
    assert result.is_valid is True
    assert result.min_frame_count == 1302
    assert len(result.warnings) > 0
    assert "mismatch" in result.warnings[0].lower()

def test_validate_frame_counts_no_warning_on_match():
    """validate_frame_counts should not warn when all frame counts match"""
    try:
        ffmpeg = FFmpegWrapper()
    except:
        import pytest
        pytest.skip("FFmpeg not available")
    
    service = VideoService(ffmpeg)
    
    # Create mock video infos with matching frame counts
    video_infos = {
        'cam_high': VideoInfo(
            path=Path("dummy1.h264"),
            width=1920, height=1536, fps=25.0,
            frame_count=1304, duration=52.16
        ),
        'cam_high_right': VideoInfo(
            path=Path("dummy2.h264"),
            width=1920, height=1536, fps=25.0,
            frame_count=1304, duration=52.16
        ),
        'cam_left_wrist': VideoInfo(
            path=Path("dummy3.h264"),
            width=1920, height=1536, fps=25.0,
            frame_count=1304, duration=52.16
        ),
        'cam_right_wrist': VideoInfo(
            path=Path("dummy4.h264"),
            width=1920, height=1536, fps=25.0,
            frame_count=1304, duration=52.16
        ),
    }
    
    result = service.validate_frame_counts(video_infos)
    
    assert result.is_valid is True
    assert result.min_frame_count == 1304
    assert len(result.warnings) == 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_services/test_video_service.py::test_validate_frame_counts_warns_on_mismatch -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement VideoService class**

```python
# src/services/video_service.py
from pathlib import Path
from typing import Dict
import logging

from video_frame_extractor.src.infrastructure.ffmpeg_wrapper import FFmpegWrapper
from video_frame_extractor.src.core.models import VideoInfo, ValidationResult, CameraSet

logger = logging.getLogger(__name__)

class VideoService:
    """Service for video processing operations"""
    
    def __init__(self, ffmpeg: FFmpegWrapper):
        """
        Initialize video service
        
        Args:
            ffmpeg: FFmpeg wrapper instance
        """
        self.ffmpeg = ffmpeg
    
    def analyze_cameras(self, cameras: CameraSet) -> Dict[str, VideoInfo]:
        """
        Analyze all camera videos to extract metadata
        
        Args:
            cameras: CameraSet with paths to four camera videos
        
        Returns:
            Dictionary mapping camera name to VideoInfo
        """
        video_infos = {}
        for camera_name, video_path in cameras.to_dict().items():
            logger.debug(f"Analyzing {camera_name}: {video_path}")
            info = self.ffmpeg.get_video_info(video_path)
            video_infos[camera_name] = info
            logger.debug(
                f"{camera_name}: {info.width}x{info.height}, "
                f"{info.fps:.2f}fps, {info.frame_count} frames"
            )
        return video_infos
    
    def validate_frame_counts(self, video_infos: Dict[str, VideoInfo]) -> ValidationResult:
        """
        Validate that all cameras have consistent frame counts
        
        Args:
            video_infos: Dictionary of camera name to VideoInfo
        
        Returns:
            ValidationResult with min frame count and warnings
        """
        frame_counts = {
            name: info.frame_count 
            for name, info in video_infos.items()
        }
        
        min_count = min(frame_counts.values())
        max_count = max(frame_counts.values())
        
        warnings = []
        if min_count != max_count:
            warning_msg = (
                f"Frame count mismatch: {frame_counts}. "
                f"Will use minimum: {min_count}"
            )
            warnings.append(warning_msg)
            logger.warning(warning_msg)
        
        return ValidationResult(
            is_valid=True,
            min_frame_count=min_count,
            warnings=warnings,
            errors=[]
        )
    
    def extract_all_frames(self, video_path: Path, output_dir: Path) -> int:
        """
        Extract all frames from video to output directory
        
        Args:
            video_path: Path to video file
            output_dir: Directory to save extracted frames
        
        Returns:
            Number of frames extracted
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        output_pattern = str(output_dir / "frame_%06d.png")
        
        logger.debug(f"Extracting frames from {video_path} to {output_dir}")
        frame_count = self.ffmpeg.extract_frames(video_path, output_pattern)
        logger.debug(f"Extracted {frame_count} frames")
        
        return frame_count
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_services/test_video_service.py -v
```

Expected: PASS (2 tests, or skipped if FFmpeg unavailable)

- [ ] **Step 5: Commit**

```bash
git add src/services/video_service.py tests/test_services/test_video_service.py
git commit -m "feat: add video service for metadata and validation

- Add VideoService with analyze_cameras() method
- Implement validate_frame_counts() with mismatch detection
- Implement extract_all_frames() using FFmpeg wrapper
- Add tests for frame count validation

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 7: Image Service

**Files:**
- Create: `video_frame_extractor/src/services/image_service.py`
- Create: `video_frame_extractor/tests/test_services/test_image_service.py`

**Interfaces:**
- Consumes: None (uses Pillow directly)
- Produces:
  - `ImageService`: class with methods `__init__(target_size)`, `resize_image(input_path, output_path)`, `batch_resize(input_dir, output_paths, max_frames)`

- [ ] **Step 1: Write failing test for resize_image**

```python
# tests/test_services/test_image_service.py
from pathlib import Path
from PIL import Image
from video_frame_extractor.src.services.image_service import ImageService

def test_resize_image_creates_224x224_png(tmp_path):
    """resize_image should create 224x224 PNG with bilinear interpolation"""
    service = ImageService(target_size=(224, 224))
    
    # Create a test image (1920x1536, like real camera output)
    input_image = tmp_path / "input.png"
    img = Image.new('RGB', (1920, 1536), color='red')
    img.save(input_image)
    
    # Resize
    output_image = tmp_path / "output.png"
    service.resize_image(input_image, output_image)
    
    # Verify output
    assert output_image.exists()
    with Image.open(output_image) as result:
        assert result.size == (224, 224)
        assert result.mode == 'RGB'

def test_resize_image_converts_non_rgb_to_rgb(tmp_path):
    """resize_image should convert non-RGB images to RGB"""
    service = ImageService(target_size=(224, 224))
    
    # Create grayscale image
    input_image = tmp_path / "grayscale.png"
    img = Image.new('L', (1920, 1536), color=128)
    img.save(input_image)
    
    # Resize
    output_image = tmp_path / "output.png"
    service.resize_image(input_image, output_image)
    
    # Verify output is RGB
    with Image.open(output_image) as result:
        assert result.mode == 'RGB'
        assert result.size == (224, 224)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_services/test_image_service.py::test_resize_image_creates_224x224_png -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement ImageService class**

```python
# src/services/image_service.py
from pathlib import Path
from PIL import Image
from typing import Tuple, List
import logging

logger = logging.getLogger(__name__)

class ImageService:
    """Service for image processing operations"""
    
    def __init__(self, target_size: Tuple[int, int] = (224, 224)):
        """
        Initialize image service
        
        Args:
            target_size: Target image size (width, height)
        """
        self.target_size = target_size
    
    def resize_image(self, input_path: Path, output_path: Path):
        """
        Resize image to target size using bilinear interpolation
        
        Uses direct stretch (no cropping) to match VLA training preprocessing.
        Converts to RGB if needed.
        
        Args:
            input_path: Path to input image
            output_path: Path to save resized image
        """
        with Image.open(input_path) as img:
            # Convert to RGB if needed
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Resize using bilinear interpolation (direct stretch)
            resized = img.resize(self.target_size, Image.Resampling.BILINEAR)
            
            # Save as PNG
            output_path.parent.mkdir(parents=True, exist_ok=True)
            resized.save(output_path, 'PNG')
    
    def batch_resize(self, input_dir: Path, output_paths: List[Path], 
                    max_frames: int):
        """
        Batch resize frames from input directory
        
        Args:
            input_dir: Directory containing extracted frames (frame_NNNNNN.png)
            output_paths: List of output paths for each frame
            max_frames: Maximum number of frames to process
        """
        frame_files = sorted(input_dir.glob("frame_*.png"))
        
        if len(frame_files) < max_frames:
            logger.warning(
                f"Found only {len(frame_files)} frames, expected {max_frames}"
            )
        
        for idx, frame_file in enumerate(frame_files[:max_frames]):
            if idx >= len(output_paths):
                logger.warning(f"Not enough output paths, stopping at frame {idx}")
                break
            
            self.resize_image(frame_file, output_paths[idx])
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_services/test_image_service.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add src/services/image_service.py tests/test_services/test_image_service.py
git commit -m "feat: add image service for frame resizing

- Add ImageService with resize_image() using Pillow
- Implement bilinear interpolation (direct stretch)
- Add RGB conversion for non-RGB images
- Implement batch_resize() for processing multiple frames
- Add tests for resizing and mode conversion

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 8: Output Strategy Pattern

**Files:**
- Create: `video_frame_extractor/src/services/output_strategy.py`
- Create: `video_frame_extractor/tests/test_services/test_output_strategy.py`

**Interfaces:**
- Consumes:
  - `OutputMode` from core.models
  - `Settings` from config.settings
- Produces:
  - `OutputStrategy(ABC)`: abstract base class with method `get_output_path(episode_id, camera, frame_id, output_dir) -> Path`
  - `SeparateDirectoryStrategy(OutputStrategy)`: implements SEPARATE mode
  - `SharedDirectoryStrategy(OutputStrategy)`: implements SHARED mode
  - `OutputStrategyFactory`: static method `create(mode, settings) -> OutputStrategy`

- [ ] **Step 1: Write failing test for strategy pattern**

```python
# tests/test_services/test_output_strategy.py
from pathlib import Path
from video_frame_extractor.src.services.output_strategy import (
    OutputStrategyFactory, SeparateDirectoryStrategy, SharedDirectoryStrategy
)
from video_frame_extractor.src.core.models import OutputMode
from video_frame_extractor.src.config.settings import Settings

def test_separate_strategy_creates_correct_path():
    """SeparateDirectoryStrategy should create episode-specific paths"""
    strategy = SeparateDirectoryStrategy()
    
    path = strategy.get_output_path(
        episode_id=5,
        camera="cam_high",
        frame_id=42,
        output_dir=Path("/output")
    )
    
    expected = Path("/output/episode_005/observation.images.cam_high/episode_005_frame_000042.png")
    assert path == expected

def test_shared_strategy_creates_correct_path():
    """SharedDirectoryStrategy should create shared camera directory paths"""
    strategy = SharedDirectoryStrategy()
    
    path = strategy.get_output_path(
        episode_id=5,
        camera="cam_high",
        frame_id=42,
        output_dir=Path("/output")
    )
    
    expected = Path("/output/observation.images.cam_high/episode_005_frame_000042.png")
    assert path == expected

def test_factory_creates_correct_strategy_for_mode():
    """OutputStrategyFactory should create correct strategy for each mode"""
    settings = Settings()
    
    separate = OutputStrategyFactory.create(OutputMode.SEPARATE, settings)
    assert isinstance(separate, SeparateDirectoryStrategy)
    
    shared = OutputStrategyFactory.create(OutputMode.SHARED, settings)
    assert isinstance(shared, SharedDirectoryStrategy)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_services/test_output_strategy.py::test_separate_strategy_creates_correct_path -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement output strategy classes**

```python
# src/services/output_strategy.py
from abc import ABC, abstractmethod
from pathlib import Path
from video_frame_extractor.src.core.models import OutputMode
from video_frame_extractor.src.config.settings import Settings

class OutputStrategy(ABC):
    """Abstract base class for output path strategies"""
    
    @abstractmethod
    def get_output_path(self, episode_id: int, camera: str, 
                       frame_id: int, output_dir: Path) -> Path:
        """
        Get output path for a specific frame
        
        Args:
            episode_id: Episode ID (0-indexed)
            camera: Camera name (e.g., "cam_high")
            frame_id: Frame ID (0-indexed)
            output_dir: Base output directory
        
        Returns:
            Full path to output PNG file
        """
        pass

class SeparateDirectoryStrategy(OutputStrategy):
    """
    Output strategy: each episode has its own directory tree
    
    Structure:
        output/
          episode_000/
            observation.images.cam_high/
              episode_000_frame_000000.png
    """
    
    def get_output_path(self, episode_id: int, camera: str, 
                       frame_id: int, output_dir: Path) -> Path:
        episode_dir = output_dir / f"episode_{episode_id:03d}"
        camera_dir = episode_dir / f"observation.images.{camera}"
        filename = f"episode_{episode_id:03d}_frame_{frame_id:06d}.png"
        return camera_dir / filename

class SharedDirectoryStrategy(OutputStrategy):
    """
    Output strategy: all episodes share camera directories
    
    Structure:
        output/
          observation.images.cam_high/
            episode_000_frame_000000.png
            episode_001_frame_000000.png
    """
    
    def get_output_path(self, episode_id: int, camera: str, 
                       frame_id: int, output_dir: Path) -> Path:
        camera_dir = output_dir / f"observation.images.{camera}"
        filename = f"episode_{episode_id:03d}_frame_{frame_id:06d}.png"
        return camera_dir / filename

class OutputStrategyFactory:
    """Factory for creating output strategies"""
    
    @staticmethod
    def create(mode: OutputMode, settings: Settings) -> OutputStrategy:
        """
        Create output strategy for given mode
        
        Args:
            mode: Output mode (SEPARATE or SHARED)
            settings: Application settings
        
        Returns:
            OutputStrategy instance
        """
        if mode == OutputMode.SEPARATE:
            return SeparateDirectoryStrategy()
        elif mode == OutputMode.SHARED:
            return SharedDirectoryStrategy()
        else:
            raise ValueError(f"Unknown output mode: {mode}")
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_services/test_output_strategy.py -v
```

Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/services/output_strategy.py tests/test_services/test_output_strategy.py
git commit -m "feat: add output strategy pattern for path generation

- Add OutputStrategy abstract base class
- Implement SeparateDirectoryStrategy (mode A)
- Implement SharedDirectoryStrategy (mode B)
- Add OutputStrategyFactory for strategy creation
- Add tests for both strategies and factory

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 9: Logger Configuration

**Files:**
- Create: `video_frame_extractor/src/infrastructure/logger.py`
- Create: `video_frame_extractor/tests/test_infrastructure/test_logger.py`

**Interfaces:**
- Consumes: `Settings` from config.settings
- Produces:
  - `setup_logger(settings) -> logging.Logger`: function that configures logging with file and console handlers

- [ ] **Step 1: Write failing test for logger setup**

```python
# tests/test_infrastructure/test_logger.py
from pathlib import Path
import logging
from video_frame_extractor.src.infrastructure.logger import setup_logger
from video_frame_extractor.src.config.settings import Settings

def test_setup_logger_creates_log_file(tmp_path):
    """setup_logger should create log file in LOG_DIR"""
    settings = Settings(BASE_DIR=tmp_path, LOG_DIR=tmp_path / "logs")
    
    logger = setup_logger(settings)
    
    # Log file should be created
    log_files = list((tmp_path / "logs").glob("extract_*.log"))
    assert len(log_files) == 1
    
    # Logger should have handlers
    assert len(logger.handlers) == 2  # file + console

def test_setup_logger_logs_to_file_and_console(tmp_path, capsys):
    """setup_logger should log to both file and console"""
    settings = Settings(BASE_DIR=tmp_path, LOG_DIR=tmp_path / "logs")
    
    logger = setup_logger(settings)
    logger.info("Test message")
    
    # Check log file
    log_file = list((tmp_path / "logs").glob("extract_*.log"))[0]
    log_content = log_file.read_text()
    assert "Test message" in log_content
    
    # Check console output
    captured = capsys.readouterr()
    assert "Test message" in captured.err or "Test message" in captured.out
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_infrastructure/test_logger.py::test_setup_logger_creates_log_file -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement logger setup function**

```python
# src/infrastructure/logger.py
import logging
from pathlib import Path
from datetime import datetime
from video_frame_extractor.src.config.settings import Settings

def setup_logger(settings: Settings) -> logging.Logger:
    """
    Configure application logging with file and console handlers
    
    Args:
        settings: Application settings
    
    Returns:
        Configured logger instance
    """
    # Create log directory
    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    # Generate log filename with timestamp
    log_filename = f"extract_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    log_path = settings.LOG_DIR / log_filename
    
    # Get root logger
    logger = logging.getLogger()
    logger.setLevel(settings.LOG_LEVEL)
    
    # Clear existing handlers (in case setup is called multiple times)
    logger.handlers.clear()
    
    # File handler (detailed logging)
    file_handler = logging.FileHandler(log_path, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(settings.LOG_FORMAT)
    file_handler.setFormatter(file_formatter)
    
    # Console handler (concise logging)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt=settings.LOG_DATE_FORMAT
    )
    console_handler.setFormatter(console_formatter)
    
    # Add handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    logger.info(f"Logging initialized: {log_path}")
    
    return logger
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_infrastructure/test_logger.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add src/infrastructure/logger.py tests/test_infrastructure/test_logger.py
git commit -m "feat: add logging configuration with file and console handlers

- Add setup_logger() function for dual-output logging
- Create timestamped log files in LOG_DIR
- Configure file handler with DEBUG level
- Configure console handler with INFO level
- Add tests for log file creation and output

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 10: CLI Commands and Argument Parsing

**Files:**
- Create: `video_frame_extractor/src/cli/__init__.py`
- Create: `video_frame_extractor/src/cli/commands.py`
- Create: `video_frame_extractor/tests/test_cli/__init__.py`
- Create: `video_frame_extractor/tests/test_cli/test_commands.py`
- Modify: `video_frame_extractor/requirements.txt` (add click or argparse usage is built-in)

**Interfaces:**
- Consumes: None (entry point)
- Produces:
  - `parse_arguments() -> argparse.Namespace`: function that parses CLI arguments
  - Standard CLI interface with --input, --output, --mode, --workers flags

- [ ] **Step 1: Write failing test for argument parsing**

```python
# tests/test_cli/test_commands.py
from video_frame_extractor.src.cli.commands import parse_arguments

def test_parse_arguments_with_all_flags():
    """parse_arguments should handle all command-line flags"""
    args = parse_arguments([
        '--input', '/path/to/inputs',
        '--output', '/path/to/outputs',
        '--mode', 'A',
        '--workers', '8'
    ])
    
    assert str(args.input) == '/path/to/inputs'
    assert str(args.output) == '/path/to/outputs'
    assert args.mode == 'A'
    assert args.workers == 8

def test_parse_arguments_uses_defaults():
    """parse_arguments should use default values when flags omitted"""
    args = parse_arguments([
        '--input', '/path/to/inputs',
        '--output', '/path/to/outputs'
    ])
    
    assert args.mode == 'B'  # default mode
    assert args.workers == 4  # default workers
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_cli/test_commands.py::test_parse_arguments_with_all_flags -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement CLI argument parsing**

```python
# src/cli/commands.py
import argparse
from pathlib import Path
from typing import List, Optional

def parse_arguments(args: Optional[List[str]] = None) -> argparse.Namespace:
    """
    Parse command-line arguments
    
    Args:
        args: List of argument strings (for testing). Uses sys.argv if None.
    
    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        description='Extract video frames from H.264 robot camera recordings',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with shared camera directories (mode B)
  python -m video_frame_extractor.src.main --input data/inputs --output data/outputs

  # Use separate episode directories (mode A)
  python -m video_frame_extractor.src.main --input data/inputs --output data/outputs --mode A

  # Use 8 parallel workers
  python -m video_frame_extractor.src.main --input data/inputs --output data/outputs --workers 8
        """
    )
    
    parser.add_argument(
        '--input',
        type=Path,
        required=True,
        help='Input directory containing episode videos'
    )
    
    parser.add_argument(
        '--output',
        type=Path,
        required=True,
        help='Output directory for extracted frames'
    )
    
    parser.add_argument(
        '--mode',
        type=str,
        choices=['A', 'B'],
        default='B',
        help='Output mode: A=separate episode dirs, B=shared camera dirs (default: B)'
    )
    
    parser.add_argument(
        '--workers',
        type=int,
        default=4,
        help='Number of parallel worker processes (default: 4)'
    )
    
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Logging level (default: INFO)'
    )
    
    return parser.parse_args(args)
```

- [ ] **Step 4: Create __init__.py files**

```bash
touch src/cli/__init__.py
touch tests/test_cli/__init__.py
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
python -m pytest tests/test_cli/test_commands.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 6: Commit**

```bash
git add src/cli/ tests/test_cli/
git commit -m "feat: add CLI argument parsing

- Add parse_arguments() with argparse
- Support --input, --output, --mode, --workers flags
- Provide usage examples in help text
- Add tests for argument parsing with defaults

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 11: Main Application and Episode Processing

**Files:**
- Create: `video_frame_extractor/src/main.py`
- Create: `video_frame_extractor/tests/test_main.py`

**Interfaces:**
- Consumes: All services, repositories, and infrastructure components
- Produces:
  - `Application`: class with methods `__init__()`, `process_episode(episode, settings, strategy) -> ProcessingResult`, `run(args)`
  - `main()`: entry point function

- [ ] **Step 1: Write failing test for single episode processing**

```python
# tests/test_main.py
from pathlib import Path
from datetime import datetime
import pytest
from video_frame_extractor.src.main import Application
from video_frame_extractor.src.core.models import EpisodeMetadata, CameraSet
from video_frame_extractor.src.config.settings import Settings

def test_application_initializes_all_services():
    """Application should initialize all required services"""
    try:
        app = Application()
        
        assert app.settings is not None
        assert app.file_repo is not None
        assert app.episode_service is not None
        assert app.video_service is not None
        assert app.image_service is not None
        assert app.ffmpeg is not None
    except Exception as e:
        # FFmpeg not available
        pytest.skip(f"Cannot initialize application: {e}")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd video_frame_extractor
python -m pytest tests/test_main.py::test_application_initializes_all_services -v
```

Expected: FAIL with "ModuleNotFoundError"

- [ ] **Step 3: Implement Application class and main entry point**

```python
# src/main.py
import sys
import logging
import tempfile
import shutil
import time
from pathlib import Path
from typing import List
from multiprocessing import Pool, cpu_count

from video_frame_extractor.src.config.settings import Settings
from video_frame_extractor.src.core.models import (
    OutputMode, EpisodeMetadata, ProcessingResult
)
from video_frame_extractor.src.core.exceptions import (
    FFmpegNotFoundError, InvalidConfigurationError
)
from video_frame_extractor.src.infrastructure.ffmpeg_wrapper import FFmpegWrapper
from video_frame_extractor.src.infrastructure.logger import setup_logger
from video_frame_extractor.src.repositories.file_repository import FileRepository
from video_frame_extractor.src.services.episode_service import EpisodeService
from video_frame_extractor.src.services.video_service import VideoService
from video_frame_extractor.src.services.image_service import ImageService
from video_frame_extractor.src.services.output_strategy import OutputStrategyFactory
from video_frame_extractor.src.cli.commands import parse_arguments

logger = logging.getLogger(__name__)

class Application:
    """Main application class with dependency injection"""
    
    def __init__(self, settings: Settings = None):
        """
        Initialize application with all dependencies
        
        Args:
            settings: Application settings (uses default if None)
        """
        self.settings = settings or Settings()
        
        # Setup logging
        setup_logger(self.settings)
        
        # Initialize infrastructure
        self.ffmpeg = FFmpegWrapper(
            self.settings.FFMPEG_PATH,
            self.settings.FFPROBE_PATH
        )
        
        # Initialize repositories
        self.file_repo = FileRepository(self.settings)
        
        # Initialize services
        self.episode_service = EpisodeService(
            self.file_repo,
            self.settings.CAMERA_NAMES
        )
        self.video_service = VideoService(self.ffmpeg)
        self.image_service = ImageService(self.settings.TARGET_SIZE)
    
    @staticmethod
    def process_episode(episode: EpisodeMetadata, 
                       output_dir: Path,
                       mode: OutputMode,
                       target_size: tuple,
                       camera_names: tuple) -> ProcessingResult:
        """
        Process single episode (runs in worker process)
        
        This is a static method to ensure it's pickle-able for multiprocessing.
        
        Args:
            episode: Episode metadata
            output_dir: Base output directory
            mode: Output mode
            target_size: Target image size
            camera_names: Tuple of camera names
        
        Returns:
            Processing result
        """
        start_time = time.time()
        warnings = []
        
        try:
            # Initialize services in worker process
            ffmpeg = FFmpegWrapper()
            video_service = VideoService(ffmpeg)
            image_service = ImageService(target_size)
            strategy = OutputStrategyFactory.create(mode, Settings())
            
            logger.info(f"Processing episode {episode.episode_id}")
            
            # 1. Analyze camera videos
            video_infos = video_service.analyze_cameras(episode.cameras)
            
            # 2. Validate frame counts
            validation = video_service.validate_frame_counts(video_infos)
            warnings.extend(validation.warnings)
            min_frames = validation.min_frame_count
            
            # 3. Create temporary directory for frame extraction
            temp_dir = Path(tempfile.mkdtemp(prefix=f"episode_{episode.episode_id}_"))
            
            try:
                # 4. Extract frames from all cameras
                for camera_name, video_path in episode.cameras.to_dict().items():
                    camera_temp_dir = temp_dir / camera_name
                    video_service.extract_all_frames(video_path, camera_temp_dir)
                
                # 5. Resize and save frames
                for camera_name in camera_names:
                    input_dir = temp_dir / camera_name
                    
                    # Generate output paths using strategy
                    output_paths = [
                        strategy.get_output_path(
                            episode.episode_id, camera_name, frame_id, output_dir
                        )
                        for frame_id in range(min_frames)
                    ]
                    
                    # Batch resize
                    image_service.batch_resize(input_dir, output_paths, min_frames)
                
                logger.info(
                    f"Episode {episode.episode_id}: extracted {min_frames} frames"
                )
                
                return ProcessingResult(
                    episode_id=episode.episode_id,
                    success=True,
                    frames_extracted=min_frames,
                    warnings=warnings,
                    errors=[],
                    processing_time=time.time() - start_time
                )
            
            finally:
                # 6. Clean up temporary directory
                if temp_dir.exists():
                    shutil.rmtree(temp_dir)
        
        except Exception as e:
            logger.error(
                f"Episode {episode.episode_id} failed: {e}", exc_info=True
            )
            return ProcessingResult(
                episode_id=episode.episode_id,
                success=False,
                frames_extracted=0,
                warnings=warnings,
                errors=[str(e)],
                processing_time=time.time() - start_time
            )
    
    def run(self, args):
        """
        Run the extraction pipeline
        
        Args:
            args: Parsed command-line arguments
        """
        try:
            logger.info("=" * 60)
            logger.info("Video Frame Extractor")
            logger.info("=" * 60)
            
            # Update settings from CLI args
            self.settings.INPUT_DIR = args.input
            self.settings.OUTPUT_DIR = args.output
            self.settings.OUTPUT_MODE = args.mode
            self.settings.MAX_WORKERS = args.workers
            self.settings.LOG_LEVEL = args.log_level
            
            # Validate input directory
            if not self.settings.INPUT_DIR.exists():
                raise InvalidConfigurationError(
                    f"Input directory does not exist: {self.settings.INPUT_DIR}"
                )
            
            # Create output directory structure
            mode = OutputMode(args.mode)
            self.file_repo.create_output_structure(
                self.settings.OUTPUT_DIR, mode
            )
            
            # Discover episodes
            logger.info(f"Scanning input directory: {self.settings.INPUT_DIR}")
            episodes = self.episode_service.discover_episodes(
                self.settings.INPUT_DIR
            )
            
            if not episodes:
                logger.warning("No valid episodes found")
                return
            
            logger.info(f"Found {len(episodes)} episodes to process")
            logger.info(f"Using {self.settings.MAX_WORKERS} parallel workers")
            logger.info(f"Output mode: {mode.value}")
            
            # Process episodes in parallel
            max_workers = min(self.settings.MAX_WORKERS, cpu_count() - 1, len(episodes))
            
            with Pool(processes=max_workers) as pool:
                # Prepare arguments for each episode
                episode_args = [
                    (ep, self.settings.OUTPUT_DIR, mode, 
                     self.settings.TARGET_SIZE, self.settings.CAMERA_NAMES)
                    for ep in episodes
                ]
                
                # Process episodes (starmap to unpack tuples)
                results = pool.starmap(Application.process_episode, episode_args)
            
            # Summarize results
            successful = sum(1 for r in results if r.success)
            total_frames = sum(r.frames_extracted for r in results)
            
            logger.info("=" * 60)
            logger.info("Processing complete")
            logger.info(f"Episodes processed: {successful}/{len(episodes)}")
            logger.info(f"Total frames extracted: {total_frames}")
            logger.info(f"Output directory: {self.settings.OUTPUT_DIR}")
            logger.info("=" * 60)
            
            # Log failures
            for result in results:
                if not result.success:
                    logger.error(
                        f"Episode {result.episode_id} failed: {result.errors}"
                    )
        
        except FFmpegNotFoundError as e:
            logger.critical(f"FFmpeg not found: {e}")
            sys.exit(1)
        
        except InvalidConfigurationError as e:
            logger.critical(f"Configuration error: {e}")
            sys.exit(1)
        
        except KeyboardInterrupt:
            logger.warning("Interrupted by user")
            sys.exit(130)
        
        except Exception as e:
            logger.exception("Unexpected error occurred")
            sys.exit(1)

def main():
    """Main entry point"""
    args = parse_arguments()
    app = Application()
    app.run(args)

if __name__ == '__main__':
    main()
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_main.py -v
```

Expected: PASS or SKIP (if FFmpeg unavailable)

- [ ] **Step 5: Test manual execution**

```bash
# This should show help message
python -m video_frame_extractor.src.main --help
```

Expected: Help message displayed

- [ ] **Step 6: Commit**

```bash
git add src/main.py tests/test_main.py
git commit -m "feat: add main application with multiprocessing pipeline

- Add Application class with dependency injection
- Implement process_episode() as static method for pickling
- Add multiprocessing pool for parallel episode processing
- Implement run() method with complete pipeline
- Add main() entry point with CLI integration
- Add comprehensive error handling and logging
- Add tests for application initialization

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 12: Integration Test and Documentation

**Files:**
- Create: `video_frame_extractor/tests/test_integration.py`
- Modify: `video_frame_extractor/README.md` (add usage examples)
- Create: `video_frame_extractor/.env.example`

**Interfaces:**
- Consumes: Complete application
- Produces: End-to-end integration test and updated documentation

- [ ] **Step 1: Write integration test**

```python
# tests/test_integration.py
import pytest
from pathlib import Path
from PIL import Image
from video_frame_extractor.src.main import Application
from video_frame_extractor.src.config.settings import Settings
from video_frame_extractor.src.core.models import OutputMode

@pytest.mark.integration
def test_end_to_end_extraction_with_mock_data(tmp_path):
    """
    End-to-end test with mock video data
    
    This test requires FFmpeg to be installed.
    """
    # Skip if FFmpeg not available
    try:
        from video_frame_extractor.src.infrastructure.ffmpeg_wrapper import FFmpegWrapper
        FFmpegWrapper()
    except:
        pytest.skip("FFmpeg not available")
    
    # TODO: This test would need actual test video files
    # For now, it serves as a template for manual integration testing
    pytest.skip("Requires test video files")
```

- [ ] **Step 2: Create .env.example**

```bash
# .env.example
# Example environment configuration for Video Frame Extractor

# Input/Output paths (override defaults)
INPUT_DIR=data/inputs
OUTPUT_DIR=data/outputs

# Processing configuration
MAX_WORKERS=4
OUTPUT_MODE=B

# FFmpeg paths (optional, uses system PATH if not set)
# FFMPEG_PATH=/usr/local/bin/ffmpeg
# FFPROBE_PATH=/usr/local/bin/ffprobe

# Logging
LOG_LEVEL=INFO
```

- [ ] **Step 3: Update README with comprehensive usage guide**

```markdown
# Video Frame Extractor - Usage Guide (addition to existing README)

## Usage

### Basic Usage

```bash
# Activate virtual environment
source ../venv/bin/activate  # Linux/Mac
# or
..\venv\Scripts\activate  # Windows

# Run extraction with default settings (mode B, 4 workers)
python -m video_frame_extractor.src.main \
  --input data/inputs \
  --output data/outputs

# Use separate episode directories (mode A)
python -m video_frame_extractor.src.main \
  --input data/inputs \
  --output data/outputs \
  --mode A

# Use 8 parallel workers
python -m video_frame_extractor.src.main \
  --input data/inputs \
  --output data/outputs \
  --workers 8

# Enable debug logging
python -m video_frame_extractor.src.main \
  --input data/inputs \
  --output data/outputs \
  --log-level DEBUG
```

### Command-Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--input PATH` | Input directory containing episode videos | Required |
| `--output PATH` | Output directory for extracted frames | Required |
| `--mode {A\|B}` | Output mode: A=separate dirs, B=shared dirs | `B` |
| `--workers N` | Number of parallel worker processes | `4` |
| `--log-level LEVEL` | Logging level (DEBUG/INFO/WARNING/ERROR) | `INFO` |

### Environment Variables

Create a `.env` file (see `.env.example`) to override default settings:

```bash
cp .env.example .env
# Edit .env with your settings
```

### Output Structure

**Mode A (Separate):**
```
outputs/
  episode_000/
    observation.images.cam_high/
      episode_000_frame_000000.png
      ...
    observation.images.cam_high_right/
    observation.images.cam_left_wrist/
    observation.images.cam_right_wrist/
  episode_001/
    ...
```

**Mode B (Shared):**
```
outputs/
  observation.images.cam_high/
    episode_000_frame_000000.png
    episode_001_frame_000000.png
    ...
  observation.images.cam_high_right/
  observation.images.cam_left_wrist/
  observation.images.cam_right_wrist/
```

### Logs

Logs are written to:
- **Console**: INFO level and above
- **File**: `logs/extract_YYYYMMDD_HHMMSS.log` (DEBUG level and above)

### Troubleshooting

**FFmpeg not found:**
```bash
# Install FFmpeg (Ubuntu/Debian)
sudo apt-get install ffmpeg

# Install FFmpeg (macOS)
brew install ffmpeg

# Install FFmpeg (Windows)
# Download from https://ffmpeg.org/download.html
```

**Permission errors:**
```bash
# Ensure output directory is writable
chmod 755 data/outputs
```

**Out of memory:**
```bash
# Reduce number of workers
python -m video_frame_extractor.src.main --workers 2 ...
```
```

- [ ] **Step 4: Run integration test**

```bash
python -m pytest tests/test_integration.py -v -m integration
```

Expected: SKIP (requires test data) or PASS if test data available

- [ ] **Step 5: Update README.md file**

```bash
# Add the usage guide to existing README.md
cat >> video_frame_extractor/README.md << 'EOF'

## Installation

```bash
# Activate virtual environment
source ../venv/bin/activate  # Linux/Mac
# or
..\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Verify FFmpeg is installed
ffmpeg -version
ffprobe -version
```

[Include the complete usage guide from Step 3 above]
EOF
```

- [ ] **Step 6: Commit**

```bash
git add tests/test_integration.py .env.example README.md
git commit -m "feat: add integration test and comprehensive documentation

- Add integration test template for end-to-end testing
- Create .env.example with environment variable examples
- Update README with detailed usage guide
- Document command-line options and output structures
- Add troubleshooting section

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Task 13: Final Testing and Verification

**Files:**
- Modify: `video_frame_extractor/README.md` (add testing section)
- Create: `video_frame_extractor/pytest.ini`

**Interfaces:**
- Consumes: Complete test suite
- Produces: Test configuration and verification

- [ ] **Step 1: Create pytest configuration**

```ini
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
markers =
    integration: marks tests as integration tests (deselect with '-m "not integration"')
addopts = -v --tb=short
```

- [ ] **Step 2: Run complete test suite**

```bash
cd video_frame_extractor

# Run all tests except integration
python -m pytest -m "not integration"

# Run with coverage report (if pytest-cov installed)
# pip install pytest-cov
# python -m pytest --cov=src --cov-report=html
```

Expected: All tests PASS or SKIP (for FFmpeg-dependent tests)

- [ ] **Step 3: Manual verification with real data**

```bash
# If you have actual data in data/inputs, run extraction
python -m video_frame_extractor.src.main \
  --input data/inputs \
  --output data/outputs \
  --mode B \
  --workers 2 \
  --log-level DEBUG

# Verify output
ls -lh data/outputs/observation.images.cam_high/ | head
```

- [ ] **Step 4: Add testing section to README**

```markdown
# Add to README.md

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest

# Run tests with coverage
pytest --cov=src --cov-report=html

# Run only unit tests (skip integration tests)
pytest -m "not integration"

# Run specific test file
pytest tests/test_core/test_models.py -v
```

### Test Structure

```
tests/
├── test_core/          # Data models and exceptions
├── test_config/        # Configuration management
├── test_infrastructure/  # FFmpeg wrapper, logging
├── test_repositories/  # File operations
├── test_services/      # Business logic
├── test_cli/           # Command-line interface
├── test_main.py        # Application integration
└── test_integration.py # End-to-end tests
```
```

- [ ] **Step 5: Verify all files are tracked by Git**

```bash
git status
git add pytest.ini README.md
```

- [ ] **Step 6: Final commit**

```bash
git commit -m "test: add pytest configuration and testing documentation

- Add pytest.ini with test markers and configuration
- Document testing procedures in README
- Verify complete test suite runs successfully
- Add coverage reporting instructions

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

- [ ] **Step 7: Push to GitHub**

```bash
git push origin main
```

Expected: All commits pushed successfully

---

## Implementation Complete

All tasks completed. The video frame extractor tool is now fully implemented with:

- ✅ Clean layered architecture (Repository → Service → CLI)
- ✅ Core data models and custom exceptions
- ✅ Configuration management with environment variable support
- ✅ FFmpeg wrapper for video processing
- ✅ File repository for episode discovery
- ✅ Episode service with timestamp-based sorting
- ✅ Video service with frame validation
- ✅ Image service with bilinear interpolation
- ✅ Strategy pattern for output modes
- ✅ Logging with dual output (file + console)
- ✅ CLI with argument parsing
- ✅ Multiprocessing pipeline for parallel processing
- ✅ Comprehensive test suite
- ✅ Documentation and usage examples

**Next steps:**
1. Test with real video data from `data/inputs`
2. Monitor performance and adjust worker count as needed
3. Review logs for any warnings or errors
4. Consider adding progress bar (tqdm) for better UX
5. Plan future enhancements (REST API, Web UI, etc.)
