#!/bin/bash
# ============================================================
# 视频帧提取工具 - 一键启动脚本 (Linux/Mac)
# ============================================================

set -e  # 遇到错误立即退出

echo ""
echo "============================================================"
echo "           视频帧提取工具 - 一键启动"
echo "============================================================"
echo ""

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未找到Python环境，请先安装Python 3.8+"
    exit 1
fi

# 检查是否在正确的目录
if [ ! -f "scripts/convert_upstream_structure.py" ]; then
    echo "[错误] 请在 video_frame_extractor 目录下运行此脚本"
    exit 1
fi

echo "[1/4] 检查上游数据..."
echo ""

# 查找最新的上游数据目录
upstream_dir=$(find data/upstream_output -mindepth 1 -maxdepth 1 -type d 2>/dev/null | head -1)

if [ -z "$upstream_dir" ]; then
    echo "[错误] 未找到上游数据！"
    echo ""
    echo "请将上游数据放在以下目录："
    echo "  data/upstream_output/YYYYMMDD/"
    echo ""
    echo "例如："
    echo "  data/upstream_output/20260824/"
    echo ""
    exit 1
fi

echo "找到上游数据目录: $upstream_dir"
echo ""

echo "[2/4] 转换目录结构..."
echo ""

# 清空旧的inputs目录
if [ -d "data/inputs" ]; then
    echo "清除旧数据..."
    rm -rf data/inputs
fi

# 转换目录结构
python3 scripts/convert_upstream_structure.py "$upstream_dir" data/inputs

echo ""
echo "[3/4] 提取视频帧..."
echo ""

# 创建输出目录（带时间戳）
timestamp=$(date +"%Y%m%d_%H%M%S")
output_dir="data/outputs/run_$timestamp"

# 运行帧提取工具
python3 -m src --input data/inputs --output "$output_dir" --mode B --workers 4

echo ""
echo "[4/4] 清理临时文件..."
echo ""

# 询问是否清理
read -p "是否删除临时文件以节省空间？(y/n，默认y): " cleanup
cleanup=${cleanup:-y}

if [ "$cleanup" = "y" ] || [ "$cleanup" = "Y" ]; then
    echo "删除上游原始数据..."
    rm -rf "$upstream_dir"

    echo "删除中间转换数据..."
    rm -rf data/inputs

    echo "清理完成！"
else
    echo "跳过清理，保留临时文件"
fi

echo ""
echo "============================================================"
echo "                    处理完成！"
echo "============================================================"
echo ""
echo "输出目录: $output_dir"
echo ""
