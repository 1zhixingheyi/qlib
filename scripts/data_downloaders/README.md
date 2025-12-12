# 数据下载器系统

集成Tushare、AKShare、QMT三大数据源的统一下载系统，支持统一配置管理和企业级功能。

## 📋 系统架构

**完整架构图**: [架构图.md](架构图.md)

### 核心特性
- **统一配置管理**: ConfigManager集中管理所有配置
- **多数据源支持**: Tushare Pro、AKShare、QMT
- **数据质量控制**: 实时验证和质量报告
- **高性能存储**: 支持多种格式和缓存机制

### 架构概览
```mermaid
graph LR
    subgraph "配置层"
        ENV[.env.data]
        CM[ConfigManager]
    end

    subgraph "下载器层"
        TUSHARE[Tushare下载器 ✅]
        AKSHARE[AKShare下载器 🟧]
        QMT[QMT下载器 📋]
    end

    subgraph "存储层"
        DATA[数据存储]
        CACHE[缓存机制]
        REPORT[质量报告]
    end

    ENV --> CM
    CM --> TUSHARE
    CM --> AKSHARE
    CM --> QMT

    TUSHARE --> DATA
    AKSHARE --> DATA
    QMT --> DATA

    DATA --> CACHE
    DATA --> REPORT
```

## 🚀 快速开始

### 基础使用

```python
from scripts.data_downloaders import create_progress_manager
import pandas as pd

# 创建进度管理器
pm = create_progress_manager(level="detailed")

# 数据预览（下载后立即调用）
pm.show_data_preview("000001.SZ", "1d", dataframe, "数据源")

# 获取报告
report = pm.get_summary_report()
print(report)
```

### Tushare增强使用

```python
from scripts.data_downloaders import create_tushare_progress_manager

# 创建Tushare进度管理器（包含API积分跟踪）
pm = create_tushare_progress_manager(
    level="detailed",
    api_token="your_tushare_token"
)

# 记录API调用
pm.log_api_call('daily', 5, 100, is_pro=True)

# 数据预览（包含积分信息）
pm.show_data_preview("000001.SZ", "1d", data, "Tushare", api_points=5)
```

## 📋 功能特性

### ✅ 基础功能
- 📊 实时进度显示（简单/详细模式）
- 🔍 智能数据预览（前N只股票）
- 📈 统计信息跟踪
- 🎯 错误处理和日志记录

### ✅ 企业级功能
- 💾 内存使用监控
- 📋 表格格式显示（tabulate支持）
- 🧮 专业数据质量检查
- ⚡ 性能分析和优化建议

### ✅ Tushare特定功能
- 🎯 API积分消耗跟踪
- 💰 积分效率分析
- 📡 Pro/Free API调用统计
- ✅ Tushare数据格式验证

## 🔧 配置选项

### 进度级别
- `simple`: 基本进度信息，最少输出
- `detailed`: 完整统计和性能信息

### 预配置实例
```python
from scripts.data_downloaders import (
    simple_progress_manager,
    detailed_progress_manager
)

# 直接使用预配置实例
simple_progress_manager.show_data_preview(...)
detailed_progress_manager.show_data_preview(...)
```

## 📁 文件结构

```
scripts/data_downloaders/
├── __init__.py              # 包初始化和导出
├── download_utils.py        # 🎯 核心统一下载工具包
└── README.md               # 本文档
```

**遵循KISS原则**: 只有一个核心文件`download_utils.py`，包含所有功能。

## 🎯 设计原则

1. **KISS原则**: 一个文件解决所有需求
2. **向后兼容**: 保持原有API接口
3. **可配置性**: 丰富的配置选项
4. **可选依赖**: 优雅降级，不影响基础功能
5. **数据质量**: 内置数据验证和质量检查

## 📊 依赖要求

### 必需依赖
- `pandas`: 数据处理
- `python`: >= 3.7

### 可选依赖
- `tqdm`: 进度条显示
- `tabulate`: 表格格式显示
- `numpy`: 数值计算
- `psutil`: 系统监控
- `tushare`: Tushare API支持

## 💡 使用建议

### 1. 选择合适的进度级别
- 生产环境使用 `simple` 模式
- 调试和开发使用 `detailed` 模式

### 2. 合理设置预览数量
```python
config = ProgressConfig(
    max_preview_stocks=5,  # 只预览前5只股票
    preview_rows=10         # 每只股票预览10行
)
```

### 3. 集成到现有下载脚本
```python
# 在下载循环中添加数据预览
for stock in stocks:
    df = download_stock_data(stock)
    pm.show_data_preview(stock, period, df, "数据源")
    pm.stats.update_success(len(df))
```

## 🔗 相关文件

- `scripts_custom/qmt_data_downloader.py` - QMT下载脚本集成示例
- `scripts/data_downloaders/tushare/` - Tushare特定下载脚本

---

遵循KISS原则，一个文件解决所有下载工具需求。如有特殊需求，请直接在下载脚本中扩展。