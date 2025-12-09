# Tushare配置和使用指南

## 📋 概述

Tushare Pro是一个专业的金融数据服务平台，为量化投资提供全面、准确、及时的金融数据。本指南将帮助您配置和使用Tushare数据接口，与qlib框架无缝集成。

## 🛠️ 环境配置

### 1. 安装依赖

```bash
# 安装Tushare依赖
pip install -r scripts_custom/tushare_requirements.txt

# 或单独安装核心依赖
pip install tushare pandas numpy requests
```

### 2. 环境变量配置

项目根目录的 `.env` 文件已配置好Tushare Token：

```env
# Tushare Pro Token
TUSHARE_TOKEN=5307a1ee47d71dd7db023120cbd088a8dabff1f082570573688e32d7

# 其他配置
TUSHARE_API_URL=https://api.tushare.pro
TUSHARE_POINTS_PER_MINUTE=200
REQUEST_DELAY=0.2
```

### 3. 目录结构

```
qlib/
├── .env                                    # 环境变量配置
├── qlib/contrib/tushare/                    # Tushare模块
│   ├── __init__.py                          # 模块初始化
│   ├── config.py                            # 配置管理
│   ├── data_provider.py                     # 行情数据提供者
│   ├── fin_data_provider.py                 # 基本面数据提供者
│   └── indicator_provider.py                # 技术指标提供者
└── scripts_custom/                           # 自定义脚本
    ├── tushare_config_setup.py              # 配置测试脚本
    ├── tushare_data_downloader.py           # 数据下载脚本
    ├── tushare_requirements.txt             # 依赖列表
    └── Tushare配置指南.md                     # 本文档
```

## 🚀 快速开始

### 1. 验证配置

运行配置测试脚本验证Tushare连接：

```bash
cd scripts_custom
python tushare_config_setup.py
```

预期输出：
```
Tushare配置和数据获取测试
============================================================
环境配置检查
============================================================
✅ .env文件存在
✅ TUSHARE_TOKEN已设置: 5307a1ee...
✅ 数据目录存在: tushare_data

开始测试各项功能...
✅ 连接测试 通过
✅ 行情数据测试 通过
✅ 财务数据测试 通过
✅ 技术指标测试 通过
✅ 交易日历测试 通过

测试结果: 5/5 通过
🎉 所有测试通过！Tushare配置正确，可以使用。
```

### 2. 下载股票列表

```bash
# 下载所有A股股票列表
python tushare_data_downloader.py --download stocks
```

### 3. 下载行情数据

```bash
# 下载日线数据（最近1年）
python tushare_data_downloader.py \
  --download market \
  --frequencies 1d \
  --stocks 100 \
  --batch-size 20

# 下载多周期数据
python tushare_data_downloader.py \
  --download market \
  --frequencies 1d 1w \
  --start-date 20230101 \
  --end-date 20231231
```

### 4. 下载财务数据

```bash
# 下载财务指标数据
python tushare_data_downloader.py \
  --download financial \
  --stocks 50 \
  --start-date 20230101
```

## 📊 数据类型和使用

### 1. 行情数据

#### 支持的频率
- `1d`: 日线数据
- `1w`: 周线数据
- `1m`: 月线数据

#### 数据字段
```python
# 标准字段
fields = ['open', 'high', 'low', 'close', 'volume', 'amount']

# 扩展字段
fields.extend(['pre_close', 'change', 'pct_chg', 'pe', 'pb'])
```

#### 使用示例
```python
from qlib.contrib.tushare import TushareDataProvider

provider = TushareDataProvider()

# 获取日线数据
market_data = provider.get_market_data(
    instruments=['000001.SZ', '000002.SZ'],
    frequency='1d',
    start_time='20230101',
    end_time='20231231'
)

for stock, df in market_data.items():
    print(f"{stock}: {df.shape}")
```

### 2. 基本面数据

#### 财务指标
```python
from qlib.contrib.tushare import TushareFinDataProvider

provider = TushareFinDataProvider()

# 获取综合基本面数据
fin_data = provider.get_comprehensive_fina_data(
    instruments=['000001.SZ'],
    periods=4  # 最近4个季度
)
```

#### 主要指标类别
- **盈利能力**: ROE, ROA, 毛利率, 净利率
- **成长性**: 营收增长率, 净利润增长率
- **偿债能力**: 资产负债率, 流动比率, 速动比率
- **运营效率**: 总资产周转率, 存货周转率

### 3. 技术指标

#### 内置技术指标
```python
from qlib.contrib.tushare import TushareIndicatorProvider

provider = TushareIndicatorProvider()

# MA信号
ma_signals = provider.get_ma_signals(
    instruments=['000001.SZ'],
    ma_short=5,
    ma_long=20
)

# RSI信号
rsi_signals = provider.get_rsi_signals(
    instruments=['000001.SZ'],
    period=14
)

# MACD信号
macd_signals = provider.get_macd_signals(
    instruments=['000001.SZ']
)

# 综合技术信号
all_signals = provider.get_all_technical_signals(
    instruments=['000001.SZ']
)
```

## 🔧 高级配置

### 1. 自定义请求参数

```python
# 修改请求延迟
import os
os.environ['REQUEST_DELAY'] = '0.5'  # 500ms间隔

# 修改重试次数
os.environ['MAX_RETRIES'] = '5'
```

### 2. 批量下载配置

```bash
# 大批量下载配置
python tushare_data_downloader.py \
  --stocks 1000 \
  --batch-size 100 \
  --download market financial indicators \
  --frequencies 1d 1w
```

### 3. 增量更新

```bash
# 增量下载最近30天数据
python tushare_data_downloader.py \
  --download market \
  --start-date $(date -d '30 days ago' +%Y%m%d) \
  --end-date $(date +%Y%m%d)
```

## 📈 性能优化建议

### 1. API调用优化
- 使用批量下载减少API调用次数
- 设置合理的请求间隔避免触发限制
- 使用分批下载避免内存溢出

### 2. 数据存储优化
- 定期清理过期缓存数据
- 使用压缩存储节省磁盘空间
- 实现数据版本管理

### 3. 错误处理
- 实现自动重试机制
- 记录失败请求便于后续重试
- 监控API使用量避免超限

## 🔍 故障排除

### 常见问题

#### 1. Token无效
```
错误: TUSHARE_TOKEN未设置或无效
解决: 检查.env文件中的token是否正确
```

#### 2. API限制
```
错误: 请求频率过高
解决: 增加REQUEST_DELAY值或减少batch_size
```

#### 3. 网络连接问题
```
错误: 连接超时
解决: 检查网络连接，增加TIMEOUT值
```

### 日志查看

```bash
# 查看下载日志
tail -f scripts_custom/tushare_downloader.log

# 查看错误信息
grep ERROR scripts_custom/tushare_downloader.log
```

## 📋 API使用限制

### Tushare Pro积分限制
- 每分钟最多200积分
- 单次调用消耗1-10积分
- 建议控制调用频率

### 推荐使用策略
- 使用批量接口减少积分消耗
- 优先下载重要数据
- 实现本地缓存减少重复请求

## 🔗 相关链接

- [Tushare Pro官网](https://tushare.pro/)
- [Tushare文档](https://tushare.pro/document/2)
- [API接口文档](https://tushare.pro/document/1)
- [qlib项目](https://github.com/microsoft/qlib)

---

**最后更新**: 2024年12月9日
**状态**: 配置完成，可以使用