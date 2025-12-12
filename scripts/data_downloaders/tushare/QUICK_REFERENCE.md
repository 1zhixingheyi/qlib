# Tushare Pro 快速参考手册

## 🚀 一键启动

### 最常用命令 (95%的使用场景)
```bash
# 快速测试系统 (2只股票，3积分)
python tushare_main.py --mode full --preset quick_test

# 下载单只股票完整数据
python tushare_main.py --mode full --preset single_stock

# A股核心数据 (全市场，8000积分)
python tushare_main.py --mode full --preset a_share_core
```

## 📋 常用配置模式

### 基础股票下载
```bash
# 指定股票
python tushare_main.py --mode full \
    --symbols "000001.SZ,600000.SH" \
    --frequency daily

# 指定时间范围
python tushare_main.py --mode full \
    --symbols "000001.SZ" \
    --start-date 20240101 \
    --end-date 20241201

# 排除ST股票
python tushare_main.py --mode full \
    --symbols "000001.SZ" \
    --exclude-st
```

### 市场范围下载
```bash
# 只下载沪市
python tushare_main.py --mode full --market sh

# 只下载深市
python tushare_main.py --mode full --market sz

# 创业板股票
python tushare_main.py --mode full --market cyb
```

### 数据频率控制
```bash
# 只日线数据
python tushare_main.py --mode full \
    --symbols "000001.SZ" \
    --frequency daily --no-minute

# 日线+周线+月线
python tushare_main.py --mode full \
    --symbols "000001.SZ" \
    --frequency daily,weekly,monthly

# 包含分钟数据 (高积分)
python tushare_main.py --mode full \
    --symbols "000001.SZ" \
    --frequency daily,minute \
    --minute-years 1
```

## 💡 实用技巧

### 1. 查看配置状态
```bash
# 系统报告
python tushare_main.py --mode report

# 测试配置管理器
python tushare_config.py
```

### 2. 股票代码格式
```bash
# 自动格式化 - 系统会自动补全后缀
--symbols "000001,600000"  # → 000001.SZ, 600000.SH
--symbols "000001.SZ"    # → 直接使用
```

### 3. 积分控制
```bash
# 查看积分估算
python tushare_main.py --mode full \
    --symbols "000001.SZ" \
    --frequency daily
# 日志中会显示积分估算
```

## 📊 预设配置对比

| 预设 | 股票数量 | 时间范围 | 数据频率 | 积分消耗 | 适用场景 |
|------|---------|---------|---------|---------|---------|
| quick_test | 2只 | 1年 | 日线 | ~3分 | 系统测试 |
| single_stock | 1只 | 全历史 | 全频率 | ~300分 | 个股分析 |
| a_share_core | 全A股 | 4年 | 核心数据 | ~8000分 | 策略研究 |
| full_data | 全A股 | 全历史 | 全频率 | ~150万分 | 完整数据 |

## ⚠️ 重要提示

### 积分限制
- **新手建议**: 从 `quick_test` 开始
- **日常使用**: 控制在5000积分以内
- **全量下载**: 分批次进行，避免一次性消耗过多积分

### 存储空间
- **日线数据**: 约1MB/股票/年
- **分钟数据**: 约100MB/股票/年
- **完整数据**: 约150MB/股票

### API限制
- **分钟数据**: 每天最多2次访问
- **请求间隔**: 默认0.3秒
- **并发数量**: 默认3个worker

## 🔧 配置文件

### 环境配置 (.env.data)
```bash
# 查看当前配置
cat .env.data | grep TUSHARE

# 主要配置项
TUSHARE_TOKEN=your_token
TUSHARE_POINTS_PER_MINUTE=200
TUSHARE_DATA_DIR=your_data_path
```

### 调试配置
```bash
# 查看详细日志
export TUSHARE_LOG_LEVEL=DEBUG
python tushare_main.py --mode full --preset quick_test

# 查看API配置
python -c "
from tushare_config import TushareConfigManager
print(TushareConfigManager().get_api_config())
"
```

## 📞 快速帮助

### 查看所有选项
```bash
python tushare_main.py --help
```

### 常见错误处理
```bash
# Token未配置
export TUSHARE_TOKEN="your_token_here"

# 权限不足
python tushare_main.py --mode full \
    --preset quick_test  # 使用最小配置
```

---

**🎉 推荐起始命令**:
```bash
# 1. 检查系统
python tushare_main.py --mode report

# 2. 快速测试
python tushare_main.py --mode full --preset quick_test

# 3. 查看结果
ls -la $TUSHARE_DATA_DIR
```