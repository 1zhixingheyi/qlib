# Tushare Pro 数据下载最佳实践指南

**基于官方文档和统一配置管理系统的实践指南**

## 📋 概述

本文档基于Tushare Pro官方文档和实际使用经验，提供了数据下载的最佳实践方案。所有配置统一使用项目根目录的 `.env.data` 文件进行管理。

## 🎯 核心原则

### 1. 官方股票代码标准
```bash
# Tushare官方股票代码格式
沪市: 600000.SH  (6、9开头)
深市: 000001.SZ  (0、2、3开头)
北交所: 832077.BJ  (8、4开头)
港股: 00001.HK
```

### 2. 积分管理策略
- **日线数据**: 1积分/股票/次
- **分钟数据**: 100积分/股票/年
- **基础数据**: 0.1积分/股票
- **财务数据**: 0.5积分/股票

### 3. 下载频率控制
- 请求间隔: 0.3秒 (基于200积分/分钟限制)
- 并发数量: 3个worker
- 重试次数: 3次

## 🚀 快速开始

### 环境验证
```bash
# 1. 验证配置管理器
cd scripts/data_downloaders/tushare
python tushare_config.py

# 2. 生成系统报告
python tushare_main.py --mode report

# 3. 快速测试下载
python tushare_main.py --mode full --preset quick_test
```

### 预设配置使用

#### 快速测试 (推荐初学者)
```bash
# 2只股票，1年日线数据，约3积分
python tushare_main.py --mode full --preset quick_test
```

#### 单股票深度分析
```bash
# 1只股票，完整历史，所有频率，约300积分
python tushare_main.py --mode full --preset single_stock
```

#### A股核心数据
```bash
# 全部A股，核心指标，约8000积分
python tushare_main.py --mode full --preset a_share_core
```

## 📊 数据下载策略

### 数据分层下载 (推荐)
```bash
# 阶段1: 基础数据 (低积分优先)
python tushare_main.py --mode full \
    --start-date 20240101 \
    --symbols "000001.SZ,600000.SH" \
    --frequency daily

# 阶段2: 扩展数据
python tushare_main.py --mode full \
    --start-date 20200101 \
    --symbols "000001.SZ,600000.SH" \
    --frequency daily,weekly,monthly
```

### 市场范围控制
```bash
# 沪市股票
python tushare_main.py --mode full --market sh

# 深市股票
python tushare_main.py --mode full --market sz

# 排除ST股票
python tushare_main.py --mode full \
    --exclude-st \
    --exclude-new-days 365
```

### 时间范围优化
```bash
# 最近1年数据
python tushare_main.py --mode full \
    --start-date 20230101 \
    --end-date 20241201

# 完整历史数据
python tushare_main.py --mode full \
    --start-date 20000101
```

## 🛠️ 高级配置

### 自定义股票列表
```bash
# 指定多只股票
python tushare_main.py --mode full \
    --symbols "000001.SZ,000002.SZ,600000.SH,600036.SH" \
    --frequency daily \
    --exclude-st

# 行业龙头股票
python tushare_main.py --mode full \
    --symbols "000001.SZ,000002.SZ,000858.SZ,600519.SH,600036.SH" \
    --frequency daily,weekly \
    --start-date 20200101
```

### 数据频率组合
```bash
# 只下载日线数据
python tushare_main.py --mode full \
    --frequency daily --no-minute

# 日线+周线+月线
python tushare_main.py --mode full \
    --frequency daily,weekly,monthly

# 包含分钟数据(高积分消耗)
python tushare_main.py --mode full \
    --frequency daily,minute \
    --minute-years 2
```

## 💡 积分优化建议

### 1. 分批下载策略
```bash
# 避免一次性消耗过多积分
# ❌ 错误: 一次性下载全量数据
python tushare_main.py --mode full --preset full_data  # ~150万积分

# ✅ 正确: 分阶段下载
python tushare_main.py --mode full --preset a_share_core  # ~8000积分
# 等待积分恢复后继续其他数据
```

### 2. 智能频率选择
```bash
# 新手建议: 只下载核心数据
python tushare_main.py --mode full \
    --frequency daily \
    --market sz \
    --exclude-st \
    --start-date 20230101

# 高级用户: 按需组合
python tushare_main.py --mode full \
    --frequency daily,weekly \
    --symbols "000001.SZ,600000.SH" \
    --exclude-st
```

### 3. 存储优化
- **默认格式**: CSV (兼容性最佳)
- **存储位置**: `.env.data` 中配置的 `TUSHARE_DATA_DIR`
- **压缩**: 启用gzip压缩节省空间

## 📈 实际使用场景

### 场景1: 量化策略开发
```bash
# 下载策略回测所需的核心数据
python tushare_main.py --mode full \
    --symbols "000001.SZ,600000.SH,600036.SH" \
    --frequency daily,weekly \
    --start-date 20200101 \
    --adjust qfq  # 前复权
```

### 场景2: 基本面研究
```bash
# 下载财务分析数据
python tushare_main.py --mode full \
    --symbols "000001.SZ,000002.SZ" \
    --frequency daily \
    --start-date 20200101
# 财务数据会自动包含在完整下载中
```

### 场景3: 实时分析系统
```bash
# 下载最新数据用于实时分析
python tushare_main.py --mode full \
    --symbols "000001.SZ,600000.SH" \
    --frequency minute \
    --minute-years 1 \
    --start-date 20240101
```

## ⚠️ 常见问题及解决方案

### 1. 积分不足
```bash
# 检查当前积分状态
python tushare_main.py --mode report

# 降低消耗
python tushare_main.py --mode full \
    --frequency daily \
    --no-minute \
    --exclude-st
```

### 2. API限制错误
```bash
# 减少并发和增加延迟
# 在.env.data中调整:
TUSHARE_POINTS_PER_MINUTE=150  # 降低积分限制
# 或者在命令行中:
python tushare_main.py --mode full \
    --preset quick_test  # 使用最小配置
```

### 3. 存储空间不足
```bash
# 检查磁盘空间
ls -la $TUSHARE_DATA_DIR

# 删除旧数据重新下载
rm -rf $TUSHARE_DATA_DIR/*_old
```

### 4. 股票代码错误
```bash
# 系统会自动验证和修正代码
python tushare_main.py --mode full \
    --symbols "000001,600000"  # 自动补全为 .SH/.SZ
```

## 📚 配置文件管理

### .env.data 配置示例
```bash
# =============================================================================
# Tushare Pro Configuration
# =============================================================================

# API配置
TUSHARE_TOKEN=your_token_here
TUSHARE_POINTS_PER_MINUTE=200
TUSHARE_DATA_DIR=/path/to/your/data
TUSHARE_CACHE_DIR=/path/to/your/cache

# 时间配置
DATA_START_DATE=20000101
MINUTE1_DATA_YEARS=3
DAILY_DATA_YEARS=0  # 0表示全历史
```

### 配置验证
```bash
# 验证配置加载
cd scripts/data_downloaders/tushare
python tushare_config.py

# 查看配置详情
python -c "
from tushare_config import TushareConfigManager
cm = TushareConfigManager()
print('API配置:', cm.get_api_config())
print('存储配置:', cm.get_storage_config())
"
```

## 🎯 进阶使用

### 1. 下载计划查看
```bash
# 生成下载计划JSON文件
python tushare_main.py --mode full \
    --preset single_stock

# 查看生成的计划
cat $TUSHARE_DATA_DIR/download_plan.json
```

### 2. 自定义配置验证
```python
from tushare_config import TushareConfigManager

# 创建自定义配置
cm = TushareConfigManager()
scope = cm.get_download_scope(
    symbols=["000001.SZ", "600000.SH"],
    start_date="20240101",
    frequencies=["daily", "weekly"]
)

# 获取下载计划
plan = cm.create_download_scope(scope)
print("积分估算:", plan['points_estimation'])
print("预计时间:", plan['estimated_time_hours'], "小时")
```

### 3. 股票代码批量验证
```bash
# 测试股票代码格式
python -c "
from tushare_config import TushareConfigManager
cm = TushareConfigManager()
codes = ['000001', '600000.SH', '300001', 'invalid']
valid = cm.validate_stock_codes(codes)
print('有效代码:', valid)
"
```

## 📊 性能监控

### 1. 下载进度监控
```bash
# 实时查看下载进度
tail -f $TUSHARE_DATA_DIR/logs/tushare_download.log

# 查看质量报告
ls $TUSHARE_DATA_DIR/quality_reports/
```

### 2. 存储空间监控
```bash
# 检查数据大小
du -sh $TUSHARE_DATA_DIR

# 检查文件数量
find $TUSHARE_DATA_DIR -name "*.csv" | wc -l
```

## 🔄 定期更新策略

### 每日增量更新
```bash
# 设置每日定时任务更新最近数据
python tushare_main.py --mode full \
    --start-date $(date -d "1 day ago" +%Y%m%d) \
    --frequency daily \
    --preset single_stock
```

### 每周全量更新
```bash
# 每周更新一周数据
python tushare_main.py --mode full \
    --start-date $(date -d "7 days ago" +%Y%m%d) \
    --frequency daily,weekly \
    --preset a_share_core
```

---

## 📞 技术支持

- **官方文档**: https://tushare.pro/document/1
- **配置文件**: `项目根目录/.env.data`
- **日志文件**: `数据目录/logs/tushare_download.log`
- **下载计划**: `数据目录/download_plan.json`

**💡 推荐工作流程**:
1. 先使用 `--preset quick_test` 验证环境
2. 根据需求选择合适的preset或自定义配置
3. 查看下载计划确认积分消耗
4. 开始下载并监控进度
5. 检查数据质量和报告

**🎉 开始使用基于官方最佳实践的Tushare数据下载系统！**