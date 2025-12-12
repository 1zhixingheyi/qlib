@echo off
REM QMT下载器环境快速设置
REM 一键设置正确的Python环境

echo 🚀 设置QMT下载器Python环境...

REM 添加qlib_env到PATH
set "PATH=%~dp0qlib_env\Scripts;%PATH%"

REM 验证环境
echo ✅ 环境设置完成:
echo   Python路径:
where python
echo.
echo 现在可以直接运行QMT下载器了！
echo.
echo 💡 使用示例:
echo   python scripts\data_downloaders\qmt\run_qmt_universal.py status
echo   python scripts\data_downloaders\qmt\run_qmt_universal.py test

REM 如果提供了命令参数，执行它
if not "%~1"=="" (
    echo.
    echo 🚀 执行: %*
    %*
)