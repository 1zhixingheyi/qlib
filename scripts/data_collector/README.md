# Qlib 统一数据下载器

基于KISS原则的多数据源统一调度配置系统，支持QMT、Baostock、Tushare、AKShare等多个数据源的智能选择和自动切换。

## 🎯 特性

- **多数据源支持**: QMT、Baostock、Tushare、AKShare
- **智能优先级调度**: 根据数据类型和成本自动选择最优数据源
- **自动故障切换**: 数据源失败时自动切换到备用源
- **配置文件驱动**: 简单的YAML配置管理
- **统一API接口**: 一套接口支持所有数据源
- **完整的错误处理**: 详细的日志和错误信息
- **KISS原则**: 简单易用，最小化架构复杂度

## 🚀 快速开始

### 1. 基本使用

```bash
# 下载单只股票的日线数据
python download.py --instruments "000001.SZ" --intervals "1d"

# 下载多只股票的多种周期数据
python download.py --instruments "000001.SZ,600000.SH" --intervals "1d,1min,5min"

# 使用简化的股票代码格式
python download.py --instruments "000001,600000" --intervals "1d"
```

### 2. 高级使用

```bash
# 指定日期范围和保存目录
python download.py --instruments "000001.SZ" --intervals "1d" \
  --start-date "2024-01-01" --end-date "2024-12-31" \
  --save-dir "my_data"

# 使用自定义配置文件
python download.py --instruments "000001.SZ" --intervals "1d" \
  --config "custom_config.yaml"

# 详细输出
python download.py --instruments "000001.SZ" --intervals "1d" --verbose

# 静默模式
python download.py --instruments "000001.SZ" --intervals "1d" --quiet
```

### 3. 工具命令

```bash
# 测试所有收集器
python download.py --test-collectors

# 查看当前配置
python download.py --show-config

# 查看支持的股票代码示例
python download.py --list-symbols
```

## 📋 Python API 使用

### 1. 简单API

```python
from scheduler import download_a_share_data

# 下载多只股票的多种数据周期
result = download_a_share_data(
    instruments=["000001.SZ", "600000.SH"],
    intervals=["1d", "1min"],
    start_date="2024-01-01",
    end_date="2024-12-31",
    save_dir="my_data"
)

if result["all_success"]:
    print("数据下载成功!")
else:
    print("部分下载失败")
```

### 2. 使用下载器

```python
from scheduler import UnifiedDataDownloader

# 创建下载器
downloader = UnifiedDataDownloader()

# 下载日线数据
result = downloader.download_daily_data(
    instruments=["000001.SZ", "600000.SH"],
    save_dir="daily_data"
)

# 下载分钟线数据
result = downloader.download_minute_data(
    instruments=["000001.SZ"],
    save_dir="minute_data"
)
```

## ⚙️ 配置文件

配置文件位于 `config/data_source_config.yaml`：

```yaml
# 数据源优先级配置
data_sources:
  # 日线数据优先级
  daily:
    - name: "qmt"
      priority: 1
      enabled: true
      cost_points: 0
      description: "QMT本地数据源，速度快，质量高"
    - name: "baostock"
      priority: 2
      enabled: true
      cost_points: 0
      description: "Baostock免费数据源，支持沪深300"
    - name: "akshare"
      priority: 3
      enabled: true
      cost_points: 0
      description: "AKShare开源数据源，数据丰富"

# 全局设置
global_settings:
  auto_switch_enabled: true
  max_retries: 2
  max_workers: 4
  default_save_dir: "E:/Database/.qlib/qlib_data/cn_data/raw"
```

## 🧪 测试

### 运行所有测试

```bash
# 运行测试套件
cd tests
python run_tests.py

# 或者使用unittest
python -m unittest discover -s . -p "test_*.py" -v
```

### 测试覆盖率

```bash
# 安装coverage
pip install coverage

# 运行测试并生成覆盖率报告
coverage run run_tests.py
coverage report -m
coverage html
```

## 📊 支持的股票代码格式

### 标准格式
- `000001.SZ` - 深圳证券交易所
- `600000.SH` - 上海证券交易所
- `300001.SZ` - 创业板

### 简化格式（自动推断市场）
- `000001` → `000001.SZ`
- `600000` → `600000.SH`
- `300001` → `300001.SZ`

## 🕐 支持的数据周期

- `1d` / `daily` - 日线数据
- `1min` / `minute` - 1分钟线数据
- `5min` - 5分钟线数据
- `tick` - Tick级数据（仅QMT支持）

## 🏗️ 架构设计

```
scripts/data_collector/
├── scheduler.py              # 统一调度器
├── download.py               # 命令行工具
├── config/
│   └── data_source_config.yaml  # 配置文件
├── qmt/
│   └── collector.py          # QMT收集器
├── baostock/
│   └── collector.py          # Baostock收集器
├── akshare/
│   └── collector.py          # AKShare收集器
├── tushare/
│   └── collector.py          # Tushare收集器
├── tests/
│   ├── test_scheduler.py     # 单元测试
│   ├── test_integration.py  # 集成测试
│   └── run_tests.py         # 测试运行器
├── yahoo/                    # Yahoo Finance数据收集器（原有）
├── fund/                     # 基金数据收集器（原有）
├── cn_index/                 # CN指数数据收集器（原有）
├── us_index/                 # US指数数据收集器（原有）
└── contrib/                  # 辅助功能（原有）
```

## 🔄 与现有Qlib流程集成

```bash
# 1. 使用统一调度器下载数据
python scripts/data_collector/download.py --instruments "000001.SZ,600000.SH" --intervals "1d,1min"

# 2. 数据标准化（现有流程）
python scripts/dump_bin.py --csv_path data/csv --qlib_dir data/qlib_bin --region cn

# 3. 数据质量检查（现有流程）
python scripts/check_data_health.py check_data --qlib_dir data/qlib_bin
```

## 原有数据收集器

### 传统数据收集器
- **yahoo**: 从Yahoo Finance获取美股/中股数据
- **fund**: 从http://fund.eastmoney.com获取基金数据
- **cn_index**: 从http://www.csindex.com.cn获取中国指数数据
- **us_index**: 从https://en.wikipedia.org/wiki获取美国指数数据
- **contrib**: 辅助功能脚本

### 数据集描述

|             | Basic data                                                                                                       |
|------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------|
| Features    | **Price/Volume**: <br>&nbsp;&nbsp; - $close/$open/$low/$high/$volume/$change/$factor                             |
| Calendar    | **\<freq>.txt**: <br>&nbsp;&nbsp; - day.txt<br>&nbsp;&nbsp;  - 1min.txt                                          |
| Instruments | **\<market>.txt**: <br>&nbsp;&nbsp; - required: **all.txt**; <br>&nbsp;&nbsp;  - csi300.txt/csi500.txt/sp500.txt |

这个统一数据下载器完全兼容现有的Qlib数据处理流程，可以无缝集成到现有的量化投资工作流中。


## Custom Data Collection

> Specific implementation reference: https://github.com/microsoft/qlib/tree/main/scripts/data_collector/yahoo

1. Create a dataset code directory in the current directory
2. Add `collector.py`
   - add collector class:
     ```python
     CUR_DIR = Path(__file__).resolve().parent
     sys.path.append(str(CUR_DIR.parent.parent))
     from data_collector.base import BaseCollector, BaseNormalize, BaseRun
     class UserCollector(BaseCollector):
         ...
     ```
   - add normalize class:
     ```python
     class UserNormalzie(BaseNormalize):
         ...
     ```
   - add `CLI` class:
     ```python
     class Run(BaseRun):
         ...
     ```
3. add `README.md`
4. add `requirements.txt`


## Description of dataset

  |             | Basic data                                                                                                       |
  |------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------|
  | Features    | **Price/Volume**: <br>&nbsp;&nbsp; - $close/$open/$low/$high/$volume/$change/$factor                             |
  | Calendar    | **\<freq>.txt**: <br>&nbsp;&nbsp; - day.txt<br>&nbsp;&nbsp;  - 1min.txt                                          |
  | Instruments | **\<market>.txt**: <br>&nbsp;&nbsp; - required: **all.txt**; <br>&nbsp;&nbsp;  - csi300.txt/csi500.txt/sp500.txt |

  - `Features`: data, **digital**
    - if not **adjusted**, **factor=1**

### Data-dependent component

> To make the component running correctly, the dependent data are required

  | Component      | required data                                     |
  |---------------------------------------------------|--------------------------------|
  | Data retrieval | Features, Calendar, Instrument                    |
  | Backtest       | **Features[Price/Volume]**, Calendar, Instruments |