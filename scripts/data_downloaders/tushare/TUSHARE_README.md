# Tushare全能数据下载系统

**版本**: 2.0
**更新时间**: 2025-01-11

## 📋 概述

Tushare全能数据下载系统是一个功能完整、高性能的数据下载解决方案，支持Tushare Pro API的所有接口，提供智能调度、并发控制、数据存储和质量保证等功能。

### 🌟 核心特性

- **全面API支持**: 覆盖Tushare Pro API的所有50+个接口
- **智能调度**: 支持优先级调度、自适应限流和故障恢复
- **高性能存储**: 支持Parquet、CSV、HDF5等多种格式，内置缓存机制
- **数据质量保证**: 自动质量检查、异常检测和数据修复
- **灵活配置**: 支持多种预设模板，满足不同场景需求
- **实时监控**: 完整的任务监控、统计和报告功能

## 🏗️ 系统架构

```
Tushare全能数据下载系统
├── 主控制器 (tushare_main.py)
├── 配置管理 (tushare_config.py)
├── 全能下载器 (tushare_full_downloader.py)
├── 任务调度器 (tushare_scheduler.py)
├── 存储管理器 (tushare_storage.py)
└── 质量管理器 (tushare_quality_manager.py)
```

### 组件说明

1. **主控制器**: 系统入口，统一管理各个组件
2. **全能下载器**: 实现所有API接口的数据下载
3. **任务调度器**: 智能任务调度和并发控制
4. **存储管理器**: 高效数据存储和检索
5. **质量管理器**: 数据质量检查和修复
6. **配置管理器**: 灵活的配置管理

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装依赖
pip install tushare pandas numpy pyarrow fastparquet tables loguru

# 设置Tushare Token（必需）
export TUSHARE_TOKEN="your_tushare_token_here"
```

### 2. 基础使用

```python
from tushare_main import TushareDownloadSystem

# 创建下载系统
system = TushareDownloadSystem()

# 初始化
system.initialize()

# 运行完整下载
system.run_full_download()
```

### 3. 命令行使用

```bash
# 创建默认配置
python tushare_main.py --create-config

# 完整数据下载
python tushare_main.py --mode full

# 定时下载服务
python tushare_main.py --mode scheduled

# 数据质量检查
python tushare_main.py --mode quality --data-path data.parquet

# 生成系统报告
python tushare_main.py --mode report
```

## 📁 配置说明

### 配置文件结构

```json
{
  "download": {
    "save_dir": "tushare_data",
    "token": null,
    "minute_data_years": 3,
    "full_history_data": true,
    "max_workers": 3,
    "request_delay": 0.3,
    "batch_size": 50,
    "daily_points_limit": 20000,
    "save_format": "parquet",
    "compress_data": true,
    "log_level": "INFO"
  },
  "scheduler": {
    "max_concurrent_tasks": 5,
    "max_points_per_minute": 200,
    "enable_adaptive_throttling": true
  },
  "storage": {
    "base_dir": "tushare_storage",
    "enable_caching": true,
    "cache_size_mb": 1024,
    "enable_versioning": true
  },
  "quality": {
    "enable_auto_fix": true,
    "min_quality_score": 0.8,
    "generate_reports": true
  }
}
```

### 配置预设模板

系统提供多种预设配置模板：

- **development**: 开发环境，调试友好
- **testing**: 测试环境，轻量级配置
- **production**: 生产环境，高性能配置
- **lightweight**: 轻量级模式，最小资源消耗
- **comprehensive**: 全面模式，最大化功能
- **high_frequency**: 高频模式，优化实时数据

```bash
# 应用配置模板
python tushare_config.py --config my_config.json --profile production
```

## 📊 数据下载策略

### 1m/5m数据：下载3年
根据用户要求，分钟级数据（1m、5m）只下载最近3年的数据，以平衡数据量和实用性。

### 其他数据：下载全部历史
日线、周线、月线、财务数据等其他类型数据下载全部历史数据。

### API优先级
系统根据数据重要性和使用频率设置优先级：

**高优先级 (1-2)**:
- 股票基础信息 (stock_basic)
- 交易日历 (trade_cal)
- 日线行情 (daily)
- 复权因子 (adj_factor)

**中等优先级 (3-4)**:
- 周线/月线 (weekly/monthly)
- 财务指标 (fina_indicator)
- 指数数据 (index_*)
- 资金流向 (moneyflow_hsgt)

**低优先级 (5)**:
- 概念分类 (concept/industry)
- 分红送股 (dividend)
- 股东信息 (top10_*)
- 其他辅助数据

## 🔧 高级功能

### 1. 自定义任务调度

```python
from tushare_scheduler import TushareTaskScheduler, TaskPriority

# 创建调度器
scheduler = create_comprehensive_download_schedule("data_dir")

# 添加自定义任务
scheduler.add_task("daily", {
    "ts_code": "000001.SZ",
    "start_date": "20240101",
    "end_date": "20241201"
}, TaskPriority.HIGH)

# 启动调度器
scheduler.start_scheduler()
```

### 2. 数据质量管理

```python
from tushare_quality_manager import TushareQualityManager

# 创建质量管理器
quality_manager = TushareQualityManager(enable_auto_fix=True)

# 检查数据质量
report = quality_manager.check_data_quality(df, "daily")

# 生成质量报告
summary = quality_manager.generate_quality_report(report)
```

### 3. 存储优化

```python
from tushare_storage import create_storage_manager

# 创建存储管理器
storage = create_storage_manager("my_storage")

# 保存数据（自动压缩和缓存）
file_path = storage.save_data(df, "daily", symbol="000001.SZ")

# 加载数据（优先从缓存）
data = storage.load_data("daily", symbol="000001.SZ")
```

## 📈 性能优化

### 1. 并发控制
- 支持多线程并发下载
- 智能限流避免API限制
- 自适应任务调度

### 2. 存储优化
- Parquet格式提供最佳性能
- 智能压缩减少存储空间
- 内存缓存加速数据访问

### 3. 网络优化
- 请求间隔控制
- 自动重试机制
- 连接池管理

## 🔍 数据质量保证

### 质量检查维度
- **完整性**: 检查数据缺失情况
- **一致性**: 验证数据逻辑关系
- **准确性**: 检测异常值和错误
- **及时性**: 确保数据时效性

### 自动修复功能
- 缺失值填充
- 重复数据去除
- 逻辑错误修正
- 异常值平滑处理

### 质量评分系统
- **优秀**: > 0.95
- **良好**: 0.85-0.95
- **一般**: 0.70-0.85
- **较差**: 0.50-0.70
- **不可接受**: < 0.50

## 📊 监控和报告

### 1. 实时监控
- 任务执行状态
- API积分使用情况
- 系统性能指标
- 错误统计

### 2. 定期报告
- 下载进度报告
- 数据质量报告
- 系统性能报告
- 存储使用统计

### 3. 告警机制
- 积分不足告警
- 数据质量异常告警
- 系统错误告警

## 🛠️ 故障排除

### 常见问题

1. **Token配置错误**
```bash
export TUSHARE_TOKEN="your_correct_token"
```

2. **积分不足**
```json
{
  "download": {
    "daily_points_limit": 5000
  }
}
```

3. **网络连接问题**
```json
{
  "download": {
    "request_delay": 1.0,
    "max_retries": 5
  }
}
```

4. **存储空间不足**
```json
{
  "storage": {
    "auto_cleanup_days": 7,
    "compress_data": true
  }
}
```

### 日志分析

系统提供详细的日志记录：

```bash
# 查看日志
tail -f tushare_data/logs/tushare_download.log

# 错误日志
grep ERROR tushare_data/logs/tushare_download.log
```

## 🔒 安全考虑

### 1. Token安全
- 使用环境变量存储Token
- 不在配置文件中硬编码Token
- 定期更换Token

### 2. 数据安全
- 本地存储加密
- 访问权限控制
- 定期数据备份

### 3. 网络安全
- HTTPS连接
- 请求频率控制
- 异常检测

## 📚 API参考

### 支持的Tushare API接口

#### 行情数据类
- `daily`: 日线行情
- `weekly`: 周线行情
- `monthly`: 月线行情
- `bar`: 分钟线行情
- `stk_mins`: 历史分钟行情

#### 基础信息类
- `stock_basic`: 股票基础信息
- `trade_cal`: 交易日历
- `namechange`: 股票更名
- `stk_limit`: 涨跌停价格

#### 财务数据类
- `income`: 利润表
- `balancesheet`: 资产负债表
- `cashflow`: 现金流量表
- `fina_indicator`: 财务指标

#### 市场参考类
- `adj_factor`: 复权因子
- `moneyflow_hsgt`: 沪深港通资金流向
- `margin_detail`: 融资融券明细

更多接口请参考[Tushare Pro官方文档](https://tushare.pro/document/2)。

## 🤝 贡献指南

### 1. 代码规范
- 遵循PEP 8规范
- 添加类型注解
- 编写单元测试

### 2. 提交流程
1. Fork项目
2. 创建功能分支
3. 提交代码
4. 创建Pull Request

### 3. 问题反馈
- 使用GitHub Issues
- 提供详细错误信息
- 包含复现步骤

## 📄 许可证

本项目采用MIT许可证。详见[LICENSE](LICENSE)文件。

## 📞 支持和联系

- **GitHub**: [项目地址](https://github.com/microsoft/qlib)
- **文档**: [在线文档](https://qlib.readthedocs.io/)
- **Issues**: [问题反馈](https://github.com/microsoft/qlib/issues)

## 🔄 更新日志

### v2.0 (2025-01-11)
- ✨ 新增全能数据下载器，支持所有Tushare API
- ✨ 新增智能任务调度器，支持优先级和自适应限流
- ✨ 新增高级存储管理器，支持多格式和缓存
- ✨ 新增数据质量管理器，支持自动检查和修复
- ✨ 新增配置管理系统，支持多种预设模板
- 🔧 优化性能和稳定性
- 📚 完善文档和示例

### v1.x (历史版本)
- 基础数据下载功能
- 简单的任务调度
- 基本的存储支持

---

**🎉 感谢使用Tushare全能数据下载系统！**