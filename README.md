# Tools Repository

个人工具集合仓库

## 工具列表

### 1. video_frame_extractor
视频帧提取工具，用于将VLA推理团队提供的H.264视频文件按原始帧率分解为PNG图像。

[查看详情](./video_frame_extractor/README.md)

## 环境设置

```bash
# 创建共享虚拟环境
python -m venv venv

# 激活虚拟环境
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

## 项目结构

```
Tools/
├── venv/                    # 共享Python虚拟环境
├── video_frame_extractor/   # 视频帧提取工具
│   ├── data/               # 数据目录
│   ├── src/                # 源代码
│   ├── logs/               # 日志
│   └── tests/              # 测试
└── [future_tools]/         # 未来的其他工具
```
