# Tushare全能数据下载系统

**版本**: 2.1
**更新时间**: 2025-01-11
**新增功能**: 实时进度显示和数据预览

## 📋 概述

这是Tushare全能数据下载系统的专用目录，包含了完整的Tushare Pro API数据下载解决方案。

## 📁 目录结构

```text
tushare/
├── README.md                    # 本文档
├── tushare_main.py              # 主控制器和CLI入口
├── tushare_config.py            # 配置管理系统
├── tushare_downloader.py   # 全能数据下载器（带进度显示）
├── tushare_scheduler.py         # 智能任务调度器
├── tushare_storage.py           # 高性能存储管理器
├── tushare_quality_manager.py   # 数据质量管理器
├── tushare_download_utils.py    # 进度显示和数据预览工具
└── test_progress_display.py     # 进度显示功能测试脚本
```

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装依赖（基础）
pip install tushare pandas numpy loguru

# 安装进度显示相关依赖（推荐）
pip install tqdm tabulate

# 可选依赖（用于更多存储格式）
pip install pyarrow fastparquet tables

# 设置Tushare Token（必需）
export TUSHARE_TOKEN="your_tushare_token_here"
```

### 2. 运行系统

#### 方式一：使用便捷启动脚本（推荐）

```bash
# 在data_downloaders目录下运行
python run_tushare.py --create-config
python run_tushare.py --mode full
```

#### 方式二：直接运行主程序

```bash
# 在tushare目录下运行
python tushare_main.py --create-config
python tushare_main.py --mode full
```

### 3. 命令行选项

```bash
# 创建默认配置
python tushare_main.py --create-config

# 完整数据下载
python tushare_main.py --mode full

# 定时下载服务
python tushare_main.py --mode scheduled

# 数据质量检查
python tushare_main.py --mode quality --data-path data.csv

# 生成系统报告
python tushare_main.py --mode report

# 查看帮助
python tushare_main.py --help
```

## 📊 数据下载策略

- **1m/5m数据**: 下载最近3年历史数据
- **其他数据**: 下载全部历史数据
- **API优先级**: 高优先级数据优先下载

## 🎯 指定股票下载

### 方法1：使用单只股票脚本
```bash
# 下载单只股票数据
python download_single_stock.py

# 结果：只下载000001.SZ的数据
📊 目标股票: ['000001.SZ']
📈 成功API: 4
❌ 失败API: 0
```

### 方法2：修改配置文件
```python
from tushare_downloader import TushareFullDataDownloader, DataDownloadConfig

# 配置指定股票
config = DataDownloadConfig(
    token='your_token',
    target_symbols=['000001.SZ', '000002.SZ', '600000.SH'],  # 指定股票列表
    save_format='csv'
)

downloader = TushareFullDataDownloader(config)
downloader.download_all_data(priority_range=(1, 2))
```

### 方法3：下载多只股票
```python
# 配置多只股票
target_stocks = [
    '000001.SZ',  # 平安银行
    '000002.SZ',  # 万科A
    '600000.SH',  # 浦发银行
    '600036.SH',  # 招商银行
    '000858.SZ'   # 五粮液
]

config = DataDownloadConfig(
    target_symbols=target_stocks,
    save_format='csv'
)
```

## 🏛️ A股全市场下载

### 方法1：下载核心数据（推荐）
```bash
# 下载A股核心数据（优先级1-2）
python download_all_a_shares.py --mode core

# 预计下载内容：
# • 5,000+ 只股票的基础信息
# • 日线、周线、月线行情数据
# • 复权因子和基本面数据
# • 涨跌停数据
# 预计积分: 5,000-15,000分
# 预计时间: 2-4小时
# 预计数据量: 100GB-500GB
```

### 方法2：下载完整数据
```bash
# 下载A股完整数据（优先级1-6）
python download_all_a_shares.py --mode extended

# 下载内容包括：
# • 核心数据（优先级1-2）
# • 技术指标数据（优先级3-4）
# • 行业概念数据（优先级5-6）
# 预计积分: 15,000-30,000分
# 预计时间: 6-12小时
# 预计数据量: 500GB-1TB
```

### 方法3：限制股票数量下载
```python
# 限制前100只股票
config = DataDownloadConfig(
    target_symbols=None,  # 全部股票
    save_format='csv',
    max_workers=2,
    request_delay=0.3
)

# 手动限制股票数量
downloader = TushareFullDataDownloader(config)
downloader.load_basic_info()
downloader.stock_list = downloader.stock_list[:100]  # 只取前100只
```

## ⚙️ 配置说明

系统会自动在当前目录创建 `tushare_config.json` 配置文件。主要配置项：

- **download**: 下载相关配置
- **scheduler**: 任务调度配置
- **storage**: 存储管理配置
- **quality**: 质量检查配置

## 📈 进度显示和数据预览

### 新增功能特性

1. **实时进度显示**
   - 美观的进度条，显示下载进度
   - 实时统计：成功/失败任务数、记录数、积分消耗
   - 预估剩余时间

2. **数据预览功能**
   - 下载初期显示数据样本（前几行）
   - 自动格式化表格显示
   - 数据质量信息：缺失值、重复行、基本统计

3. **多种显示模式**
   - `default`: 标准进度条和数据预览
   - `detailed`: 详细模式，更多信息
   - `minimal`: 最简模式，核心信息
   - `quiet`: 静默模式，最少输出
   - `silent`: 完全静默

### 进度显示配置

```python
# 在配置文件中设置进度显示选项
config = DataDownloadConfig(
    enable_progress_bar=True,        # 启用进度条
    show_data_preview=True,          # 显示数据预览
    preview_rows=5,                  # 预览行数
    progress_preset="detailed"       # 进度显示模式
)
```

### 测试进度显示

```bash
# 测试进度显示功能
python test_progress_display.py
```

测试结果显示：

- ✅ 进度条显示正常
- ✅ 数据预览功能完整
- ✅ 多种显示模式工作正常
- ✅ 统计信息准确

## 🛠️ 故障排除

### 常见问题

1. **Token未配置**
   ```bash
   export TUSHARE_TOKEN="your_token_here"
   ```

2. **积分不足**
   - 调整配置中的 `daily_points_limit`
   - 使用积分更高的Tushare账户

3. **网络连接问题**
   - 增加 `request_delay` 参数
   - 检查网络连接

## 📚 详细文档

更详细的使用说明请参考上层的 `TUSHARE_README.md` 文档。

## 🤝 技术支持

如有问题，请查看：
1. 日志文件：`tushare_data/logs/tushare_download.log`
2. 系统报告：运行 `--mode report` 生成
3. GitHub Issues：提交详细的问题报告

---

**🎉 开始使用Tushare全能数据下载系统！**
