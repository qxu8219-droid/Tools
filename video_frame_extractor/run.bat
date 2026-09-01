@echo off
chcp 65001 >nul
REM ============================================================
REM 视频帧提取工具 - 一键启动脚本
REM ============================================================

echo.
echo ============================================================
echo           视频帧提取工具 - 一键启动
echo ============================================================
echo.

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python环境，请先安装Python 3.8+
    pause
    exit /b 1
)

REM 检查是否在正确的目录
if not exist "scripts\convert_upstream_structure.py" (
    echo [错误] 请在 video_frame_extractor 目录下运行此脚本
    pause
    exit /b 1
)

echo [1/4] 检查上游数据...
echo.

REM 查找最新的上游数据目录
set "upstream_dir="
for /d %%D in (data\upstream_output\*) do (
    set "upstream_dir=%%D"
)

if "%upstream_dir%"=="" (
    echo [错误] 未找到上游数据！
    echo.
    echo 请将上游数据放在以下目录：
    echo   data\upstream_output\YYYYMMDD\
    echo.
    echo 例如：
    echo   data\upstream_output\20260824\
    echo.
    pause
    exit /b 1
)

echo 找到上游数据目录: %upstream_dir%
echo.

echo [2/4] 转换目录结构...
echo.

REM 清空旧的inputs目录
if exist "data\inputs" (
    echo 清除旧数据...
    rmdir /s /q "data\inputs"
)

REM 转换目录结构
python scripts\convert_upstream_structure.py "%upstream_dir%" data\inputs
if errorlevel 1 (
    echo.
    echo [错误] 目录结构转换失败！
    pause
    exit /b 1
)

echo.
echo [3/4] 提取视频帧...
echo.

REM 创建输出目录（带时间戳）
for /f "tokens=1-6 delims=/:. " %%a in ("%date% %time%") do (
    set "timestamp=%%a%%b%%c_%%d%%e%%f"
)
set "output_dir=data\outputs\run_%timestamp%"

REM 运行帧提取工具
python -m src --input data\inputs --output "%output_dir%" --mode B --workers 4
if errorlevel 1 (
    echo.
    echo [错误] 帧提取失败！
    pause
    exit /b 1
)

echo.
echo [4/4] 清理临时文件...
echo.

REM 询问是否清理
set /p cleanup="是否删除临时文件以节省空间？(y/n，默认y): "
if "%cleanup%"=="" set cleanup=y

if /i "%cleanup%"=="y" (
    echo 删除上游原始数据...
    rmdir /s /q "%upstream_dir%"

    echo 删除中间转换数据...
    rmdir /s /q "data\inputs"

    echo 清理完成！
) else (
    echo 跳过清理，保留临时文件
)

echo.
echo ============================================================
echo                    处理完成！
echo ============================================================
echo.
echo 输出目录: %output_dir%
echo.
echo 按任意键退出...
pause >nul
