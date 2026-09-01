# 视频帧提取工具 - 使用说明

## 快速开始（给不懂技术的同事）

### Windows用户

1. **准备数据**
   - 从云端下载数据到 `data\upstream_output\日期\` 目录
   - 例如：`data\upstream_output\20260824\`

2. **运行工具**
   - 双击 `一键启动.bat` 文件
   - 等待处理完成

3. **获取结果**
   - 处理完成后，在 `data\outputs\run_时间戳\` 目录查看结果

### Mac/Linux用户

1. **准备数据**（同上）

2. **运行工具**
   ```bash
   chmod +x 一键启动.sh
   ./一键启动.sh
   ```

3. **获取结果**（同上）

---

## 详细说明

### 目录结构

```
video_frame_extractor/
├── 一键启动.bat          # Windows一键启动脚本
├── 一键启动.sh           # Linux/Mac一键启动脚本
├── data/
│   ├── upstream_output/  # 从云端下载的原始数据（放这里）
│   │   └── 20260824/     # 按日期命名的数据
│   ├── inputs/           # 转换后的数据（自动生成，临时文件）
│   └── outputs/          # 最终输出的帧图片（这是你要的结果）
│       └── run_20260901_143000/  # 按运行时间命名
├── scripts/              # 转换脚本
└── src/                  # 程序源码
```

### 一键启动脚本做什么？

1. **检查环境** - 确保Python已安装
2. **查找数据** - 自动找到 `data/upstream_output/` 下的最新数据
3. **转换格式** - 将上游目录结构转换为工具需要的格式
4. **提取帧** - 运行帧提取工具
5. **清理空间** - 询问是否删除临时文件节省空间

### 输出说明

**Mode B（默认）- 共享目录模式：**
```
data/outputs/run_20260901_143000/
├── episode_000_frame_000001.png
├── episode_000_frame_000002.png
├── ...
├── episode_001_frame_000001.png
└── ...
```

所有episode的帧都在同一个目录下，文件名包含episode编号。

**Mode A - 分离目录模式：**
```bash
# 如需使用，手动运行：
python -m src --input data/inputs --output data/outputs --mode A
```

输出结构：
```
data/outputs/
├── cam_high/
│   ├── episode_000_frame_000001.png
│   └── ...
├── cam_high_right/
├── cam_left_wrist/
└── cam_right_wrist/
```

---

## 高级用法（给技术人员）

### 手动分步执行

```bash
# 1. 转换目录结构
python scripts/convert_upstream_structure.py data/upstream_output/20260824 data/inputs

# 2. 提取帧（自定义参数）
python -m src --input data/inputs --output data/outputs --mode B --workers 8

# 3. 查看日志
cat logs/video_frame_extractor_*.log
```

### 参数说明

- `--input`: 输入目录（转换后的标准格式）
- `--output`: 输出目录
- `--mode`: 输出模式（A=按相机分目录，B=共享目录，默认B）
- `--workers`: 并行处理的工作线程数（默认4）

### 使用符号链接节省空间

如果原始数据不会被删除：

```bash
python scripts/convert_upstream_structure.py data/upstream_output/20260824 data/inputs --symlink
```

### 批量处理多个日期

```bash
for dir in data/upstream_output/*/; do
    date=$(basename "$dir")
    python scripts/convert_upstream_structure.py "$dir" "data/inputs_$date"
    python -m src --input "data/inputs_$date" --output "data/outputs_$date" --mode B
done
```

---

## 常见问题

**Q: 提示"未找到上游数据"怎么办？**  
A: 检查数据是否放在 `data/upstream_output/日期/` 目录下

**Q: 处理很慢怎么办？**  
A: 可以增加 `--workers` 参数，例如 `--workers 8`

**Q: 是否需要删除临时文件？**  
A: 建议删除。如果磁盘空间充足，也可以保留用于调试

**Q: 输出的图片格式是什么？**  
A: PNG格式，224x224像素，RGB模式

**Q: 如何查看处理日志？**  
A: 日志保存在 `logs/` 目录下

---

## 技术支持

如有问题，请查看日志文件或联系技术人员。
