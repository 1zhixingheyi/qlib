# PowerShell快速下载启动器
Set-Location "E:\AI\AI_project\qlib"

Write-Host "=== Qlib 数据下载工具 ===" -ForegroundColor Cyan
Write-Host ""

# 检查Python
try {
    python --version | Out-Null
    Write-Host "Python: OK" -ForegroundColor Green
} catch {
    Write-Host "Python: 未找到" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "选择下载选项:" -ForegroundColor Yellow
Write-Host "1 - QMT数据下载"
Write-Host "2 - QMT优化版下载"
Write-Host "3 - 运行测试"
Write-Host "4 - 安装依赖"
Write-Host "0 - 退出"
Write-Host ""

$choice = Read-Host "请选择 (0-4)"

switch ($choice) {
    "1" {
        Write-Host "启动QMT数据下载..." -ForegroundColor Green
        python scripts_custom/qmt_data_downloader.py
    }
    "2" {
        Write-Host "启动QMT优化版下载..." -ForegroundColor Green
        python scripts_custom/qmt_data_downloader_optimized.py
    }
    "3" {
        Write-Host "运行测试..." -ForegroundColor Green
        python scripts/data_downloaders/integration_example.py
    }
    "4" {
        Write-Host "安装依赖..." -ForegroundColor Yellow
        pip install tqdm tabulate pandas numpy psutil
    }
    "0" {
        Write-Host "退出" -ForegroundColor Cyan
    }
    default {
        Write-Host "无效选项" -ForegroundColor Red
    }
}

Write-Host "完成!" -ForegroundColor Cyan