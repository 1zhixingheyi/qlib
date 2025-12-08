# QMT数据下载完整指南

## 📋 概述

本指南提供完整的QMT数据下载解决方案，确保下载的数据符合qlib项目标准格式，并按照您指定的时间范围进行下载。

## 🎯 下载时间范围配置

| 数据类型 | 时间范围 | 说明 | 存储估算 |
|---------|---------|------|---------|
| **Tick数据** | 最近6个月 | 高精度分笔数据 | ~500GB/年 |
| **1分钟数据** | 最近3年 | 分钟级K线数据 | ~200GB/年 |
| **5分钟数据** | 最近3年 | 5分钟K线数据 | ~40GB/年 |
| **日线数据** | 2019年1月后 | 日K线数据 | ~1GB/年 |

## 🗂️ 目录结构（qlib标准）

```
qlib_data/
├── instruments/                 # 股票列表
│   └── all_stocks.json        # 所有股票信息
├── calendars/                  # 交易日历
│   └── day.txt               # 交易日列表
├── features/                   # 特征数据
│   ├── daily/                 # 日线数据
│   │   ├── 000001_SZ.csv
│   │   └── 600000_SH.csv
│   ├── 1min/                 # 1分钟数据
│   ├── 5min/                 # 5分钟数据
│   └── tick/                 # tick数据
├── dump/                      # 缓存数据
└── format_examples/           # 格式示例
    ├── daily_example.csv
    ├── minute_example.csv
    └── tick_example.csv
```

## 📊 数据格式标准

### 日线数据格式 (CSV)

```csv
datetime,open,high,low,close,volume,instrument
2024-01-01,10.0,10.5,9.8,10.5,1000000,000001.SZ
2024-01-02,10.5,10.8,10.2,10.8,1200000,000001.SZ
```

### 分钟数据格式 (CSV)

```csv
datetime,open,high,low,close,volume,instrument
2024-01-01 09:30:00,10.0,10.2,9.9,10.1,50000,000001.SZ
2024-01-01 09:31:00,10.1,10.3,10.0,10.2,60000,000001.SZ
```

### Tick数据格式 (CSV)

```csv
datetime,price,volume,amount,instrument
2024-01-01 09:30:00,10.01,100,1001.0,000001.SZ
2024-01-01 09:30:01,10.02,200,2004.0,000001.SZ
```

## 🚀 快速使用

### 1. 基础下载（推荐）

```bash
# 下载沪深300日线数据
python qlib_compatible_downloader.py --market csi300 --period 1d

# 下载沪深300所有周期数据
python qlib_compatible_downloader.py --market csi300 --period all

# 下载全部A股数据（谨慎，数据量很大）
python qlib_compatible_downloader.py --market all --period 1d
```

### 2. 自定义下载

```bash
# 下载特定数量股票
python qlib_compatible_downloader.py --market csi300 --period 1d --stocks 50

# 指定数据目录
python qlib_compatible_downloader.py --data-dir my_qlib_data --period all

# 仅下载分钟数据
python qlib_compatible_downloader.py --market csi300 --period 1m
python qlib_compatible_downloader.py --market csi300 --period 5m
```

### 3. 高频数据下载（tick）

```bash
# 下载tick数据采样（推荐）
python qlib_compatible_downloader.py --market csi300 --period tick --stocks 10
```

## ⚙️ 配置选项

### 股票池选择

- **csi300**: 沪深300成分股（~300只）
- **csi500**: 中证500成分股（~500只）
- **all**: 全部A股（~5000只）

### 下载参数

- **--market**: 股票池选择
- **--period**: 数据周期（tick/1m/5m/1d/all）
- **--stocks**: 股票数量限制
- **--data-dir**: 数据存储目录

## 📝 配置文件说明

### qlib_download_config.json

```json
{
  "download_time_ranges": {
    "tick": {
      "start_date": "20240601",
      "end_date": "20241209",
      "description": "Tick数据（最近6个月）"
    },
    "1m": {
      "start_date": "20211209",
      "end_date": "20241209",
      "description": "1分钟数据（最近3年）"
    },
    "5m": {
      "start_date": "20211209",
      "end_date": "20241209",
      "description": "5分钟数据（最近3年）"
    },
    "1d": {
      "start_date": "20190101",
      "end_date": "20241209",
      "description": "日线数据（2019年后）"
    }
  }
}
```

## 🔧 数据验证

### 验证数据格式

```bash
# 验证已下载的数据格式
python data_format_validator.py

# 仅生成格式示例
python data_format_validator.py --generate-examples
```

## 📊 脚本功能对比

| 脚本名称 | 主要功能 | 适用场景 | 复杂度 |
|---------|---------|---------|--------|
| `qlib_compatible_downloader.py` | qlib标准格式下载 | 生产环境 | 高 |
| `quick_download.py` | 快速测试下载 | 开发测试 | 低 |
| `qmt_data_downloader.py` | 完整功能下载 | 高级用户 | 高 |
| `fixed_downloader.py` | 修复格式兼容 | 问题修复 | 中 |
| `data_format_validator.py` | 数据格式验证 | 质量检查 | 中 |

## ⚙️ 配置选项

### 通用参数

- `--market`: 股票池选择 (csi300/csi500/all)
- `--period`: 数据周期 (tick/1m/5m/1d/all)
- `--stocks`: 股票数量限制
- `--data-dir`: 数据存储目录

### 股票池说明

- **csi300**: 沪深300成分股 (~300只)
- **csi500**: 中证500成分股 (~500只)
- **all**: 全部A股 (~5000只)

## 🔍 故障排除

### 常见问题及解决方案

#### 1. QMT连接问题

```bash
# 检查QMT状态
python -c "
from xtquant import xtdata
result = xtdata.connect()
print(f'连接状态: {result}')
"
```

#### 2. 数据为空

```bash
# 检查股票列表
python -c "
from xtquant import xtdata
stocks = xtdata.get_stock_list_in_sector('沪深300')
print(f'股票数量: {len(stocks) if stocks else 0}')
"
```

#### 3. 格式不兼容

```bash
# 验证数据格式
python data_format_validator.py

# 查看标准示例
cat qlib_data/format_examples/daily_example.csv
```

#### 4. 下载速度慢

- 减少股票数量：`--stocks 10`
- 使用快速下载器：`quick_download.py`
- 增加下载间隔时间

## 📈 性能建议

### 存储优化

- 使用SSD存储提高I/O性能
- 预留足够的磁盘空间
- 定期清理过期数据

### 网络优化

- 在网络较好的时间下载
- 避免高峰期下载
- 使用稳定的网络连接

### 批次优化

- 合理设置批次大小（建议20-50）
- 适当的延迟避免请求过频
- 分时段下载大量数据

## 📞 技术支持

### 日志文件

下载过程中会生成详细日志：

- `qlib_data/download_log_*.log`
- `qlib_data/validation_report.json`

### 错误处理

- 自动重试机制（默认3次）
- 详细的错误信息记录
- 断点续传支持

### 联系支持

如遇到问题，请提供：

1. 错误日志文件
2. 使用的命令和参数
3. QMT客户端版本
4. 系统环境信息

---

## 🎉 开始使用

### 立即开始

```bash
# 进入脚本目录
cd scripts_custom

# 下载沪深300日线数据
python qlib_compatible_downloader.py --market csi300 --period 1d
```

### 查看更多选项

```bash
# 查看命令行帮助
python qlib_compatible_downloader.py --help
python quick_download.py --help
python data_format_validator.py --help
```

**祝您使用愉快！** 🚀

---

## 📝 更新日志

### 2024-12-09

- ✅ 创建qlib兼容数据下载器
- ✅ 配置标准时间范围
- ✅ 实现数据格式验证
- ✅ 添加完整使用指南
- ✅ 目录重命名为scripts_custom

---

**最后更新**: 2024年12月
**维护者**: Claude Code Assistant

`✶ Insight ─────────────────────────────────────`
配置管理标准化：通过创建专门的配置设置工具，我们实现了QMT配置的标准化管理，用户可以通过交互式工具快速设置和测试配置，大大降低了使用门槛。
参数化配置设计：将QMT路径、账号信息等关键参数抽取到配置文件中，使得代码更具可移植性和可维护性，同时支持不同环境的灵活配置。
安全最佳实践：在配置工具中实现了配置验证和测试功能，确保参数正确性，并提供详细的使用指导和注意事项，体现了企业级应用的安全性考虑。
`────────────────────────────────────────────────`