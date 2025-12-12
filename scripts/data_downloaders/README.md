# 数据下载器系统

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Qlib Compatible](https://img.shields.io/badge/qlib-compatible-green.svg)](https://github.com/microsoft/qlib)

## 概述

数据下载器系统是Qlib量化投资平台的重要组成部分，提供多数据源、高性能、可配置的金融数据下载能力。系统支持三大主要数据提供商：

- **Tushare** - 专业金融数据接口，提供股票、基金、期货、债券等全品类数据
- **QMT** - 迅投QMT量化交易平台，提供高频tick级实时数据
- **AKShare** - 开源金融数据接口，提供丰富的免费金融数据

## 🚀 特性

### 核心特性
- **多数据源支持** - 统一接口访问Tushare、QMT、AKShare三大数据源
- **高性能下载** - 多线程并发下载，智能限流控制
- **数据质量保证** - 自动数据验证、清洗、去重
- **灵活配置** - 统一配置管理，支持环境变量和配置文件
- **存储优化** - 多种存储格式，压缩存储，自动索引
- **进度管理** - 断点续传，进度监控，详细日志

### 技术特性
- **模块化设计** - 清晰的架构分层，易于扩展和维护
- **异常处理** - 完善的错误处理和重试机制
- **资源管理** - 内存优化，网络连接池，缓存机制
- **监控报告** - 实时监控，下载统计，性能分析

## 📁 项目结构

```
scripts/data_downloaders/
├── tushare/                         # Tushare数据下载器
│   ├── tushare_downloader.py        # 主下载器
│   ├── tushare_main.py             # 主程序入口
│   ├── tushare_scheduler.py        # 任务调度器
│   ├── tushare_storage.py          # 存储管理
│   ├── tushare_quality_manager.py  # 数据质量管理
│   ├── tushare_progress_manager.py # 进度管理
│   ├── tushare_debug_config.py     # 配置调试工具
│   ├── tushare_debug_storage.py    # 存储调试工具
│   ├── run_tushare.py              # 运行脚本
│   └── test_tushare.py             # 测试文件
├── qmt/                           # QMT数据下载器
│   ├── qmt_downloader.py          # 主下载器
│   ├── qmt_quick_start.py         # 快速启动
│   ├── qmt_diagnostic.py          # 诊断工具
│   ├── test_qmt.py                # 测试文件
│   └── run_qmt_universal.py       # 运行脚本
├── akshare/                       # AKShare数据下载器
│   ├── akshare_downloader.py      # 主下载器
│   ├── akshare_data_processor.py  # 数据处理器
│   ├── akshare_universal_downloader.py  # 通用下载器
│   ├── akshare_master_downloader.py     # 主下载器
│   ├── akshare_unified_downloader.py    # 统一下载器
│   ├── akshare_quick_start.py    # 快速启动
│   └── test_akshare.py           # 测试文件
├── examples/                       # 使用示例
│   ├── tushare_example.py         # Tushare示例
│   ├── qmt_example.py            # QMT示例
│   └── akshare_example.py        # AKShare示例
├── download_utils.py              # 下载工具
└── README.md                      # 主文档
```

## 🛠️ 安装和配置

### 环境要求

- **Python**: 3.8+
- **操作系统**: Windows, Linux, macOS
- **内存**: 建议4GB以上
- **存储**: 建议10GB以上可用空间

### 依赖安装

```bash
# 安装基础依赖
pip install pandas numpy loguru pyarrow

# 安装Tushare依赖
pip install tushare

# 安装QMT依赖（需要先安装QMT客户端）
pip install xtquant

# 安装AKShare依赖
pip install akshare
```

### 配置设置

#### 1. 环境变量配置

创建 `.env.data` 文件：

```bash
# Tushare配置
TUSHARE_TOKEN=your_tushare_token_here
TUSHARE_DATA_DIR=./tushare_data
TUSHARE_CACHE_DIR=./tushare_cache
TUSHARE_LOG_LEVEL=INFO
TUSHARE_POINTS_PER_MINUTE=500

# QMT配置
QMT_DATA_DIR=./qmt_data
QMT_CACHE_DIR=./qmt_cache
QMT_LOG_LEVEL=INFO
QMT_MAX_WORKERS=4

# AKShare配置
AKSHARE_DATA_DIR=./akshare_data
AKSHARE_CACHE_DIR=./akshare_cache
AKSHARE_LOG_LEVEL=INFO
AKSHARE_MAX_WORKERS=4

# 全局配置
GLOBAL_MAX_WORKERS=8
GLOBAL_RETRY_COUNT=3
GLOBAL_TIMEOUT=30.0
```

#### 2. 统一配置管理

系统使用 `scripts/data_collector/config_manager.py` 进行统一配置管理：

```python
from config_manager import ConfigManager

# 创建配置管理器
config_manager = ConfigManager(load_data_config=True)

# 获取各数据提供商配置
tushare_config = config_manager.get_tushare_config()
qmt_config = config_manager.get_qmt_config()
akshare_config = config_manager.get_akshare_config()
```

## 📖 使用指南

### Tushare使用示例

```python
# 基础使用
from tushare_downloader import TushareDownloadSystem

# 创建下载系统
system = TushareDownloadSystem()
system.initialize()

# 下载数据
tasks = [
    {
        'symbol': '000001.SZ',
        'frequency': 'daily',
        'start_date': '2024-01-01',
        'end_date': '2024-12-31'
    }
]
results = system.download_data(tasks)
```

### QMT使用示例

```python
# 快速启动
from qmt_quick_start import QuickDataCollector

# 创建收集器
collector = QuickDataCollector()

# 检查连接
if collector.check_connection():
    # 下载数据
    data = collector.download_daily_data(['000001.SZ'], '2024-01-01', '2024-12-31')
```

### AKShare使用示例

```python
# 使用下载器
from akshare_downloader import AKShareDownloader

# 创建下载器
downloader = AKShareDownloader()

# 下载指数数据
data = downloader.download_index_data(['sh000001', 'sz399001'])

# 保存数据
downloader.save_data(data, 'index_data.csv')
```

## 🏃‍♂️ 快速开始

### 1. Tushare快速开始

```bash
# 设置Token（环境变量）
export TUSHARE_TOKEN=your_token_here

# 运行下载器
python scripts/data_downloaders/tushare/run_tushare.py --mode daily --symbols 000001.SZ

# 运行示例
python scripts/data_downloaders/examples/tushare_example.py
```

### 2. QMT快速开始

```bash
# 启动QMT客户端并登录

# 检查连接状态
python scripts/data_downloaders/qmt/run_qmt_universal.py status

# 测试下载
python scripts/data_downloaders/qmt/run_qmt_universal.py test

# 运行示例
python scripts/data_downloaders/examples/qmt_example.py
```

### 3. AKShare快速开始

```bash
# 运行快速启动
python scripts/data_downloaders/akshare/akshare_quick_start.py

# 运行示例
python scripts/data_downloaders/examples/akshare_example.py
```

## 📊 数据类型和格式

### 支持的数据类型

| 数据类型 | Tushare | QMT | AKShare | 描述 |
|---------|---------|-----|---------|------|
| 股票日线 | ✅ | ✅ | ✅ | 日线OHLCV数据 |
| 股票分钟线 | ✅ | ✅ | ✅ | 1分钟、5分钟、15分钟、30分钟、60分钟 |
| Tick数据 | ❌ | ✅ | 部分支持 | 逐笔成交数据 |
| 指数数据 | ✅ | ✅ | ✅ | 主要指数行情 |
| 宏观数据 | ✅ | ❌ | ✅ | CPI、GDP等宏观数据 |
| 期货数据 | ✅ | 部分支持 | ✅ | 期货合约数据 |
| 基金数据 | ✅ | ❌ | ✅ | 公募基金数据 |

### 数据格式

- **输入格式**: 统一的DownloadTask格式
- **输出格式**: pandas DataFrame格式
- **存储格式**: CSV、Parquet、HDF5等
- **压缩格式**: gzip、snappy、lz4

## 🔧 高级配置

### 并发控制

```python
# 配置并发参数
config = {
    'max_workers': 8,           # 最大工作线程数
    'rate_limit': 100,          # 每秒请求数限制
    'retry_count': 3,           # 重试次数
    'timeout': 30,              # 请求超时时间
    'batch_size': 100           # 批处理大小
}
```

### 存储配置

```python
# 配置存储选项
storage_config = {
    'format': 'parquet',        # 存储格式
    'compression': 'snappy',    # 压缩算法
    'partition_by': 'date',     # 分区字段
    'index_columns': ['symbol', 'date']  # 索引列
}
```

### 质量检查

```python
# 配置质量检查规则
quality_config = {
    'check_duplicates': True,       # 检查重复数据
    'check_missing_values': True,   # 检查缺失值
    'check_data_range': True,       # 检查数据范围
    'auto_fix': True,              # 自动修复
    'quality_threshold': 0.95      # 质量阈值
}
```

## 📈 性能优化

### 下载性能优化

1. **并发下载**: 使用多线程并发下载
2. **智能限流**: 根据API限制自动调节下载速度
3. **批量处理**: 批量获取数据，减少网络开销
4. **缓存机制**: 缓存已下载的数据，避免重复下载

### 存储性能优化

1. **列式存储**: 使用Parquet等列式存储格式
2. **数据压缩**: 使用高效压缩算法
3. **分区存储**: 按日期、股票代码等分区存储
4. **索引优化**: 建立合适的索引加速查询

### 内存优化

1. **流式处理**: 使用流式处理避免内存溢出
2. **分块读取**: 分块读取大文件
3. **垃圾回收**: 及时释放不需要的数据
4. **内存监控**: 监控内存使用情况

## 🐛 故障排除

### 常见问题

#### 1. Tushare Token问题
```bash
# 错误：API限制
Tushare API limit exceeded

# 解决：检查Token和积分限制
export TUSHARE_TOKEN=your_correct_token
export TUSHARE_POINTS_PER_MINUTE=450  # 留出余量
```

#### 2. QMT连接问题
```bash
# 错误：QMT连接失败
Cannot connect to QMT

# 解决：
1. 确保QMT客户端已启动
2. 确保已登录QMT账户
3. 检查xtquant库版本
4. 运行诊断工具：python qmt_diagnostic.py
```

#### 3. AKShare网络问题
```bash
# 错误：网络超时
Network timeout occurred

# 解决：
1. 检查网络连接
2. 增加超时时间
3. 使用代理设置
4. 减少并发数量
```

### 调试工具

#### Tushare调试
```bash
# 运行调试工具
python tushare_debug_config.py    # 配置调试
python tushare_debug_storage.py   # 存储调试
python test_tushare.py           # 功能测试
```

#### QMT诊断
```bash
# 运行诊断工具
python qmt_diagnostic.py         # 完整诊断
python run_qmt_universal.py status  # 连接检查
```

#### AKShare测试
```bash
# 运行测试工具
python test_akshare.py          # 功能测试
python akshare_quick_start.py   # 快速验证
```

## 📚 文档和资源

### 详细文档
- [快速开始指南](QUICK_START.md)
- [API参考文档](API_REFERENCE.md)
- [Tushare详细说明](tushare/TUSHARE_README.md)
- [QMT详细说明](qmt/QMT_README.md)
- [AKShare详细说明](akshare/AKSHARE_README.md)

### 示例代码
- [使用示例](examples/)
- [测试用例](test_*.py)
- [配置模板](config_*.yaml)

### 外部资源
- [Tushare官方文档](https://tushare.pro/document/2)
- [QMT官方网站](https://www.xtquant.com/)
- [AKShare官方文档](https://www.akshare.xyz/)
- [Qlib官方文档](https://qlib.readthedocs.io/)

## 🤝 贡献指南

### 开发环境设置

```bash
# 克隆项目
git clone https://github.com/microsoft/qlib.git
cd qlib

# 安装开发依赖
pip install -e .[dev]

# 进入下载器目录
cd scripts/data_downloaders
```

### 代码规范

1. **命名规范**: 遵循PEP 8命名规范
2. **文档规范**: 使用Google风格的docstring
3. **测试覆盖**: 新功能必须包含测试用例
4. **提交规范**: 使用语义化提交信息

### 提交流程

```bash
# 创建功能分支
git checkout -b feature/your-feature-name

# 提交代码
git add .
git commit -m "feat: add new downloader feature"

# 推送分支
git push origin feature/your-feature-name

# 创建Pull Request
```

## 📄 许可证

本项目采用MIT许可证，详见[LICENSE](../../../LICENSE)文件。

## 🆘 支持

### 获取帮助
- 📧 邮件支持: qlib@microsoft.com
- 💬 GitHub讨论: [GitHub Discussions](https://github.com/microsoft/qlib/discussions)
- 🐛 问题报告: [GitHub Issues](https://github.com/microsoft/qlib/issues)
- 📖 文档: [Qlib Documentation](https://qlib.readthedocs.io/)

### 更新日志

**v1.0.0** (2025-01-11)
- ✨ 重大重构：统一文件命名规范
- 🔧 优化：集成ConfigManager统一配置管理
- 📚 文档：完整重写文档体系
- 🐛 修复：Pandas 3.0兼容性问题
- ⚡ 性能：提升下载速度和稳定性

---

*最后更新：2025-01-11*