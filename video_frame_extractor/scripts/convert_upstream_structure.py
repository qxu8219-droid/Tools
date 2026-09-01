#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
适配上游目录结构到工具标准格式的转换脚本

上游格式:
    data/inputs/YYYYMMDD/robot_id/orientation/status/trial_XX/
        session_YYYYMMDD_HHMMSS/vla_runs/vla_run_YYYYMMDD_HHMMSS/videos/*.mp4

工具标准格式:
    data/inputs/episode_N/session_YYYYMMDD_HHMMSS/*.mp4

使用方法:
    python scripts/convert_upstream_structure.py <源目录> <目标目录> [--symlink]

示例:
    python scripts/convert_upstream_structure.py data/inputs/20260824 data/inputs_converted
    python scripts/convert_upstream_structure.py data/inputs/20260824 data/inputs_converted --symlink
"""

import argparse
import shutil
from pathlib import Path
from typing import List, Tuple
import sys
import io

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


def find_session_directories(root_path: Path) -> List[Tuple[Path, str]]:
    """
    递归查找所有包含videos目录的session目录

    Returns:
        List of (videos_dir_path, session_timestamp) tuples
    """
    sessions = []

    # 查找所有 session_YYYYMMDD_HHMMSS 目录
    for session_dir in root_path.rglob("session_*"):
        if not session_dir.is_dir():
            continue

        # 提取 session 时间戳
        session_name = session_dir.name
        if not session_name.startswith("session_"):
            continue

        # 查找该 session 下的 videos 目录
        videos_dir = None
        for vla_run_dir in session_dir.glob("vla_runs/vla_run_*/videos"):
            if vla_run_dir.is_dir():
                videos_dir = vla_run_dir
                break

        if videos_dir and videos_dir.is_dir():
            # 检查是否包含所有4个相机视频
            mp4_files = list(videos_dir.glob("*.mp4"))
            camera_names = {f.stem for f in mp4_files}
            required_cameras = {
                "cam_high",
                "cam_high_right",
                "cam_left_wrist",
                "cam_right_wrist"
            }

            if required_cameras.issubset(camera_names):
                sessions.append((videos_dir, session_name))
                print(f"✓ 发现完整session: {session_name}")
            else:
                missing = required_cameras - camera_names
                print(f"⚠ 跳过不完整session: {session_name} (缺少: {missing})")

    return sessions


def sort_sessions_by_timestamp(sessions: List[Tuple[Path, str]]) -> List[Tuple[Path, str, int]]:
    """
    按时间戳排序session并分配episode_id

    Returns:
        List of (videos_dir_path, session_name, episode_id) tuples
    """
    # 按 session_name 排序（包含时间戳）
    sorted_sessions = sorted(sessions, key=lambda x: x[1])

    # 分配递增的 episode_id
    episodes = []
    for idx, (videos_dir, session_name) in enumerate(sorted_sessions):
        episodes.append((videos_dir, session_name, idx))

    return episodes


def convert_structure(
    source_root: Path,
    target_root: Path,
    use_symlink: bool = False
) -> None:
    """
    转换目录结构

    Args:
        source_root: 上游格式的根目录
        target_root: 目标输出目录
        use_symlink: 是否使用符号链接（True）或复制文件（False）
    """
    print(f"\n{'='*60}")
    print(f"开始转换目录结构")
    print(f"源目录: {source_root}")
    print(f"目标目录: {target_root}")
    print(f"模式: {'符号链接' if use_symlink else '复制文件'}")
    print(f"{'='*60}\n")

    # 1. 查找所有完整的session目录
    print("步骤1: 扫描源目录...")
    sessions = find_session_directories(source_root)

    if not sessions:
        print("❌ 错误: 未找到任何完整的session目录")
        sys.exit(1)

    print(f"\n找到 {len(sessions)} 个完整的session")

    # 2. 按时间戳排序并分配episode_id
    print("\n步骤2: 按时间戳排序session...")
    episodes = sort_sessions_by_timestamp(sessions)

    # 3. 创建目标目录结构
    print("\n步骤3: 创建标准化目录结构...")
    target_root.mkdir(parents=True, exist_ok=True)

    for videos_dir, session_name, episode_id in episodes:
        # 创建 episode_N/session_YYYYMMDD_HHMMSS/ 目录
        episode_dir = target_root / f"episode_{episode_id}"
        session_dir = episode_dir / session_name
        session_dir.mkdir(parents=True, exist_ok=True)

        print(f"\n处理 episode_{episode_id:03d} <- {session_name}")

        # 复制或链接视频文件
        for video_file in videos_dir.glob("*.mp4"):
            camera_name = video_file.stem
            required_cameras = {
                "cam_high",
                "cam_high_right",
                "cam_left_wrist",
                "cam_right_wrist"
            }

            if camera_name not in required_cameras:
                continue

            target_file = session_dir / video_file.name

            if use_symlink:
                # 创建符号链接（Windows需要管理员权限或开发者模式）
                if target_file.exists():
                    target_file.unlink()
                try:
                    target_file.symlink_to(video_file.resolve())
                    print(f"  ✓ 链接: {camera_name}.mp4")
                except OSError as e:
                    print(f"  ⚠ 链接失败: {camera_name}.mp4 ({e})")
                    print(f"    尝试复制文件...")
                    shutil.copy2(video_file, target_file)
                    print(f"  ✓ 复制: {camera_name}.mp4")
            else:
                # 复制文件
                shutil.copy2(video_file, target_file)
                print(f"  ✓ 复制: {camera_name}.mp4")

    print(f"\n{'='*60}")
    print(f"✅ 转换完成！")
    print(f"{'='*60}")
    print(f"\n生成了 {len(episodes)} 个标准化episode目录")
    print(f"\n现在可以运行:")
    print(f"  python -m src --input {target_root} --output data/outputs --mode B")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="将上游目录结构转换为工具标准格式",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 复制文件模式（安全，占用空间）
  python scripts/convert_upstream_structure.py data/inputs/20260824 data/inputs_converted

  # 符号链接模式（节省空间，需要权限）
  python scripts/convert_upstream_structure.py data/inputs/20260824 data/inputs_converted --symlink
        """
    )

    parser.add_argument(
        "source",
        type=Path,
        help="上游格式的源目录路径（例如: data/inputs/20260824）"
    )

    parser.add_argument(
        "target",
        type=Path,
        help="标准格式的目标目录路径（例如: data/inputs_converted）"
    )

    parser.add_argument(
        "--symlink",
        action="store_true",
        help="使用符号链接而不是复制文件（节省磁盘空间）"
    )

    args = parser.parse_args()

    # 验证源目录存在
    if not args.source.exists():
        print(f"❌ 错误: 源目录不存在: {args.source}")
        sys.exit(1)

    if not args.source.is_dir():
        print(f"❌ 错误: 源路径不是目录: {args.source}")
        sys.exit(1)

    # 执行转换
    convert_structure(args.source, args.target, args.symlink)


if __name__ == "__main__":
    main()
