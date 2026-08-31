# Video Frame Extractor - 设计文档

**文档版本**: 1.0  
**创建日期**: 2026-08-31  
**作者**: Claude Code  
**状态**: 待审核

## 1. 项目概述

### 1.1 背景

VLA推理团队提供了H.264格式的机器人操作视频数据，仿真团队需要将这些视频分解为帧图像用于仿真训练。视频数据包含四路相机（cam_high, cam_high_right, cam_left_wrist, cam_right_wrist），需要按原始帧率提取所有帧并缩放到224×224尺寸。

### 1.2 目标

设计并实现一个高性能、可扩展的视频帧提取工具，具备以下特性：
- 自动检测并按原始帧率提取视频帧
- 支持多进程并行处理，适合大规模数据集（数百个episode）
- 提供完善的错误处理和日志系统
- 采用后端最佳实践，便于未来扩展Web界面

### 1.3 技术栈

- **语言**: Python 3.8+
- **视频处理**: FFmpeg/FFprobe
- **图像处理**: Pillow (PIL)
- **数据验证**: Pydantic
- **并发**: multiprocessing
- **配置管理**: pydantic-settings

## 2. 功能需求

### 2.1 输入要求

**输入数据结构（实际）：**
```
data/inputs/
  └── 20260824/                                              # 日期
      └── r1pro_172_18_20_179/                               # 机器人ID
          └── upright/                                       # 任务类型
              └── failure/                                   # 结果(success/failure)
                  └── trial_01/                              # Trial编号
                      └── session_20260824_143829/           # Session（含时间戳）
                          └── closeloop/                     # 控制模式
                              └── grasp_the_upright-handle_treatment_cart_/  # 任务名称
                                  └── episode_092/           # Episode编号
                                      ├── cam_high.h264
                                      ├── cam_high.ts
                                      ├── cam_high_right.h264
                                      ├── cam_high_right.ts
                                      ├── cam_left_wrist.h264
                                      ├── cam_left_wrist.ts
                                      ├── cam_right_wrist.h264
                                      ├── cam_right_wrist.ts
                                      ├── state.bin
                                      └── state.ts
```

**输入文件说明：**
- **视频文件**：四路相机的H.264格式（`*.h264`）
  - cam_high：俯视相机
  - cam_high_right：右上方相机
  - cam_left_wrist：左腕相机
  - cam_right_wrist：右腕相机
- **时间戳文件**：对应的`.ts`文件（工具不处理）
- **状态文件**：`state.bin`和`state.ts`（工具不处理）
- 原始分辨率：1920×1536
- 原始帧率：可变（实测约25fps）

### 2.2 输出要求

**输出模式A - 每个episode独立目录：**
```
data/outputs/
  └── episode_000/
      ├── observation.images.cam_high/
      │   ├── episode_000_frame_000000.png
      │   ├── episode_000_frame_000001.png
      │   └── ...
      ├── observation.images.cam_high_right/
      ├── observation.images.cam_left_wrist/
      └── observation.images.cam_right_wrist/
```

**输出模式B - 共享相机目录：**
```
data/outputs/
  ├── observation.images.cam_high/
  │   ├── episode_000_frame_000000.png
  │   ├── episode_000_frame_000001.png
  │   ├── episode_001_frame_000000.png
  │   └── ...
  ├── observation.images.cam_high_right/
  ├── observation.images.cam_left_wrist/
  └── observation.images.cam_right_wrist/
```

**输出规格：**
- 格式：PNG
- 尺寸：224×224（RGB）
- 缩放方式：双线性插值（直接拉伸，与VLA训练预处理一致）
- 文件名：`episode_{episode_id:03d}_frame_{frame_id:06d}.png`

### 2.3 处理规则

1. **Episode排序**：按session时间戳升序排序，重新编号为000, 001, 002...
2. **过滤规则**：忽略没有完整四路相机视频的episode
3. **帧率处理**：自动检测每个视频的实际帧率，按原始帧率提取所有帧
4. **帧数一致性**：
   - 四路相机帧数必须一致
   - 若不一致，发出警告并以最短视频的帧数为准
5. **错误处理**：
   - Episode级错误：跳过该episode，继续处理其他
   - 致命错误：停止整个程序

## 3. 系统架构

### 3.1 分层架构

采用经典的分层架构，确保职责分离和可维护性：

```
┌─────────────────────────────────────┐
│         CLI / API Layer             │  命令行界面 / REST API（未来）
├─────────────────────────────────────┤
│         Service Layer               │  业务逻辑层
│  - EpisodeService                   │
│  - VideoService                     │
│  - ImageService                     │
├─────────────────────────────────────┤
│       Repository Layer              │  数据访问层
│  - FileRepository                   │
│  - VideoRepository                  │
├─────────────────────────────────────┤
│     Infrastructure Layer            │  基础设施层
│  - FFmpegWrapper                    │
│  - Logger                           │
│  - TaskQueue                        │
└─────────────────────────────────────┘
```

### 3.2 目录结构

```
video_frame_extractor/
├── data/                           # 数据目录（Git忽略）
│   ├── inputs/                     # 输入视频
│   └── outputs/                    # 输出帧图像
├── docs/                           # 文档
│   └── specs/                      # 设计文档
├── logs/                           # 日志文件
├── src/
│   ├── main.py                     # 应用入口
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py             # 配置管理
│   ├── core/
│   │   ├── __init__.py
│   │   ├── models.py               # 数据模型
│   │   └── exceptions.py           # 自定义异常
│   ├── services/                   # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── episode_service.py      # Episode扫描和管理
│   │   ├── video_service.py        # 视频处理服务
│   │   └── image_service.py        # 图像处理服务
│   ├── repositories/               # 数据访问层
│   │   ├── __init__.py
│   │   ├── file_repository.py      # 文件系统操作
│   │   └── video_repository.py     # 视频文件访问
│   ├── infrastructure/             # 基础设施层
│   │   ├── __init__.py
│   │   ├── ffmpeg_wrapper.py       # FFmpeg封装
│   │   ├── logger.py               # 日志工具
│   │   └── task_queue.py           # 任务队列（多进程）
│   ├── api/                        # API层（为前端预留）
│   │   ├── __init__.py
│   │   ├── schemas.py              # 请求/响应模型
│   │   └── handlers.py             # 处理器
│   └── cli/                        # 命令行接口
│       ├── __init__.py
│       └── commands.py             # CLI命令
├── tests/                          # 单元测试
│   ├── __init__.py
│   ├── test_services/
│   ├── test_repositories/
│   └── test_infrastructure/
├── .gitignore
├── README.md
└── requirements.txt
```

### 3.3 设计模式应用

#### 3.3.1 Repository Pattern（仓储模式）

**目的**：抽象数据访问逻辑，使业务层不依赖具体的存储实现。

```python
# repositories/file_repository.py
class FileRepository:
    """文件系统仓储"""
    
    def scan_episodes(self, root_path: Path) -> List[Path]:
        """扫描所有episode目录"""
        pass
    
    def create_output_directory(self, path: Path, mode: OutputMode):
        """创建输出目录结构"""
        pass
```

#### 3.3.2 Service Layer Pattern（服务层模式）

**目的**：封装业务逻辑，提供清晰的业务接口。

```python
# services/episode_service.py
class EpisodeService:
    """Episode管理服务"""
    
    def __init__(self, file_repo: FileRepository):
        self.file_repo = file_repo
    
    def discover_episodes(self, input_dir: Path) -> List[EpisodeMetadata]:
        """发现并排序所有episode"""
        pass
    
    def validate_episode(self, episode: EpisodeMetadata) -> ValidationResult:
        """验证episode的完整性"""
        pass
```

#### 3.3.3 Factory Pattern（工厂模式）

**目的**：根据配置创建不同类型的对象。

```python
# services/output_factory.py
class OutputStrategyFactory:
    """输出策略工厂"""
    
    @staticmethod
    def create(mode: OutputMode) -> OutputStrategy:
        if mode == OutputMode.SEPARATE:
            return SeparateDirectoryStrategy()
        elif mode == OutputMode.SHARED:
            return SharedDirectoryStrategy()
```

#### 3.3.4 Strategy Pattern（策略模式）

**目的**：封装算法变体，使其可互换。

```python
# services/output_strategy.py
class OutputStrategy(ABC):
    """输出策略抽象基类"""
    
    @abstractmethod
    def get_output_path(self, episode_id: int, camera: str, 
                       frame_id: int) -> Path:
        pass

class SeparateDirectoryStrategy(OutputStrategy):
    """模式A：每个episode独立目录"""
    pass

class SharedDirectoryStrategy(OutputStrategy):
    """模式B：共享相机目录"""
    pass
```

#### 3.3.5 Observer Pattern（观察者模式）

**目的**：解耦进度监控和业务逻辑。

```python
# infrastructure/progress_observer.py
class ProgressObserver(ABC):
    """进度观察者抽象基类"""
    
    @abstractmethod
    def on_episode_start(self, episode_id: int):
        pass
    
    @abstractmethod
    def on_episode_complete(self, result: ProcessingResult):
        pass

class ConsoleProgressObserver(ProgressObserver):
    """终端进度显示"""
    pass

class LogProgressObserver(ProgressObserver):
    """日志记录"""
    pass
```

#### 3.3.6 Dependency Injection（依赖注入）

**目的**：提高可测试性和灵活性。

```python
# main.py
class Application:
    """应用主类"""
    
    def __init__(self):
        # 构建依赖图
        self.settings = Settings()
        self.logger = setup_logger(self.settings)
        
        # Repository层
        self.file_repo = FileRepository(self.settings)
        self.video_repo = VideoRepository(FFmpegWrapper())
        
        # Service层
        self.episode_service = EpisodeService(self.file_repo)
        self.video_service = VideoService(self.video_repo)
        self.image_service = ImageService(self.settings)
        
        # Infrastructure层
        self.task_queue = TaskQueue(max_workers=self.settings.MAX_WORKERS)
```

## 4. 核心组件设计

### 4.1 数据模型 (core/models.py)

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime
from enum import Enum

class OutputMode(str, Enum):
    """输出模式"""
    SEPARATE = "A"  # 每个episode独立目录
    SHARED = "B"    # 共享相机目录

@dataclass
class VideoInfo:
    """视频元信息"""
    path: Path
    width: int
    height: int
    fps: float
    frame_count: int
    duration: Optional[float]

@dataclass
class CameraSet:
    """四路相机视频集合"""
    cam_high: Path
    cam_high_right: Path
    cam_left_wrist: Path
    cam_right_wrist: Path
    
    def to_dict(self) -> Dict[str, Path]:
        return {
            'cam_high': self.cam_high,
            'cam_high_right': self.cam_high_right,
            'cam_left_wrist': self.cam_left_wrist,
            'cam_right_wrist': self.cam_right_wrist
        }
    
    def is_complete(self) -> bool:
        """检查四路相机是否完整"""
        return all(
            path.exists() 
            for path in [self.cam_high, self.cam_high_right, 
                        self.cam_left_wrist, self.cam_right_wrist]
        )

@dataclass
class EpisodeMetadata:
    """Episode元数据"""
    episode_id: int                     # 重新分配的编号
    original_path: Path                 # 原始路径
    session_timestamp: datetime         # Session时间戳
    cameras: CameraSet                  # 四路相机文件
    video_infos: Optional[Dict[str, VideoInfo]] = None

@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    min_frame_count: int
    warnings: List[str]
    errors: List[str]

@dataclass
class ProcessingResult:
    """处理结果"""
    episode_id: int
    success: bool
    frames_extracted: int
    warnings: List[str]
    errors: List[str]
    processing_time: float
```

### 4.2 自定义异常 (core/exceptions.py)

```python
class VideoFrameExtractorException(Exception):
    """基础异常类"""
    pass

class FFmpegNotFoundError(VideoFrameExtractorException):
    """FFmpeg未找到"""
    pass

class VideoCorruptedError(VideoFrameExtractorException):
    """视频文件损坏"""
    pass

class InsufficientDiskSpaceError(VideoFrameExtractorException):
    """磁盘空间不足"""
    pass

class InvalidConfigurationError(VideoFrameExtractorException):
    """配置错误"""
    pass
```

### 4.3 配置管理 (config/settings.py)

```python
from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional, Tuple

class Settings(BaseSettings):
    """应用配置"""
    
    # 路径配置
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    INPUT_DIR: Path = DATA_DIR / "inputs"
    OUTPUT_DIR: Path = DATA_DIR / "outputs"
    LOG_DIR: Path = BASE_DIR / "logs"
    
    # 处理配置
    TARGET_SIZE: Tuple[int, int] = (224, 224)
    IMAGE_FORMAT: str = "PNG"
    MAX_WORKERS: int = 4
    OUTPUT_MODE: str = "B"
    
    # FFmpeg配置
    FFMPEG_PATH: Optional[str] = None
    FFPROBE_PATH: Optional[str] = None
    FFMPEG_QUALITY: int = 1  # 1-31, 1是最高质量
    
    # 相机配置
    CAMERA_NAMES: Tuple[str, ...] = (
        "cam_high",
        "cam_high_right",
        "cam_left_wrist",
        "cam_right_wrist"
    )
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# 单例配置实例
settings = Settings()
```

### 4.4 FFmpeg封装 (infrastructure/ffmpeg_wrapper.py)

```python
import subprocess
import json
from pathlib import Path
from typing import Optional
from core.models import VideoInfo
from core.exceptions import FFmpegNotFoundError, VideoCorruptedError

class FFmpegWrapper:
    """FFmpeg工具封装"""
    
    def __init__(self, ffmpeg_path: Optional[str] = None, 
                 ffprobe_path: Optional[str] = None):
        self.ffmpeg = ffmpeg_path or "ffmpeg"
        self.ffprobe = ffprobe_path or "ffprobe"
        self._verify_installation()
    
    def _verify_installation(self):
        """验证FFmpeg是否可用"""
        try:
            subprocess.run([self.ffmpeg, "-version"], 
                         capture_output=True, check=True)
            subprocess.run([self.ffprobe, "-version"], 
                         capture_output=True, check=True)
        except FileNotFoundError:
            raise FFmpegNotFoundError(
                "FFmpeg/FFprobe not found. Please install FFmpeg."
            )
    
    def get_video_info(self, video_path: Path) -> VideoInfo:
        """获取视频元信息"""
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
                                  check=True, text=True)
            data = json.loads(result.stdout)
            stream = data['streams'][0]
            
            # 解析帧率
            fps_parts = stream['avg_frame_rate'].split('/')
            fps = float(fps_parts[0]) / float(fps_parts[1])
            
            return VideoInfo(
                path=video_path,
                width=int(stream['width']),
                height=int(stream['height']),
                fps=fps,
                frame_count=int(stream.get('nb_read_frames', 0)),
                duration=float(stream.get('duration', 0)) if 'duration' in stream else None
            )
        except subprocess.CalledProcessError:
            raise VideoCorruptedError(f"Cannot read video: {video_path}")
    
    def extract_frames(self, video_path: Path, output_pattern: str, 
                      quality: int = 1) -> int:
        """
        提取视频所有帧
        
        Args:
            video_path: 视频文件路径
            output_pattern: 输出文件名模式，如 "frame_%06d.png"
            quality: 输出质量 (1-31, 1最高)
        
        Returns:
            提取的帧数
        """
        cmd = [
            self.ffmpeg,
            "-i", str(video_path),
            "-q:v", str(quality),
            output_pattern
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True)
            # 统计生成的文件数
            output_dir = Path(output_pattern).parent
            return len(list(output_dir.glob("*.png")))
        except subprocess.CalledProcessError as e:
            raise VideoCorruptedError(
                f"Failed to extract frames from {video_path}: {e.stderr}"
            )
```

### 4.5 Episode服务 (services/episode_service.py)

```python
from pathlib import Path
from typing import List
from datetime import datetime
import re
from core.models import EpisodeMetadata, CameraSet
from repositories.file_repository import FileRepository

class EpisodeService:
    """Episode管理服务"""
    
    def __init__(self, file_repo: FileRepository, camera_names: tuple):
        self.file_repo = file_repo
        self.camera_names = camera_names
    
    def discover_episodes(self, input_dir: Path) -> List[EpisodeMetadata]:
        """
        发现并排序所有episode
        
        Returns:
            按session时间戳排序的episode列表，已重新编号
        """
        episode_dirs = self.file_repo.scan_episodes(input_dir)
        
        # 解析并过滤
        episodes = []
        for ep_dir in episode_dirs:
            try:
                metadata = self._parse_episode(ep_dir)
                if metadata and metadata.cameras.is_complete():
                    episodes.append(metadata)
            except Exception as e:
                # 记录日志但继续处理
                print(f"Warning: Failed to parse {ep_dir}: {e}")
        
        # 按时间戳排序
        episodes.sort(key=lambda x: x.session_timestamp)
        
        # 重新分配编号
        for idx, episode in enumerate(episodes):
            episode.episode_id = idx
        
        return episodes
    
    def _parse_episode(self, episode_dir: Path) -> Optional[EpisodeMetadata]:
        """解析episode目录"""
        # 提取session时间戳
        session_match = re.search(
            r'session_(\d{8}_\d{6})', 
            str(episode_dir)
        )
        if not session_match:
            return None
        
        timestamp_str = session_match.group(1)
        session_timestamp = datetime.strptime(
            timestamp_str, 
            "%Y%m%d_%H%M%S"
        )
        
        # 查找四路相机文件
        cameras = CameraSet(
            cam_high=episode_dir / "cam_high.h264",
            cam_high_right=episode_dir / "cam_high_right.h264",
            cam_left_wrist=episode_dir / "cam_left_wrist.h264",
            cam_right_wrist=episode_dir / "cam_right_wrist.h264"
        )
        
        return EpisodeMetadata(
            episode_id=-1,  # 临时编号，后续会重新分配
            original_path=episode_dir,
            session_timestamp=session_timestamp,
            cameras=cameras
        )
```

### 4.6 视频处理服务 (services/video_service.py)

```python
from pathlib import Path
from typing import Dict
from core.models import VideoInfo, ValidationResult, CameraSet
from infrastructure.ffmpeg_wrapper import FFmpegWrapper

class VideoService:
    """视频处理服务"""
    
    def __init__(self, ffmpeg: FFmpegWrapper):
        self.ffmpeg = ffmpeg
    
    def analyze_cameras(self, cameras: CameraSet) -> Dict[str, VideoInfo]:
        """分析四路相机视频信息"""
        video_infos = {}
        for camera_name, video_path in cameras.to_dict().items():
            info = self.ffmpeg.get_video_info(video_path)
            video_infos[camera_name] = info
        return video_infos
    
    def validate_frame_counts(self, video_infos: Dict[str, VideoInfo]) -> ValidationResult:
        """
        验证四路相机帧数一致性
        
        Returns:
            ValidationResult包含是否有效、最小帧数、警告信息
        """
        frame_counts = {
            name: info.frame_count 
            for name, info in video_infos.items()
        }
        
        min_count = min(frame_counts.values())
        max_count = max(frame_counts.values())
        
        warnings = []
        if min_count != max_count:
            warnings.append(
                f"Frame count mismatch: {frame_counts}. "
                f"Will use minimum: {min_count}"
            )
        
        return ValidationResult(
            is_valid=True,
            min_frame_count=min_count,
            warnings=warnings,
            errors=[]
        )
    
    def extract_all_frames(self, video_path: Path, 
                          output_dir: Path) -> int:
        """
        提取视频所有帧到临时目录
        
        Returns:
            提取的帧数
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        output_pattern = str(output_dir / "frame_%06d.png")
        return self.ffmpeg.extract_frames(video_path, output_pattern)
```

### 4.7 图像处理服务 (services/image_service.py)

```python
from pathlib import Path
from PIL import Image
from typing import Tuple

class ImageService:
    """图像处理服务"""
    
    def __init__(self, target_size: Tuple[int, int] = (224, 224)):
        self.target_size = target_size
    
    def resize_image(self, input_path: Path, output_path: Path):
        """
        缩放图像到目标尺寸
        使用双线性插值（BILINEAR），直接拉伸（与VLA训练一致）
        """
        with Image.open(input_path) as img:
            # 确保是RGB模式
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # 双线性插值缩放
            resized = img.resize(self.target_size, Image.Resampling.BILINEAR)
            
            # 保存为PNG
            output_path.parent.mkdir(parents=True, exist_ok=True)
            resized.save(output_path, 'PNG')
    
    def batch_resize(self, input_dir: Path, output_paths: list[Path], 
                    max_frames: int):
        """
        批量缩放帧图像
        
        Args:
            input_dir: 包含原始帧的目录
            output_paths: 输出路径列表
            max_frames: 最大帧数（用于处理帧数不一致）
        """
        frame_files = sorted(input_dir.glob("frame_*.png"))
        
        for idx, frame_file in enumerate(frame_files[:max_frames]):
            self.resize_image(frame_file, output_paths[idx])
```

## 5. 数据流设计

### 5.1 整体处理流程

```
1. 初始化阶段
   ├─ 加载配置
   ├─ 初始化日志系统
   ├─ 验证FFmpeg可用性
   └─ 创建输出目录结构

2. 扫描阶段
   ├─ 递归扫描输入目录
   ├─ 提取session时间戳
   ├─ 按时间戳排序
   ├─ 过滤不完整的episode
   └─ 重新分配episode编号

3. 验证阶段（并行）
   ├─ 使用FFprobe获取视频信息
   ├─ 检查四路相机帧数
   └─ 生成警告信息

4. 处理阶段（多进程并行）
   └─ 对每个episode：
       ├─ 创建临时目录
       ├─ 并行提取四路相机的帧
       ├─ 批量缩放到224×224
       ├─ 按输出模式保存
       └─ 清理临时文件

5. 汇总阶段
   ├─ 收集所有处理结果
   ├─ 生成统计报告
   └─ 写入日志文件
```

### 5.2 单个Episode处理流程

```python
def process_episode(episode: EpisodeMetadata, 
                   settings: Settings) -> ProcessingResult:
    """
    处理单个episode（运行在子进程中）
    """
    start_time = time.time()
    warnings = []
    
    try:
        # 1. 分析视频信息
        video_infos = video_service.analyze_cameras(episode.cameras)
        
        # 2. 验证帧数一致性
        validation = video_service.validate_frame_counts(video_infos)
        warnings.extend(validation.warnings)
        min_frames = validation.min_frame_count
        
        # 3. 创建临时目录
        temp_dir = Path(tempfile.mkdtemp())
        
        # 4. 提取四路相机帧（可并行）
        for camera_name, video_path in episode.cameras.to_dict().items():
            camera_temp_dir = temp_dir / camera_name
            video_service.extract_all_frames(video_path, camera_temp_dir)
        
        # 5. 缩放并保存
        for camera_name in settings.CAMERA_NAMES:
            input_dir = temp_dir / camera_name
            output_paths = [
                get_output_path(episode.episode_id, camera_name, frame_id, settings)
                for frame_id in range(min_frames)
            ]
            image_service.batch_resize(input_dir, output_paths, min_frames)
        
        # 6. 清理临时文件
        shutil.rmtree(temp_dir)
        
        return ProcessingResult(
            episode_id=episode.episode_id,
            success=True,
            frames_extracted=min_frames,
            warnings=warnings,
            errors=[],
            processing_time=time.time() - start_time
        )
    
    except Exception as e:
        return ProcessingResult(
            episode_id=episode.episode_id,
            success=False,
            frames_extracted=0,
            warnings=warnings,
            errors=[str(e)],
            processing_time=time.time() - start_time
        )
```

## 6. 错误处理策略

### 6.1 错误分级

| 级别 | 类型 | 处理方式 | 示例 |
|------|------|----------|------|
| FATAL | 致命错误 | 停止程序 | FFmpeg未安装、输出目录无权限 |
| ERROR | Episode级错误 | 跳过该episode | 视频损坏、四路相机不完整 |
| WARNING | 警告 | 记录并继续 | 帧数不一致、临时文件清理失败 |
| INFO | 信息 | 记录 | 处理进度、统计信息 |

### 6.2 异常处理流程

```python
# 主流程错误处理
try:
    # 初始化
    app = Application()
    
    # 验证环境
    app.validate_environment()
    
    # 扫描episodes
    episodes = app.episode_service.discover_episodes(settings.INPUT_DIR)
    
    # 并行处理
    results = app.process_all(episodes)
    
    # 生成报告
    app.generate_report(results)
    
except FFmpegNotFoundError as e:
    logger.critical(f"FFmpeg not found: {e}")
    sys.exit(1)
    
except InvalidConfigurationError as e:
    logger.critical(f"Configuration error: {e}")
    sys.exit(1)
    
except Exception as e:
    logger.exception("Unexpected error occurred")
    sys.exit(1)
```

## 7. 日志系统设计

### 7.1 日志级别

- **DEBUG**: 详细的调试信息（FFmpeg命令、文件路径）
- **INFO**: 一般信息（处理进度、统计数据）
- **WARNING**: 警告信息（帧数不一致、部分失败）
- **ERROR**: 错误信息（episode处理失败）
- **CRITICAL**: 致命错误（程序无法继续）

### 7.2 日志输出

**终端输出（简洁）：**
```
2026-08-31 17:30:00 - INFO - Starting video frame extraction...
2026-08-31 17:30:01 - INFO - Found 6 episodes to process
2026-08-31 17:30:02 - INFO - Processing with 4 workers...

Processing: 100%|████████████████| 6/6 [01:23<00:00, 13.8s/ep]

Episode 000: ✓ 1304 frames
Episode 001: ⚠ 1302 frames (frame count mismatch)
Episode 002: ✓ 1298 frames
Episode 003: ✗ Skipped (video corrupted)
Episode 004: ✓ 1310 frames
Episode 005: ✓ 1305 frames

2026-08-31 17:31:25 - INFO - Completed: 5/6 episodes, 6519 total frames
2026-08-31 17:31:25 - INFO - Results saved to: data/outputs
```

**日志文件（详细）：**
```
2026-08-31 17:30:00,123 - root - INFO - Starting video frame extraction...
2026-08-31 17:30:00,234 - episode_service - DEBUG - Scanning directory: data/inputs
2026-08-31 17:30:01,345 - episode_service - INFO - Found episode: episode_092 (session_20260824_143829)
2026-08-31 17:30:01,456 - episode_service - INFO - Found 6 valid episodes
2026-08-31 17:30:02,567 - video_service - DEBUG - Analyzing cam_high: 1920x1536, 25fps, 1304 frames
2026-08-31 17:30:02,678 - video_service - WARNING - Frame count mismatch for episode 001: cam_high=1304, cam_high_right=1302
2026-08-31 17:30:03,789 - task_queue - INFO - Starting worker pool with 4 processes
...
```

### 7.3 日志配置

```python
# infrastructure/logger.py
import logging
from pathlib import Path
from datetime import datetime

def setup_logger(settings: Settings) -> logging.Logger:
    """配置日志系统"""
    
    # 创建日志目录
    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    # 日志文件名包含时间戳
    log_filename = f"extract_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    log_path = settings.LOG_DIR / log_filename
    
    # 配置根日志器
    logger = logging.getLogger()
    logger.setLevel(settings.LOG_LEVEL)
    
    # 文件处理器（详细日志）
    file_handler = logging.FileHandler(log_path, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(settings.LOG_FORMAT))
    
    # 终端处理器（简洁日志）
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt=settings.LOG_DATE_FORMAT
    ))
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger
```

## 8. 性能优化

### 8.1 多进程并行策略

**进程池配置：**
- 默认工作进程数：`CPU核心数 - 1`（保留一个核心给系统）
- 可通过`--workers`参数调整
- 每个进程独立处理一个episode

**负载均衡：**
- 使用`multiprocessing.Pool`的`imap_unordered`
- 动态分配任务，不会等待所有任务完成
- 快速episode完成后立即接收新任务

```python
# infrastructure/task_queue.py
from multiprocessing import Pool, cpu_count
from typing import List, Callable
from core.models import EpisodeMetadata, ProcessingResult

class TaskQueue:
    """任务队列管理器"""
    
    def __init__(self, max_workers: int = None):
        self.max_workers = max_workers or max(1, cpu_count() - 1)
    
    def process_episodes(self, 
                        episodes: List[EpisodeMetadata],
                        process_func: Callable) -> List[ProcessingResult]:
        """
        并行处理所有episodes
        
        Args:
            episodes: Episode列表
            process_func: 处理函数（必须是可序列化的）
        
        Returns:
            处理结果列表
        """
        with Pool(processes=self.max_workers) as pool:
            results = list(pool.imap_unordered(process_func, episodes))
        return results
```

### 8.2 I/O优化

**临时文件管理：**
- 使用系统临时目录（`tempfile.mkdtemp()`）
- 每个episode使用独立临时目录，避免文件名冲突
- 处理完成后立即清理，减少磁盘占用

**批量操作：**
- 图像缩放批量处理，减少文件系统调用
- 使用缓冲I/O

### 8.3 内存优化

**流式处理：**
- 不将所有帧加载到内存
- 逐帧读取→缩放→保存
- 每次只保持一帧在内存中

**资源清理：**
- 使用上下文管理器（`with`语句）
- 及时关闭文件句柄
- 删除大对象后调用`gc.collect()`（如需要）

## 9. 可扩展性设计

### 9.1 为Web前端预留的API层

```python
# api/schemas.py (Pydantic模型)
from pydantic import BaseModel
from typing import List, Optional
from enum import Enum

class OutputMode(str, Enum):
    SEPARATE = "A"
    SHARED = "B"

class ExtractionRequest(BaseModel):
    """提取请求"""
    input_path: str
    output_path: str
    mode: OutputMode = OutputMode.SHARED
    workers: int = 4

class EpisodeStatus(BaseModel):
    """Episode状态"""
    episode_id: int
    status: str  # pending, processing, completed, failed
    progress: float
    frames_extracted: int
    warnings: List[str]
    errors: List[str]

class ExtractionResponse(BaseModel):
    """提取响应"""
    task_id: str
    total_episodes: int
    status: str
    episodes: List[EpisodeStatus]
```

```python
# api/handlers.py
class ExtractionHandler:
    """提取处理器 - 未来可扩展为FastAPI路由"""
    
    def __init__(self, 
                 episode_service: EpisodeService,
                 video_service: VideoService,
                 image_service: ImageService):
        self.episode_service = episode_service
        self.video_service = video_service
        self.image_service = image_service
    
    async def submit_task(self, request: ExtractionRequest) -> ExtractionResponse:
        """提交提取任务（异步）"""
        # 生成任务ID
        task_id = str(uuid.uuid4())
        
        # 发现episodes
        episodes = self.episode_service.discover_episodes(
            Path(request.input_path)
        )
        
        # 启动后台任务
        # TODO: 使用Celery或asyncio.create_task
        
        return ExtractionResponse(
            task_id=task_id,
            total_episodes=len(episodes),
            status="submitted",
            episodes=[]
        )
    
    async def get_status(self, task_id: str) -> ExtractionResponse:
        """查询任务状态"""
        # TODO: 从任务存储中查询
        pass
    
    async def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        # TODO: 发送取消信号
        pass
```

### 9.2 扩展为REST API的路径

**第一步：添加FastAPI**
```python
# main.py (FastAPI版本)
from fastapi import FastAPI
from api.handlers import ExtractionHandler
from api.schemas import ExtractionRequest, ExtractionResponse

app = FastAPI(title="Video Frame Extractor API")

@app.post("/api/v1/extract", response_model=ExtractionResponse)
async def extract_frames(request: ExtractionRequest):
    handler = ExtractionHandler(episode_service, video_service, image_service)
    return await handler.submit_task(request)

@app.get("/api/v1/tasks/{task_id}", response_model=ExtractionResponse)
async def get_task_status(task_id: str):
    handler = ExtractionHandler(episode_service, video_service, image_service)
    return await handler.get_status(task_id)

@app.delete("/api/v1/tasks/{task_id}")
async def cancel_task(task_id: str):
    handler = ExtractionHandler(episode_service, video_service, image_service)
    return await handler.cancel_task(task_id)
```

**第二步：添加WebSocket支持**
```python
@app.websocket("/ws/tasks/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await websocket.accept()
    # 实时推送进度更新
    while True:
        status = await get_task_status(task_id)
        await websocket.send_json(status.dict())
        await asyncio.sleep(1)
```

**第三步：前端集成**
- React/Vue前端调用REST API
- 通过WebSocket接收实时进度
- 提供可视化界面

### 9.3 配置文件支持

支持`.env`文件配置：
```bash
# .env
INPUT_DIR=/path/to/inputs
OUTPUT_DIR=/path/to/outputs
MAX_WORKERS=8
LOG_LEVEL=DEBUG
OUTPUT_MODE=B
```

## 10. 测试策略

### 10.1 单元测试

```python
# tests/test_services/test_episode_service.py
import pytest
from services.episode_service import EpisodeService

def test_discover_episodes(mock_file_repo):
    service = EpisodeService(mock_file_repo, ("cam_high",))
    episodes = service.discover_episodes(Path("test_data"))
    assert len(episodes) > 0
    assert episodes[0].episode_id == 0

def test_episode_sorting_by_timestamp():
    # 测试按时间戳排序
    pass

def test_filter_incomplete_episodes():
    # 测试过滤不完整的episode
    pass
```

### 10.2 集成测试

```python
# tests/test_integration.py
def test_end_to_end_extraction(tmp_path):
    """端到端测试"""
    # 准备测试数据
    # 执行提取
    # 验证输出
    pass
```

### 10.3 性能测试

- 测试不同进程数的性能
- 测试大规模数据集处理
- 内存使用监控

## 11. 部署和运维

### 11.1 依赖安装

```bash
# 安装Python依赖
pip install -r requirements.txt

# 验证FFmpeg
ffmpeg -version
ffprobe -version
```

### 11.2 命令行使用

```bash
# 基本用法
python src/main.py \
  --input data/inputs \
  --output data/outputs \
  --mode B \
  --workers 4

# 查看帮助
python src/main.py --help

# 使用配置文件
python src/main.py --config config.yaml
```

### 11.3 Docker支持（可选）

```dockerfile
FROM python:3.11-slim

# 安装FFmpeg
RUN apt-get update && apt-get install -y ffmpeg

# 安装Python依赖
COPY requirements.txt .
RUN pip install -r requirements.txt

# 复制源代码
COPY src/ /app/src/
WORKDIR /app

ENTRYPOINT ["python", "src/main.py"]
```

## 12. 未来扩展

### 12.1 短期计划

- [ ] 实现核心功能
- [ ] 添加单元测试
- [ ] 性能优化和基准测试
- [ ] 完善日志和错误处理

### 12.2 中期计划

- [ ] 添加配置文件支持
- [ ] 实现进度条和实时统计
- [ ] 支持断点续传
- [ ] 添加更多图像处理选项（裁剪策略等）

### 12.3 长期计划

- [ ] 实现REST API（FastAPI）
- [ ] WebSocket实时进度推送
- [ ] Web前端界面
- [ ] 分布式处理支持
- [ ] 云存储集成（S3, OSS等）

## 13. 风险和限制

### 13.1 已知限制

1. **磁盘空间**：临时文件可能占用大量空间
2. **内存使用**：多进程并行会占用较多内存
3. **FFmpeg依赖**：需要系统安装FFmpeg

### 13.2 风险缓解

1. **磁盘空间监控**：处理前检查可用空间
2. **进程数限制**：根据系统资源动态调整
3. **错误恢复**：实现断点续传机制

## 14. 附录

### 14.1 术语表

- **Episode**: 一次机器人操作的完整视频记录
- **Session**: 一次数据采集会话
- **Trial**: 一次实验尝试
- **Frame**: 视频的单帧图像

### 14.2 参考文档

- FFmpeg文档: https://ffmpeg.org/documentation.html
- Pillow文档: https://pillow.readthedocs.io/
- Pydantic文档: https://docs.pydantic.dev/

---

**文档结束**
