#!/usr/bin/env pwsh
# -*- coding: utf-8 -*-

"""
PowerShell数据下载启动器
支持多种数据源的统一下载体验

作者: Claude Code Assistant
创建时间: 2024-12-12
"""

# 设置项目根目录
$ProjectRoot = "E:\AI\AI_project\qlib"
Set-Location $ProjectRoot

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "        Qlib 数据下载工具 - PowerShell 版" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host ""

# 检查Python环境
try {
    $PythonVersion = python --version 2>&1
    Write-Host "✓ Python环境: $PythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ 未找到Python环境，请先安装Python" -ForegroundColor Red
    exit 1
}

# 检查必要依赖
Write-Host ""
Write-Host "检查依赖包..." -ForegroundColor Yellow
try {
    python -c "import tqdm, tabulate, pandas" 2>$null
    Write-Host "✓ 核心依赖包已安装" -ForegroundColor Green
} catch {
    Write-Host "⚠️  正在安装必要依赖..." -ForegroundColor Yellow
    pip install tqdm tabulate pandas numpy psutil
}

# 显示菜单
function Show-Menu {
    Write-Host ""
    Write-Host "请选择数据下载选项:" -ForegroundColor Cyan
    Write-Host "1. QMT数据下载 (需要QMT客户端)" -ForegroundColor White
    Write-Host "2. QMT数据下载 - 优化版" -ForegroundColor White
    Write-Host "3. QMT历史数据测试下载" -ForegroundColor White
    Write-Host "4. Tushare数据下载 (需要token)" -ForegroundColor White
    Write-Host "5. AKShare数据下载" -ForegroundColor White
    Write-Host "6. 运行统一下载工具测试" -ForegroundColor White
    Write-Host "7. 安装/更新依赖包" -ForegroundColor White
    Write-Host "0. 退出" -ForegroundColor White
    Write-Host ""
}

# 主循环
do {
    Show-Menu
    $Choice = Read-Host "请输入选项 (0-7)"

    switch ($Choice) {
        "1" {
            Write-Host "`n启动QMT数据下载..." -ForegroundColor Green
            python scripts_custom/qmt_data_downloader.py
        }
        "2" {
            Write-Host "`n启动QMT优化版数据下载..." -ForegroundColor Green
            python scripts_custom/qmt_data_downloader_optimized.py
        }
        "3" {
            Write-Host "`n启动QMT历史数据测试下载..." -ForegroundColor Green
            python scripts_custom/download_qmt_history_data.py
        }
        "4" {
            $Token = Read-Host "请输入Tushare token (留空使用环境变量)"
            if ($Token) {
                $env:TUSHARE_TOKEN = $Token
            }
            Write-Host "`n启动Tushare数据下载..." -ForegroundColor Green
            python scripts/data_downloaders/tushare/tushare_full_downloader.py
        }
        "5" {
            Write-Host "`n启动AKShare数据下载..." -ForegroundColor Green
            python scripts/data_downloaders/akshare/akshare_universal_downloader.py
        }
        "6" {
            Write-Host "`n运行统一下载工具测试..." -ForegroundColor Green
            python scripts/data_downloaders/integration_example.py
        }
        "7" {
            Write-Host "`n安装/更新依赖包..." -ForegroundColor Yellow
            pip install --upgrade tqdm tabulate pandas numpy psutil
            try {
                pip install akshare tushare xtquant
                Write-Host "✅ 可选依赖安装完成" -ForegroundColor Green
            } catch {
                Write-Host "⚠️  部分可选依赖安装失败，这很正常" -ForegroundColor Yellow
            }
        }
        "0" {
            Write-Host "`n退出程序" -ForegroundColor Cyan
            break
        }
        default {
            Write-Host "`n❌ 无效选项，请重新选择" -ForegroundColor Red
        }
    }

    if ($Choice -ne "0") {
        Write-Host "`n按任意键继续..."
        $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    }
} while ($Choice -ne "0")

Write-Host "`n感谢使用Qlib数据下载工具！" -ForegroundColor Cyan