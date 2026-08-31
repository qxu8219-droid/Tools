# Video Frame Extractor

视频帧提取工具，用于将VLA推理团队提供的H.264视频文件按原始帧率分解为PNG图像，供仿真团队使用。

## 功能特性

- 自动检测视频原始帧率并按原始帧率提取所有帧
- 支持四路相机并行处理（cam_high, cam_high_right, cam_left_wrist, cam_right_wrist）
- 按session时间戳自动排序episode
- 图像处理：双线性插值缩放到224×224（与VLA训练预处理一致）
- 帧数一致性验证：四路相机帧数不一致时发出警告并以最短视频为准
- 两种输出模式：
  - 模式A：每个episode独立目录
  - 模式B：所有episode共享相机目录
- 多进程并行处理，适合大规模数据集
- 详细日志记录 + 实时进度显示

## 环境要求

- Python 3.8+
- FFmpeg (系统已安装)

## 安装

```bash
# 激活虚拟环境
source ../venv/bin/activate  # Linux/Mac
# 或
../venv/Scripts/activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

## 使用方法

```bash
python src/extract_frames.py \
  --input data/inputs \
  --output data/outputs \
  --mode B \
  --workers 4
```

### 参数说明

- `--input`: 输入目录路径（包含episode视频文件）
- `--output`: 输出目录路径
- `--mode`: 输出模式，A（每个episode独立目录）或B（共享相机目录）
- `--workers`: 并行进程数（默认：CPU核心数-1）

## 输出格式

模式B输出结构：
```
outputs/
  observation.images.cam_high/
    episode_000_frame_000000.png
    episode_000_frame_000001.png
    episode_001_frame_000000.png
    ...
  observation.images.cam_high_right/
  observation.images.cam_left_wrist/
  observation.images.cam_right_wrist/
```

## 日志

- 终端：实时进度和关键信息
- 文件：`logs/extract_YYYYMMDD_HHMMSS.log`（详细处理日志）
