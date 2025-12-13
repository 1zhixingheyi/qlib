# QMT数据收集器

基于Qlib架构的QMT(迅投MiniQMT)数据下载工具，支持多频率A股数据采集。

## 功能特性

### 🔄 支持的数据频率
- **tick**: 逐笔成交数据，毫秒级精度
- **1m**: 1分钟K线数据
- **5m**: 5分钟K线数据
- **15m**: 15分钟K线数据
- **30m**: 30分钟K线数据
- **1h**: 1小时K线数据
- **1d**: 日K线数据

### 🛡️ 数据质量保证
- 价格逻辑验证（low ≤ open,close ≤ high）
- 异常值检测和处理
- 交易时间过滤
- 数据完整性检查
- 自动重试机制

### ⚡ 性能优化
- 多线程并发下载
- 智能数据缓存
- 增量更新支持
- 断点续传功能

## 环境要求

### 系统要求
- Windows 10/11 (QMT目前仅支持Windows)
- Python 3.7+
- QMT量化交易终端

### Python依赖
```bash
pip install pandas numpy tqdm loguru pytz
```

### QMT依赖
- 安装迅投MiniQMT量化交易终端
- 配置xtquant模块路径

## 安装配置

### 1. QMT安装
1. 下载并安装[迅投MiniQMT](https://www.xtquant.com/)
2. 启动QMT终端并登录
3. 记录QMT安装路径（通常为 `C:\Program Files (x86)\XuntouQuant`

### 2. Python环境配置
```bash
# 确保xtquant模块可用
python -c "from xtquant import xtdata; print('QMT module loaded successfully')"
```

## 使用方法

### 快速开始

#### 1. 简化版下载器（推荐新手）
```bash
cd scripts/data_collector/qmt
python simple_qmt_downloader.py
```

#### 2. 完整版收集器
```bash
# 下载1分钟数据
python collector.py download_data \
    --interval 1m \
    --source_dir ./data/source \
    --start 2024-01-01 \
    --end 2024-01-31 \
    --limit_nums 100

# 下载5分钟数据
python collector.py download_data \
    --interval 5m \
    --source_dir ./data/source \
    --start 2024-01-01 \
    --end 2024-01-31

# 下载tick数据（数据量大，谨慎使用）
python collector.py download_data \
    --interval tick \
    --source_dir ./data/source \
    --start 2024-01-01 \
    --end 2024-01-02 \
    --limit_nums 10
```

### 3. 数据标准化
```bash
python collector.py normalize_data \
    --source_dir ./data/source \
    --normalize_dir ./data/normalize \
    --interval 1m \
    --qlib_data_1d_dir /path/to/qlib_1d_data
```

### 高级用法

#### 自定义下载脚本
```python
from pathlib import Path
from simple_qmt_downloader import SimpleQMTDownloader

# 创建下载器
downloader = SimpleQMTDownloader(
    qmt_path="C:/Program Files (x86)/XuntouQuant",
    session_id=0
)

# 获取股票列表
stocks = ['000001.SZ', '600036.SH', '600519.SH']

# 下载1分钟数据
data = downloader.download_data(
    symbols=stocks,
    frequency='1m',
    start_date='2024-01-01',
    end_date='2024-01-31',
    save_dir='./custom_data'
)

print(f"下载完成，共 {len(data)} 只股票")
```

#### 批量下载多频率数据
```python
# 下载多频率数据
frequencies = ['1m', '5m', '15m', '30m']
downloader.download_all_frequencies(
    symbols=stocks,
    start_date='2024-01-01',
    end_date='2024-01-31',
    save_dir='./multi_freq_data',
    frequencies=frequencies
)
```

## 配置参数

### 收集器参数
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `interval` | str | "1m" | 数据频率：tick,1m,5m,15m,30m,1h,1d |
| `start` | str | None | 开始日期，格式：YYYY-MM-DD |
| `end` | str | None | 结束日期，格式：YYYY-MM-DD |
| `max_workers` | int | 4 | 并发线程数 |
| `max_collector_count` | int | 2 | 最大重试次数 |
| `delay` | float | 0.1 | 请求间隔(秒) |
| `limit_nums` | int | None | 限制下载数量 |
| `qmt_path` | str | None | QMT安装路径 |
| `session_id` | int | 0 | QMT会话ID |

### 标准化参数
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `enable_quality_check` | bool | True | 启用数据质量检查 |
| `enable_outlier_detection` | bool | True | 启用异常值检测 |
| `qlib_data_1d_dir` | str | None | 1d数据目录（用于复权） |

## 数据格式

### Tick数据格式
```
datetime,symbol,price,volume,amount,ask_price_1,ask_volume_1,bid_price_1,bid_volume_1
2024-01-01 09:30:00.000,000001,10.50,100,1050.0,10.51,500,10.49,300
```

### K线数据格式
```
datetime,symbol,open,high,low,close,volume,amount
2024-01-01 09:30:00,000001,10.48,10.52,10.45,10.50,1500,15750.0
```

## 性能优化建议

### 1. 并发设置
```python
# 根据网络和CPU性能调整
max_workers = 8  # 推荐4-16
delay = 0.05     # 推荐0.05-0.2秒
```

### 2. 数据分批
```python
# 大批量数据分批下载
batch_size = 50
stocks = get_stock_list()

for i in range(0, len(stocks), batch_size):
    batch = stocks[i:i+batch_size]
    downloader.download_data(batch, ...)
```

### 3. 存储优化
```python
# 使用SSD存储提升I/O性能
save_dir = "D:/qmt_data"  # 使用高速磁盘

# 定期清理缓存
import shutil
shutil.rmtree("./cache")  # 清理缓存目录
```

## 故障排除

### 常见问题

#### 1. QMT连接失败
```bash
❌ QMT connection failed with code: -1
```
**解决方案**:
- 确保QMT终端正在运行
- 检查QMT安装路径是否正确
- 尝试重新启动QMT终端

#### 2. 数据获取异常
```bash
❌ 获取 000001 数据失败: Market data not available
```
**解决方案**:
- 检查网络连接
- 确认股票代码格式正确
- 验证时间范围是否有效

#### 3. 内存不足
```bash
❌ MemoryError: Unable to allocate array
```
**解决方案**:
- 减少`max_workers`数量
- 降低`limit_nums`限制
- 分批下载数据

### 日志调试
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# 启用详细日志
downloader = SimpleQMTDownloader()
downloader.enable_logging = True
```

## 最佳实践

### 1. 生产环境使用
```python
# 使用配置文件管理参数
config = {
    "interval": "1m",
    "max_workers": 4,
    "delay": 0.1,
    "enable_quality_check": True,
    "backup_enabled": True
}
```

### 2. 监控和告警
```python
# 下载状态监控
def monitor_download_status(downloader):
    status = downloader.get_download_status()
    if status['error_rate'] > 0.1:  # 错误率超过10%
        send_alert("数据下载错误率过高")
```

### 3. 数据备份
```python
# 自动备份重要数据
import shutil
from datetime import datetime

backup_dir = f"backup_{datetime.now().strftime('%Y%m%d')}"
shutil.copytree("./data", backup_dir)
```

## 扩展开发

### 自定义数据源
```python
class CustomDataSource(QMTCollector):
    def get_custom_data(self, symbol, start, end):
        # 实现自定义数据获取逻辑
        pass
```

### 自定义质量检查
```python
def custom_quality_check(df):
    # 实现自定义质量检查逻辑
    return df_cleaned
```

## 数据格式统一

### 设计原则
QMT收集器遵循项目的**统一数据格式标准**，确保与其他收集器(Baostock、Yahoo等)的输出格式完全一致。

### 格式统一机制

#### 1. 字段映射标准化
```python
# QMT原始字段 → 项目标准字段
field_mapping = {
    'time': 'datetime',      # 时间戳
    'code': 'symbol',        # 股票代码
    'preclose': 'pre_close', # 昨收价
    'pctChg': 'pct_change'   # 涨跌幅
}
```

#### 2. 数据类型标准化
- **时间戳**: 统一为`datetime`类型
- **股票代码**: 统一为`string`类型
- **价格/成交量**: 统一为`float64`类型
- **缺失字段**: 自动填充`NaN`

#### 3. 增量更新支持
```python
# 智能数据合并
existing_df + new_df → 去重 → 时间排序 → 保存
```

#### 4. 跨平台兼容
```python
# 统一文件命名
Normalize.code_to_fname("000001.SZ") → "000001_SZ.csv"
```

### 标准CSV格式

#### Tick数据格式
```csv
datetime,symbol,price,volume,amount,ask_price_1,ask_volume_1,bid_price_1,bid_volume_1
2024-01-01 09:30:00.000,000001,10.50,100,1050.0,10.51,500,10.49,300
```

#### K线数据格式
```csv
datetime,symbol,open,high,low,close,volume,amount,pre_close,change,pct_change
2024-01-01 09:30:00,000001,10.48,10.52,10.45,10.50,1500,15750.0,10.45,0.05,0.48
```

**详细设计说明**: [DATA_FORMAT_UNIFICATION.md](DATA_FORMAT_UNIFICATION.md)

## 更新日志

### v1.0.0 (2024-01-XX)
- 初始版本发布
- 支持tick和分钟级数据下载
- 基础数据质量检查
- 多线程并发下载
- ✨ **数据格式统一**: 与项目其他收集器完全兼容
- ✨ **增量更新支持**: 智能数据合并和去重
- ✨ **官方API集成**: 基于QMT官方推荐用法

## 联系方式

- **Issues**: [GitHub Issues](https://github.com/microsoft/qlib/issues)
- **文档**: [Qlib官方文档](https://qlib.readthedocs.io/)
- **QMT支持**: [迅投官网](https://www.xtquant.com/)

## 许可证

本项目基于MIT许可证开源，详见[LICENSE](../../../LICENSE)文件。