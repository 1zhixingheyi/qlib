# Tushare下载器配置使用示例

本文档展示了如何使用统一配置管理系统来精确控制数据下载范围。

## 📋 概述

新的配置系统提供了统一的下载范围设置方案，支持：
- **时间范围**: 精确控制数据的时间跨度
- **股票范围**: 灵活筛选目标股票
- **数据频率**: 选择需要的数据类型
- **质量控制**: 多维度数据验证
- **预设配置**: 快速使用常见场景

## 🎯 基础使用方式

### 1. 使用预设配置（推荐）

```bash
# 快速测试 - 2只股票，日线数据，1年时间
python tushare_main.py --mode full --preset quick_test

# 单只股票全数据 - 完整历史，所有频率
python tushare_main.py --mode full --preset single_stock

# A股核心数据 - 全部A股，核心指标
python tushare_main.py --mode full --preset a_share_core

# 全量数据 - 所有类型，消耗大量积分
python tushare_main.py --mode full --preset full_data
```

### 2. 自定义配置

#### 时间范围控制
```bash
# 下载2024年数据
python tushare_main.py --mode full \
    --start-date 20240101 \
    --end-date 20241231

# 下载最近半年数据
python tushare_main.py --mode full \
    --start-date 20240601 \
    --end-date 20241201
```

#### 股票范围控制
```bash
# 指定特定股票
python tushare_main.py --mode full \
    --symbols "000001.SZ,000002.SZ,600000.SH"

# 只下载沪深300成分股
python tushare_main.py --mode full \
    --market all \
    --min-market-cap 1000

# 排除ST股票和新股
python tushare_main.py --mode full \
    --exclude-st \
    --exclude-new-days 365
```

#### 数据频率控制
```bash
# 只下载日线数据
python tushare_main.py --mode full \
    --frequency daily \
    --no-minute

# 只下载分钟线数据（最近1年）
python tushare_main.py --mode full \
    --frequency minute \
    --minute-years 1
```

## 🏛️ 市场范围配置

### 市场选择
```bash
# 全部A股（默认）
python tushare_main.py --mode full --market all

# 只下载沪市股票
python tushare_main.py --mode full --market sh

# 只下载深市股票
python tushare_main.py --mode full --market sz

# 只下载创业板
python tushare_main.py --mode full --market cyb

# 只下载科创板
python tushare_main.py --mode full --market kcb
```

### 市值筛选
```bash
# 大盘股（市值>1000亿）
python tushare_main.py --mode full \
    --min-market-cap 1000

# 中小盘股（市值50-500亿）
python tushare_main.py --mode full \
    --min-market-cap 50 \
    --max-market-cap 500
```

## 📊 数据类型配置

### 基础配置
```bash
# 完整数据（所有频率）
python tushare_main.py --mode full --frequency all

# 日线数据
python tushare_main.py --mode full --frequency daily

# 周线数据
python tushare_main.py --mode full --frequency weekly

# 月线数据
python tushare_main.py --mode full --frequency monthly

# 分钟线数据
python tushare_main.py --mode full --frequency minute \
    --minute-years 2  # 最近2年分钟数据
```

### 复权配置
```bash
# 不复权（默认）
python tushare_main.py --mode full --adjust none

# 前复权
python tushare_main.py --mode full --adjust qfq

# 后复权
python tushare_main.py --mode full --adjust hfq
```

## 🎛️ 实际应用场景

### 场景1: 策略回测数据准备
```bash
# 下载近3年A股核心数据，用于策略回测
python tushare_main.py --mode full \
    --start-date 20220101 \
    --market all \
    --exclude-st \
    --frequency daily \
    --adjust qfq \
    --exclude-new-days 365
```

### 场景2: 单股深度分析
```bash
# 下载单只股票完整历史数据
python tushare_main.py --mode full \
    --symbols "000001.SZ" \
    --frequency all \
    --adjust qfq
```

### 场景3: 新股研究
```bash
# 下载最近上市的小盘股数据
python tushare_main.py --mode full \
    --market cyb \
    --max-market-cap 100 \
    --exclude-new-days 0
```

### 场景4: 分钟级交易分析
```bash
# 下载最近1年的分钟线数据
python tushare_main.py --mode full \
    --symbols "000001.SZ,600036.SH" \
    --frequency minute \
    --minute-years 1 \
    --exclude-st
```

### 场景5: 财务数据分析
```bash
# 下载大盘股财务数据
python tushare_main.py --mode full \
    --min-market-cap 500 \
    --market all \
    --frequency daily \
    --start-date 20200101
```

## 📈 配置组合示例

### 保守型配置（积分消耗少）
```bash
python tushare_main.py --mode full \
    --start-date 20230101 \
    --frequency daily \
    --no-minute \
    --symbols "000001.SZ,000002.SZ,600000.SH,600036.SH"
```
**预计消耗**: 50-100积分

### 平衡型配置（常规使用）
```bash
python tushare_main.py --mode full \
    --start-date 20220101 \
    --frequency daily \
    --market sz \
    --exclude-st \
    --min-market-cap 100
```
**预计消耗**: 500-1000积分

### 激进型配置（完整数据）
```bash
python tushare_main.py --mode full \
    --start-date 20200101 \
    --frequency all \
    --market all \
    --minute-years 3
```
**预计消耗**: 5000-10000积分

## ⚠️ 注意事项

### 积分消耗估算
- **日线数据**: 约1积分/股票/年
- **分钟线数据**: 约100积分/股票/年
- **基本面数据**: 约0.5积分/股票/次

### API限制
- **分钟线数据**: 每天最多访问2次
- **高频调用**: 需要增加请求间隔
- **批量下载**: 建议分时段进行

### 存储空间
- **日线数据**: 约1MB/股票/年
- **分钟线数据**: 约100MB/股票/年
- **完整数据**: 约150MB/股票/年

## 🛠️ 故障排除

### 常见错误
1. **积分不足**: 调整配置减少数据范围
2. **API限制**: 降低并发数，增加延迟
3. **存储空间**: 使用压缩或分批下载

### 调试命令
```bash
# 查看配置效果（不实际下载）
python tushare_main.py --mode report --preset a_share_core

# 测试最小配置
python tushare_main.py --mode full --preset quick_test

# 查看详细日志
python tushare_main.py --mode full --log-level DEBUG \
    --symbols "000001.SZ" --frequency daily
```

## 📚 配置文件使用

除了命令行参数，也可以通过配置文件设置：

```json
{
  "time_range": {
    "start_date": "20240101",
    "end_date": "20241201",
    "full_history": false
  },
  "stock_scope": {
    "market_scope": "all",
    "exclude_st_stocks": true,
    "min_market_cap": 100
  },
  "data_scope": {
    "frequency": "daily",
    "include_minute_data": false
  },
  "adjust_type": "qfq",
  "save_format": "csv",
  "compress_data": true
}
```

然后使用：
```bash
python tushare_main.py --mode full --config my_config.json
```

---

## 🎉 开始使用

建议初次使用者从预设配置开始：
```bash
# 测试系统连接
python tushare_main.py --mode report --preset quick_test

# 小规模测试下载
python tushare_main.py --mode full --preset quick_test

# 根据需要调整配置
python tushare_main.py --mode full [your-custom-options]
```