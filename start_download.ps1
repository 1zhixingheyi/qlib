# PowerShell数据下载启动器
# 自动从.env.data加载配置

Write-Host "=== Qlib 数据下载工具 ===" -ForegroundColor Cyan

# 设置工作目录
Set-Location "E:\AI\AI_project\qlib"

# 检查Python
try {
    python --version | Out-Null
    Write-Host "Python: 已安装" -ForegroundColor Green
} catch {
    Write-Host "错误: 未找到Python" -ForegroundColor Red
    exit 1
}

# 检查配置文件
if (Test-Path ".env.data") {
    Write-Host "配置文件: .env.data (已找到)" -ForegroundColor Green
} else {
    Write-Host "警告: .env.data 文件不存在" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "选择下载选项:" -ForegroundColor Yellow
Write-Host "1 - Tushare数据下载 (自动加载token)" -ForegroundColor White
Write-Host "2 - Tushare基础测试" -ForegroundColor White
Write-Host "3 - QMT数据下载" -ForegroundColor White
Write-Host "4 - AKShare数据下载" -ForegroundColor White
Write-Host "5 - 显示配置信息" -ForegroundColor White
Write-Host "6 - 安装依赖包" -ForegroundColor White
Write-Host "0 - 退出" -ForegroundColor White
Write-Host ""

$choice = Read-Host "请输入选项 (0-6)"

switch ($choice) {
    "1" {
        Write-Host "启动Tushare数据下载..." -ForegroundColor Green
        python run_tushare_download.py
    }
    "2" {
        Write-Host "启动Tushare基础测试..." -ForegroundColor Green
        echo "2" | python run_tushare_download.py
    }
    "3" {
        Write-Host "启动QMT数据下载..." -ForegroundColor Green
        python scripts_custom/qmt_data_downloader.py
    }
    "4" {
        Write-Host "启动AKShare数据下载..." -ForegroundColor Green
        python scripts/data_downloaders/akshare/akshare_universal_downloader.py
    }
    "5" {
        Write-Host "显示配置信息..." -ForegroundColor Green
        echo "3" | python run_tushare_download.py
    }
    "6" {
        Write-Host "安装依赖包..." -ForegroundColor Yellow
        pip install tqdm tabulate pandas numpy psutil
        Write-Host "可选依赖包:" -ForegroundColor Cyan
        pip install tushare akshare
    }
    "0" {
        Write-Host "退出" -ForegroundColor Cyan
    }
    default {
        Write-Host "无效选项" -ForegroundColor Red
    }
}

Write-Host "操作完成!" -ForegroundColor Cyan