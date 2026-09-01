# Video Frame Extractor - Design Documentation

## Overview

The Video Frame Extractor is a Python application designed to process H.264 video files from the VLA inference team and extract frames at their native frame rate for use by simulation teams. The system follows Domain-Driven Design (DDD) principles with a clean, layered architecture emphasizing separation of concerns, testability, and maintainability.

## Architecture

### Architectural Layers

The application follows a four-layer architecture:

```
┌─────────────────────────────────────────┐
│         CLI Layer (Presentation)        │
│     - Command parsing                   │
│     - Argument validation               │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│         Service Layer (Application)      │
│     - Orchestrator                      │
│     - Episode Service                   │
│     - Video Service                     │
│     - Image Service                     │
│     - Output Strategy                   │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│      Domain Layer (Business Logic)      │
│     - Models (Episode, VideoInfo, etc)  │
│     - Exceptions                        │
│     - Value Objects                     │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│    Infrastructure Layer (External)      │
│     - FFmpeg Wrapper                    │
│     - File Repository                   │
│     - Logger                            │
└─────────────────────────────────────────┘
```

### Layer Responsibilities

#### 1. CLI Layer (`src/cli/`)
- **Purpose**: Handle user interaction and input validation
- **Components**:
  - `commands.py`: Argument parsing and validation
- **Dependencies**: None (only depends on standard library)

#### 2. Service Layer (`src/services/`)
- **Purpose**: Coordinate business operations and workflows
- **Components**:
  - `orchestrator.py`: Main workflow coordinator
  - `episode_service.py`: Episode discovery and management
  - `video_service.py`: Video analysis and frame extraction
  - `image_service.py`: Image resizing operations
  - `output_strategy.py`: Output path generation strategies
- **Dependencies**: Domain models, Infrastructure services

#### 3. Domain Layer (`src/core/`)
- **Purpose**: Define business entities and rules
- **Components**:
  - `models.py`: Core data models (Episode, VideoInfo, etc.)
  - `exceptions.py`: Domain-specific exceptions
- **Dependencies**: None (pure business logic)

#### 4. Infrastructure Layer (`src/infrastructure/`, `src/repositories/`)
- **Purpose**: Interface with external systems and tools
- **Components**:
  - `ffmpeg_wrapper.py`: FFmpeg command execution
  - `file_repository.py`: Filesystem operations
  - `logger.py`: Logging configuration
- **Dependencies**: External tools (FFmpeg), file system

### Configuration Layer (`src/config/`)
- **Purpose**: Centralize application settings
- **Components**:
  - `settings.py`: Environment-based configuration using Pydantic

## Core Components

### 1. Orchestrator
**File**: `src/services/orchestrator.py`

The Orchestrator is the main workflow coordinator that implements the complete frame extraction pipeline:

```python
Pipeline Flow:
1. Discover episodes (via EpisodeService)
2. For each episode:
   a. Analyze video metadata (via VideoService)
   b. Validate frame counts across cameras
   c. Create output directory structure
   d. Extract and resize frames for each camera
3. Return processing results
```

**Key Responsibilities**:
- Coordinate service interactions
- Manage processing workflow
- Handle errors and collect results
- Ensure data consistency

### 2. Episode Service
**File**: `src/services/episode_service.py`

Handles episode discovery and metadata extraction:

```python
Episode Discovery Flow:
1. Scan input directory for episode folders
2. Parse episode directory names (episode_XXX)
3. Find session directories (session_YYYYMMDD_HHMMSS)
4. Extract session timestamps
5. Build camera sets (4 cameras per episode)
6. Filter incomplete episodes
7. Sort by timestamp
8. Reassign sequential IDs (0, 1, 2, ...)
```

**Key Responsibilities**:
- Directory scanning and parsing
- Timestamp extraction and sorting
- Camera file validation
- Episode ID assignment

### 3. Video Service
**File**: `src/services/video_service.py`

Manages video analysis and frame extraction:

```python
Video Processing Flow:
1. Probe video metadata (resolution, fps, frame count)
2. Validate frame counts across cameras
3. Extract all frames at native frame rate
```

**Key Responsibilities**:
- Video metadata retrieval (via FFmpeg)
- Frame count validation
- Frame extraction orchestration
- Warning generation for inconsistencies

### 4. Image Service
**File**: `src/services/image_service.py`

Handles image resizing operations:

```python
Image Processing Flow:
1. Read extracted frames from temporary directory
2. Resize to target dimensions (224×224)
3. Use bilinear interpolation
4. Save to output paths
```

**Key Responsibilities**:
- Batch image resizing
- Maintain aspect ratio consistency
- Optimize memory usage

### 5. Output Strategy Pattern
**File**: `src/services/output_strategy.py`

Implements two output modes using the Strategy pattern:

**Mode A (Separate)**: Each episode has independent camera directories
```
output/
  episode_000/
    observation.images.cam_high/
      frame_000000.png
    observation.images.cam_high_right/
    ...
  episode_001/
    ...
```

**Mode B (Shared)**: All episodes share camera directories
```
output/
  observation.images.cam_high/
    episode_000_frame_000000.png
    episode_001_frame_000000.png
    ...
  observation.images.cam_high_right/
  ...
```

**Benefits**:
- Easy to add new output modes
- Decouples path generation from business logic
- Testable in isolation

### 6. File Repository
**File**: `src/repositories/file_repository.py`

Abstracts filesystem operations:

**Key Responsibilities**:
- Episode directory scanning
- Output directory creation
- Path validation
- File system abstraction for testability

### 7. FFmpeg Wrapper
**File**: `src/infrastructure/ffmpeg_wrapper.py`

Encapsulates FFmpeg command execution:

**Key Operations**:
- `probe_video()`: Extract video metadata using ffprobe
- `extract_frames()`: Extract frames at native frame rate

**Benefits**:
- Command construction abstraction
- Error handling and validation
- Easy to mock for testing

## Data Models

### Core Domain Models

```python
@dataclass
class VideoInfo:
    """Video file metadata."""
    path: Path
    width: int
    height: int
    fps: float
    frame_count: int
    duration: Optional[float]

@dataclass
class CameraSet:
    """Four-camera configuration for an episode."""
    cam_high: Path
    cam_high_right: Path
    cam_left_wrist: Path
    cam_right_wrist: Path

@dataclass
class EpisodeMetadata:
    """Complete episode information."""
    episode_id: int
    original_path: Path
    session_timestamp: datetime
    cameras: CameraSet
    video_infos: Optional[Dict[str, VideoInfo]]

@dataclass
class ProcessingResult:
    """Result of processing an episode."""
    episode_id: int
    success: bool
    frames_extracted: int
    warnings: List[str]
    errors: List[str]
    processing_time: float

@dataclass
class ValidationResult:
    """Result of video validation."""
    is_valid: bool
    min_frame_count: int
    warnings: List[str]
    errors: List[str]
```

### Enumerations

```python
class OutputMode(str, Enum):
    """Output directory modes."""
    SEPARATE = "A"  # Per-episode directories
    SHARED = "B"    # Shared camera directories
```

## Design Patterns

### 1. Dependency Injection
All services receive their dependencies through constructor injection, enabling:
- Easy testing with mocks
- Loose coupling between components
- Clear dependency graph
- Configuration flexibility

Example:
```python
def wire_dependencies(mode: str) -> Tuple[Orchestrator, Settings]:
    settings = Settings()
    ffmpeg = FFmpegWrapper(...)
    file_repo = FileRepository(settings)
    episode_service = EpisodeService(file_repo, ...)
    video_service = VideoService(ffmpeg)
    image_service = ImageService(...)
    output_strategy = OutputStrategyFactory.create(mode, settings)
    
    orchestrator = Orchestrator(
        episode_service,
        video_service,
        image_service,
        file_repo,
        output_strategy
    )
    return orchestrator, settings
```

### 2. Strategy Pattern
Output path generation uses the Strategy pattern to support multiple output modes:

```python
class OutputStrategy(ABC):
    @abstractmethod
    def get_output_path(
        self,
        episode_id: int,
        camera_name: str,
        frame_id: int,
        output_dir: Path
    ) -> Path:
        pass

class SeparateOutputStrategy(OutputStrategy):
    """Mode A implementation"""
    
class SharedOutputStrategy(OutputStrategy):
    """Mode B implementation"""

class OutputStrategyFactory:
    @staticmethod
    def create(mode: str, settings: Settings) -> OutputStrategy:
        if mode == "A":
            return SeparateOutputStrategy(settings)
        elif mode == "B":
            return SharedOutputStrategy(settings)
```

### 3. Repository Pattern
File system operations are abstracted through the Repository pattern:

```python
class FileRepository:
    def scan_episodes(self, input_dir: Path) -> List[Path]:
        """Scan for episode directories."""
        
    def create_output_structure(
        self,
        output_dir: Path,
        mode: OutputMode,
        episode_id: int
    ) -> None:
        """Create output directory structure."""
```

Benefits:
- Decouples business logic from file system
- Enables easy mocking in tests
- Centralizes file operations

### 4. Service Layer Pattern
Business logic is organized into focused services with single responsibilities:

- **EpisodeService**: Episode discovery and parsing
- **VideoService**: Video analysis and extraction
- **ImageService**: Image processing
- **Orchestrator**: Workflow coordination

Benefits:
- Clear separation of concerns
- Reusable business operations
- Easy to test in isolation

## Error Handling

### Exception Hierarchy

```python
class VideoProcessingError(Exception):
    """Base exception for video processing errors."""

class FFmpegError(VideoProcessingError):
    """FFmpeg command execution failures."""

class VideoValidationError(VideoProcessingError):
    """Video validation failures."""

class FileSystemError(VideoProcessingError):
    """File system operation failures."""
```

### Error Handling Strategy

1. **Infrastructure Layer**: Raise specific exceptions (FFmpegError, FileSystemError)
2. **Service Layer**: Catch and handle errors, convert to warnings/errors in results
3. **Orchestrator**: Collect all errors and warnings, continue processing other episodes
4. **Main Entry Point**: Log errors and return appropriate exit codes

This approach ensures:
- No silent failures
- Graceful degradation
- Complete error reporting
- Recovery when possible

## Testing Strategy

### Test Organization

```
tests/
  test_cli/           # CLI argument parsing tests
  test_config/        # Configuration tests
  test_core/          # Domain model tests
  test_infrastructure/# FFmpeg wrapper, repository tests
  test_repositories/  # File repository tests
  test_services/      # Service layer tests
  test_integration.py # End-to-end integration tests
  test_main.py        # Main entry point tests
```

### Test Types

1. **Unit Tests**: Test individual components in isolation
   - Mock all dependencies
   - Fast execution
   - High coverage

2. **Integration Tests**: Test component interactions
   - Use temporary directories
   - Mock only external tools (FFmpeg)
   - Verify workflows

3. **Validation Tests**: Test with realistic data
   - Validate error handling
   - Test edge cases
   - Verify constraints

### Testing Principles

- **DRY**: Reusable fixtures and test utilities
- **YAGNI**: Test only what's needed
- **TDD**: Tests written before or alongside implementation
- **Isolation**: Tests don't depend on each other
- **Clarity**: Descriptive test names and clear assertions

## Configuration Management

### Settings System

Configuration is managed through Pydantic BaseSettings:

```python
class Settings(BaseSettings):
    # Camera configuration
    CAMERA_NAMES: Tuple[str, ...] = (
        "cam_high",
        "cam_high_right",
        "cam_left_wrist",
        "cam_right_wrist"
    )
    
    # Processing parameters
    TARGET_SIZE: Tuple[int, int] = (224, 224)
    MAX_WORKERS: int = 8
    
    # Tool paths
    FFMPEG_PATH: Optional[str] = None
    FFPROBE_PATH: Optional[str] = None
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"
```

Benefits:
- Environment variable support
- Type validation
- Default values
- Centralized configuration

## Performance Considerations

### Current Implementation

1. **Sequential Episode Processing**: Episodes are processed one at a time
2. **Temporary Storage**: Frames extracted to temp directory before resizing
3. **Batch Processing**: Images resized in batches for efficiency

### Future Optimization Opportunities

1. **Parallel Episode Processing**: Process multiple episodes concurrently
2. **Streaming Pipeline**: Extract and resize frames in a streaming fashion
3. **GPU Acceleration**: Use GPU for image resizing
4. **Incremental Processing**: Skip already-processed episodes

## Extension Points

The architecture is designed for extensibility:

1. **New Output Modes**: Implement `OutputStrategy` interface
2. **New Camera Configurations**: Update `Settings.CAMERA_NAMES`
3. **Additional Validation**: Extend `VideoService.validate_frame_counts()`
4. **Custom Image Processing**: Extend `ImageService`
5. **Alternative Storage**: Implement new repository classes

## Dependencies

### Core Dependencies
- **Python 3.8+**: Language runtime
- **Pydantic**: Configuration and validation
- **Pillow**: Image processing
- **FFmpeg**: Video processing (external tool)

### Development Dependencies
- **pytest**: Testing framework
- **pytest-cov**: Coverage reporting
- **mypy**: Type checking
- **black**: Code formatting

## Design Principles Applied

### SOLID Principles

1. **Single Responsibility**: Each service has one focused purpose
2. **Open/Closed**: Strategy pattern allows extension without modification
3. **Liskov Substitution**: Output strategies are interchangeable
4. **Interface Segregation**: Services expose only necessary methods
5. **Dependency Inversion**: Depend on abstractions (Strategy, Repository)

### Additional Principles

- **DRY (Don't Repeat Yourself)**: Shared logic in reusable services
- **YAGNI (You Aren't Gonna Need It)**: Only implement required features
- **KISS (Keep It Simple)**: Simple, clear implementations
- **Separation of Concerns**: Clear layer boundaries
- **Testability**: All components easily testable

## Conclusion

The Video Frame Extractor demonstrates a clean, maintainable architecture following industry best practices. The layered design, use of established patterns, and comprehensive testing ensure the system is robust, extensible, and easy to understand.
