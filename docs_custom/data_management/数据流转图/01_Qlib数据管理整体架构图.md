# Qlib数据管理整体架构图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam monochrome false
skinparam shadowing false

title Qlib数据管理整体架构图

frame "外部数据源" #LightCoral {
  [Tushare Pro API] as TushareAPI
  [Yahoo Finance API] as YahooAPI
  [Baostock API] as BaostockAPI
  [QMT/XTQuant API] as QMTAPI
  [AKShare API] as AKShareAPI
}

frame "数据下载器系统" #LightBlue {
  frame "Tushare下载器 (✅已验证)" as TUSHARE_DOWNLOADER {
    [tushare_full_downloader.py\n54KB 主下载器] as TF
    [tushare_config.py\n22KB 配置管理] as TC
    [tushare_storage.py\n32KB 存储管理] as TS
    [tushare_quality_manager.py\n31KB 质量管理] as TQ
    [tushare_scheduler.py\n25KB 任务调度] as TSC
    [tushare_progress_manager.py\n15KB 进度管理] as TPM
  }

  frame "AKShare下载器 (🟧修复中)" as AKSHARE_DOWNLOADER {
    [akshare_universal_downloader.py\n通用下载器] as AU
    [akshare_storage.py\n存储模块] as AS
  }

  frame "QMT下载器 (📋待测试)" as QMT_DOWNLOADER {
    [qmt_universal_downloader.py\n通用下载器] as QU
    [qmt_config.py\n配置模块] as QC
    [qmt_storage.py\n存储模块] as QS
  }
}

frame "数据处理引擎" #LightYellow {
  [数据标准化引擎] as NormalizeEngine
  [质量控制模块] as QualityModule
  [特征计算器] as FeatureCalculator
  [增量更新引擎] as IncrementalEngine
}

frame "存储管理层" #LightSeaGreen {
  [文件系统管理器] as FileSystemManager
  [格式转换器] as FormatConverter
  [缓存管理器] as CacheManager
  [CSV存储] as CSVStorage
  [二进制存储] as BinaryStorage
  [索引文件] as IndexFiles
}

frame "统一配置管理" #Lavender {
  [ConfigManager] as ConfigMgr
  [.env.data 统一配置文件] as ENV_DATA
  [.env 环境变量] as ENV_MAIN
}

frame "监控和日志" #LightSalmon {
  [日志管理器] as LogManager
  [性能监控器] as PerformanceMonitor
  [健康检查器] as HealthChecker
}

' 数据流向
TushareAPI --> TF
YahooAPI --> TF
BaostockAPI --> TF
QMTAPI --> QU
AKShareAPI --> AU

TF --> NormalizeEngine
AU --> NormalizeEngine
QU --> NormalizeEngine

NormalizeEngine --> QualityModule
QualityModule --> FeatureCalculator
FeatureCalculator --> IncrementalEngine
IncrementalEngine --> FileSystemManager

FileSystemManager --> CSVStorage
FileSystemManager --> FormatConverter
FormatConverter --> BinaryStorage
FormatConverter --> IndexFiles

CacheManager --> FileSystemManager
ConfigMgr --> ENV_DATA
ConfigMgr --> ENV_MAIN

LogManager --> TF
LogManager --> AU
LogManager --> QU

PerformanceMonitor --> NormalizeEngine
HealthChecker --> FileSystemManager

note top of TushareAPI
  **外部数据源**
  各种金融市场数据API
end note

note right of TUSHARE_DOWNLOADER
  **Tushare下载器特点**
  - ✅ 已完全验证
  - 54KB主下载器
  - 完整的六大模块
  - 7,088条/秒下载速度
end note

note right of NormalizeEngine
  **数据处理引擎特点**
  - 统一数据格式
  - 质量保证
  - 增量更新
  - 特征计算
end note

note right of FileSystemManager
  **存储管理特点**
  - 多格式支持
  - 高效索引
  - 缓存优化
  - 空间管理
end note

@enduml
```

## 架构图说明

本架构图展示了Qlib数据管理的整体设计，基于当前scripts/data_downloaders目录的三大下载器系统，采用统一配置管理。

### 六大架构层次

1. **外部数据源**：Tushare Pro、Yahoo Finance、Baostock、QMT/XTQuant、AKShare等API
2. **数据下载器系统**：
   - **Tushare下载器 (✅已验证)**：完整的六大模块系统
   - **AKShare下载器 (🟧修复中)**：API接口问题修复中
   - **QMT下载器 (📋待测试)**：待验证功能
3. **数据处理引擎**：数据标准化、质量控制和特征计算
4. **存储管理层**：多格式存储和高效的缓存机制
5. **统一配置管理**：ConfigManager + .env.data统一配置
6. **监控和日志**：完善的系统监控和日志追踪

### 核心设计原则

- **分层解耦**：每层职责单一，接口清晰
- **模块化设计**：三大下载器独立模块，便于维护和扩展
- **统一配置**：ConfigManager实现一处配置、多处使用
- **高可靠性**：完善的错误处理和监控机制
- **高性能**：并发处理、缓存优化、二进制存储

### 下载器系统特点

- **Tushare下载器**：54KB主下载器，包含配置、存储、质量、调度、进度六大模块
- **AKShare下载器**：轻量级设计，专注数据获取和存储
- **QMT下载器**：集成QMT客户端，支持高频数据下载

### 统一配置管理

- **ConfigManager**：提供统一的配置接口和时间管理
- **.env.data**：集中管理所有下载器的时间配置和参数
- **频率映射**：支持tick、1m、5m、1d、1w、1M等标准频率
- **环境变量**：支持配置覆盖和部署环境管理

## 完整文件清单

### 根目录文件
```bash
scripts/data_downloaders/
├── 📄 README.md                      # 下载器总览和使用指南
├── 📄 requirements.txt              # 依赖包管理
├── 📄 download_utils.py             # 通用下载工具函数
├── 📄 integration_example.py        # 集成使用示例
├── 📄 test_tushare_standalone.py    # Tushare独立测试
├── 📄 __init__.py                   # Python包初始化
```

### Tushare下载器系统 (✅已验证)
```bash
scripts/data_downloaders/tushare/
├── 📄 tushare_full_downloader.py    # 主下载器 (54KB)
├── 📄 tushare_config.py             # 配置管理 (22KB)
├── 📄 tushare_storage.py            # 存储管理 (32KB)
├── 📄 tushare_quality_manager.py    # 质量管理 (31KB)
├── 📄 tushare_scheduler.py          # 任务调度 (25KB)
├── 📄 tushare_progress_manager.py   # 进度管理 (15KB)
├── 📄 tushare_main.py               # CLI入口程序
├── 📄 run_tushare.py                # 运行脚本
├── 📄 test_progress_display.py      # 进度显示测试
├── 📄 debug_config.py               # 配置调试工具
├── 📄 debug_storage.py              # 存储调试工具
└── 📁 tushare_data/                 # Tushare原始数据目录
```

### AKShare下载器系统 (🟧修复中)
```bash
scripts/data_downloaders/akshare/
├── 📄 akshare_universal_downloader.py    # 通用下载器 (主文件)
├── 📄 akshare_unified_downloader.py     # 统一下载器
├── 📄 akshare_master_downloader.py       # 主控下载器
├── 📄 akshare_optimized_downloader.py    # 优化版下载器
├── 📄 akshare_data_processor.py          # 数据处理器
├── 📄 akshare_storage.py                 # 存储管理模块
├── 📄 quick_start.py                     # 快速开始脚本
├── 📄 test_akshare_downloader.py         # AKShare测试
├── 📄 test_integration.py                # 集成测试
├── 📄 simple_downloader_test.py          # 简单测试
└── 📁 test_akshare_data/                 # AKShare测试数据
```

### QMT下载器系统 (📋待测试)
```bash
scripts/data_downloaders/qmt/
├── 📄 qmt_universal_downloader.py        # 通用下载器 (主文件)
├── 📄 run_qmt_universal.py               # 运行脚本
├── 📄 test_qmt_downloader.py             # QMT下载器测试
├── 📄 simple_test.py                     # 简单测试
├── 📄 init_qmt_data.py                   # QMT数据初始化
├── 📄 qmt_connection_diagnostic.py       # 连接诊断工具
└── 📁 qmt_data/                          # QMT数据目录
```

### 示例和工具
```bash
scripts/data_downloaders/examples/
├── 📄 akshare_download_examples.py       # AKShare下载示例
└── 📄 tushare_example.py                 # Tushare使用示例
```

## 文件功能说明

### 主要下载器文件

#### Tushare系统
- **tushare_full_downloader.py**: 54KB核心下载器，包含完整的六大模块系统
- **tushare_config.py**: 22KB配置管理，支持统一时间配置
- **tushare_storage.py**: 32KB存储管理，支持多格式存储
- **tushare_quality_manager.py**: 31KB质量管理，实时数据验证
- **tushare_scheduler.py**: 25KB任务调度，API限流管理
- **tushare_progress_manager.py**: 15KB进度管理，实时显示

#### AKShare系统
- **akshare_universal_downloader.py**: 主要下载器，API接口修复中
- **akshare_unified_downloader.py**: 统一接口实现
- **akshare_master_downloader.py**: 主控制器版本
- **akshare_optimized_downloader.py**: 性能优化版本
- **akshare_data_processor.py**: 专门的数据处理模块

#### QMT系统
- **qmt_universal_downloader.py**: 通用下载器，集成QMT客户端
- **init_qmt_data.py**: QMT数据初始化工具（保留）
- **qmt_connection_diagnostic.py**: QMT连接诊断工具

### 通用工具
- **download_utils.py**: 跨下载器的通用工具函数
- **integration_example.py**: 多下载器集成使用示例
- **test_tushare_standalone.py**: Tushare独立测试工具

### 测试和调试
- **debug_config.py**: 配置系统调试工具
- **debug_storage.py**: 存储系统调试工具
- **test_progress_display.py**: 进度显示测试
- **test_akshare_downloader.py**: AKShare功能测试
- **test_qmt_downloader.py**: QMT功能测试

## 系统状态总结

### ✅ 已完成验证
- **Tushare下载器**: 完整的六大模块系统，7,088条/秒下载速度
- **ConfigManager**: 统一配置管理正常运行
- **基础架构**: 分层解耦，模块化设计

### 🟧 正在修复
- **AKShare下载器**: API接口名称更新，功能测试中
- **集成测试**: 跨下载器数据一致性验证

### 📋 待测试验证
- **QMT下载器**: QMT客户端集成，高频数据处理
- **性能优化**: 大数据量下载的性能调优
- **监控告警**: 完整的系统监控和告警机制