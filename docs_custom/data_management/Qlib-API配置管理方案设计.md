# Qlib API配置管理方案设计（KISS原则简化版）

## 🎯 设计目标

基于KISS原则（Keep It Simple, Stupid），在现有Qlib数据收集器架构基础上，实现简单高效的多数据源统一调度配置。

## 📋 核心设计思路

### 1. 统一调度器设计

在 `scripts/data_collector/` 中创建一个统一的调度器，管理所有数据源收集器的优先级和调用顺序。

### 2. 配置文件驱动

使用简单的YAML配置文件定义数据源优先级和接口映射。

### 3. 最小化改动

充分利用现有的 `BaseCollector` 架构，避免重复造轮子。

## 🏗️ 简化架构设计

```mermaid
graph TD
    A[统一调度器] --> B[QmtCollector]
    A --> C[TushareCollector]
    A --> D[AkshareCollector]
    A --> E[BaostockCollector]

    A --> F[配置管理器]
    F --> G[data_source_config.yaml]

    B --> H[统一CSV格式]
    C --> H
    D --> H
    E --> H

    H --> I[现有Normalize流程]
    I --> J[Qlib二进制格式]
```

## 📁 文件结构

```text
scripts/data_collector/
├── base.py                    # 现有基类（不变）
├── scheduler.py              # 新增：统一调度器
├── config/
│   └── data_source_config.yaml  # 新增：数据源配置
├── qmt/
│   └── collector.py          # 现有QMT收集器
├── tushare/
│   └── collector.py          # 现有Tushare收集器
├── akshare/
│   └── collector.py          # 新增：Akshare收集器
└── baostock/
    └── collector.py          # 现有Baostock收集器
```

## ⚙️ 核心组件实现

### 1. 数据源配置文件

**文件位置**: `scripts/data_collector/config/data_source_config.yaml`

```yaml
# 数据源优先级配置
data_sources:
  # 日线数据优先级
  daily:
    - name: "qmt"
      priority: 1
      enabled: true
      cost_points: 0
      max_requests_per_day: null
    - name: "baostock"
      priority: 2
      enabled: true
      cost_points: 0
      max_requests_per_day: null
    - name: "tushare"
      priority: 3
      enabled: false  # 需要积分，谨慎使用
      cost_points: 200
      max_requests_per_day: 100
    - name: "akshare"
      priority: 4
      enabled: true
      cost_points: 0
      max_requests_per_day: null

  # 分钟数据优先级
  minute_1:
    - name: "qmt"
      priority: 1
      enabled: true
      cost_points: 0
    - name: "tushare"
      priority: 2
      enabled: false  # 积分限制
      cost_points: 200
    - name: "akshare"
      priority: 3
      enabled: true
      cost_points: 0

  # Tick数据优先级
  tick:
    - name: "qmt"
      priority: 1
      enabled: true
      cost_points: 0

# 全局设置
global_settings:
  # 自动切换数据源
  auto_switch_enabled: true
  # 失败重试次数
  max_retries: 2
  # 数据质量检查
  quality_check: true
  # 并行下载
  parallel_download: true
  max_workers: 4
```

### 2. 统一调度器

**文件位置**: `scripts/data_collector/scheduler.py`

```python
"""
统一数据源调度器
简单实现多数据源优先级调度和失败切换
"""

import yaml
from typing import List, Dict, Optional, Type
from pathlib import Path
from loguru import logger
from abc import ABC, abstractmethod

from .base import BaseCollector
from .qmt.collector import QmtCollector
from .baostock.collector import BaostockCollector
from .akshare.collector import AkshareCollector  # 需要实现


class DataSourceScheduler:
    """数据源调度器"""

    def __init__(self, config_path: str = None):
        """
        初始化调度器

        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path or Path(__file__).parent / "config" / "data_source_config.yaml"
        self.config = self._load_config()
        self.collectors = self._init_collectors()

    def _load_config(self) -> Dict:
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return self._get_default_config()

    def _get_default_config(self) -> Dict:
        """获取默认配置"""
        return {
            "data_sources": {
                "daily": [
                    {"name": "baostock", "priority": 1, "enabled": True}
                ]
            },
            "global_settings": {
                "auto_switch_enabled": True,
                "max_retries": 2
            }
        }

    def _init_collectors(self) -> Dict[str, BaseCollector]:
        """初始化所有收集器"""
        collector_map = {
            "qmt": QmtCollector,
            "baostock": BaostockCollector,
            "akshare": AkshareCollector,
            # "tushare": TushareCollector,  # 需要token配置
        }

        collectors = {}
        for name, collector_class in collector_map.items():
            try:
                # 使用默认参数初始化收集器
                collectors[name] = collector_class(save_dir="temp_download")
                logger.info(f"初始化收集器: {name}")
            except Exception as e:
                logger.warning(f"初始化收集器 {name} 失败: {e}")

        return collectors

    def get_collector_for_interval(self, interval: str) -> List[BaseCollector]:
        """
        根据时间周期获取按优先级排序的收集器列表

        Args:
            interval: 时间周期 (daily, minute_1, tick)

        Returns:
            按优先级排序的收集器列表
        """
        interval_key = self._map_interval(interval)
        sources = self.config.get("data_sources", {}).get(interval_key, [])

        available_collectors = []
        for source in sources:
            if not source.get("enabled", False):
                continue

            collector_name = source["name"]
            if collector_name in self.collectors:
                available_collectors.append(self.collectors[collector_name])

        return available_collectors

    def _map_interval(self, interval: str) -> str:
        """映射时间周期名称"""
        mapping = {
            "1d": "daily",
            "1min": "minute_1",
            "tick": "tick"
        }
        return mapping.get(interval, interval)

    def download_data(
        self,
        instruments: List[str],
        interval: str = "1d",
        start_date: str = None,
        end_date: str = None,
        save_dir: str = None
    ) -> bool:
        """
        使用优先级调度下载数据

        Args:
            instruments: 股票代码列表
            interval: 时间周期
            start_date: 开始日期
            end_date: 结束日期
            save_dir: 保存目录

        Returns:
            是否下载成功
        """
        collectors = self.get_collector_for_interval(interval)

        if not collectors:
            logger.error(f"没有可用的收集器支持 {interval} 数据")
            return False

        max_retries = self.config.get("global_settings", {}).get("max_retries", 2)

        for retry_count in range(max_retries + 1):
            for collector in collectors:
                try:
                    logger.info(f"尝试使用 {collector.__class__.__name__} 下载数据 (重试: {retry_count})")

                    # 设置收集器参数
                    if save_dir:
                        collector.save_dir = save_dir
                    if start_date:
                        collector.start = start_date
                    if end_date:
                        collector.end = end_date

                    # 下载数据
                    collector.download(instruments, interval=interval)

                    logger.info(f"使用 {collector.__class__.__name__} 成功下载 {len(instruments)} 只股票的 {interval} 数据")
                    return True

                except Exception as e:
                    logger.warning(f"使用 {collector.__class__.__name__} 下载失败: {e}")
                    continue

        logger.error(f"所有收集器都失败了，无法下载 {interval} 数据")
        return False


class UnifiedDataDownloader:
    """统一数据下载器 - 提供简单的API接口"""

    def __init__(self, config_path: str = None):
        self.scheduler = DataSourceScheduler(config_path)

    def download_daily_data(
        self,
        instruments: List[str],
        start_date: str = None,
        end_date: str = None,
        save_dir: str = None
    ) -> bool:
        """下载日线数据"""
        return self.scheduler.download_data(
            instruments=instruments,
            interval="1d",
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir
        )

    def download_minute_data(
        self,
        instruments: List[str],
        start_date: str = None,
        end_date: str = None,
        save_dir: str = None
    ) -> bool:
        """下载分钟线数据"""
        return self.scheduler.download_data(
            instruments=instruments,
            interval="1min",
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir
        )

    def download_tick_data(
        self,
        instruments: List[str],
        start_date: str = None,
        end_date: str = None,
        save_dir: str = None
    ) -> bool:
        """下载tick数据"""
        return self.scheduler.download_data(
            instruments=instruments,
            interval="tick",
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir
        )


# 便捷函数
def download_a_share_data(
    instruments: List[str],
    intervals: List[str] = None,
    start_date: str = None,
    end_date: str = None,
    save_dir: str = None,
    config_path: str = None
) -> bool:
    """
    便捷的A股数据下载函数

    Args:
        instruments: 股票代码列表，如 ["000001.SZ", "600000.SH"]
        intervals: 数据周期列表，如 ["1d", "1min"]
        start_date: 开始日期，格式：YYYY-MM-DD
        end_date: 结束日期，格式：YYYY-MM-DD
        save_dir: 保存目录
        config_path: 配置文件路径

    Returns:
        是否全部下载成功
    """
    if intervals is None:
        intervals = ["1d"]  # 默认只下载日线

    downloader = UnifiedDataDownloader(config_path)

    all_success = True
    for interval in intervals:
        success = downloader.scheduler.download_data(
            instruments=instruments,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            save_dir=save_dir
        )
        if not success:
            all_success = False

    return all_success
```

### 3. Akshare收集器（补充实现）

**文件位置**: `scripts/data_collector/akshare/collector.py`

```python
"""
Akshare数据收集器
基于akshare库实现A股数据下载
"""

import akshare as ak
import pandas as pd
from pathlib import Path
from typing import List, Optional
from loguru import logger

from ..base import BaseCollector


class AkshareCollector(BaseCollector):
    """Akshare数据收集器"""

    def __init__(self, save_dir: str, **kwargs):
        super().__init__(save_dir, **kwargs)
        logger.info("初始化Akshare数据收集器")

    def download(
        self,
        instruments: List[str],
        interval: str = "1d",
        start_date: str = None,
        end_date: str = None,
    ):
        """
        下载股票数据

        Args:
            instruments: 股票代码列表
            interval: 数据周期
            start_date: 开始日期
            end_date: 结束日期
        """
        logger.info(f"开始下载 {len(instruments)} 只股票的 {interval} 数据")

        # 设置默认日期范围
        if start_date is None:
            start_date = self.DEFAULT_START_DATETIME_1D.strftime("%Y%m%d")
        if end_date is None:
            end_date = self.DEFAULT_END_DATETIME_1D.strftime("%Y%m%d")

        failed_instruments = []

        for instrument in instruments:
            try:
                if self._download_single_stock(instrument, interval, start_date, end_date):
                    logger.info(f"成功下载 {instrument} 的 {interval} 数据")
                else:
                    failed_instruments.append(instrument)
                    logger.warning(f"下载 {instrument} 的 {interval} 数据失败")
            except Exception as e:
                failed_instruments.append(instrument)
                logger.error(f"下载 {instrument} 时发生异常: {e}")

        if failed_instruments:
            logger.warning(f"以下股票下载失败: {failed_instruments}")

    def _download_single_stock(self, instrument: str, interval: str, start_date: str, end_date: str) -> bool:
        """下载单只股票数据"""
        # 转换股票代码格式
        ak_symbol = self._convert_symbol_to_akshare(instrument)

        try:
            if interval == "1d":
                df = ak.stock_zh_a_hist(
                    symbol=ak_symbol,
                    period="daily",
                    start_date=start_date,
                    end_date=end_date,
                    adjust=""
                )
            elif interval == "1min":
                df = ak.stock_zh_a_hist_min_em(
                    symbol=ak_symbol,
                    period="1",
                    start_date=start_date,
                    end_date=end_date,
                    adjust=""
                )
            else:
                logger.error(f"不支持的数据周期: {interval}")
                return False

            if df is None or df.empty:
                logger.warning(f"获取到空数据: {instrument}")
                return False

            # 数据格式标准化
            df = self._normalize_dataframe(df, interval)

            # 保存数据
            self.save_instrument(df, instrument, interval)
            return True

        except Exception as e:
            logger.error(f"下载 {instrument} 数据时发生错误: {e}")
            return False

    def _convert_symbol_to_akshare(self, instrument: str) -> str:
        """将股票代码转换为akshare格式"""
        # "000001.SZ" -> "000001"
        # "600000.SH" -> "600000"
        return instrument.split('.')[0]

    def _normalize_dataframe(self, df: pd.DataFrame, interval: str) -> pd.DataFrame:
        """标准化数据框格式"""
        if interval == "1d":
            # 日线数据字段映射
            column_mapping = {
                '日期': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume',
                '成交额': 'amount'
            }
        elif interval == "1min":
            # 分钟线数据字段映射
            column_mapping = {
                '时间': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume',
                '成交额': 'amount'
            }
        else:
            return df

        # 重命名列
        df = df.rename(columns=column_mapping)

        # 确保必要的列存在
        required_columns = ['date', 'open', 'close', 'high', 'low', 'volume']
        for col in required_columns:
            if col not in df.columns:
                logger.warning(f"缺少必要列: {col}")

        return df
```

## 🚀 使用示例

### 1. 简单使用

```python
from scripts.data_collector.scheduler import download_a_share_data

# 下载50只股票的日线和分钟线数据
instruments = ["000001.SZ", "600000.SH", "000002.SZ"]  # 股票代码列表

success = download_a_share_data(
    instruments=instruments,
    intervals=["1d", "1min"],
    start_date="2024-01-01",
    end_date="2024-12-31",
    save_dir="E:/Database/.qlib/qlib_data/cn_data/raw"
)

if success:
    print("数据下载成功！")
else:
    print("数据下载失败，请检查日志")
```

### 2. 使用调度器

```python
from scripts.data_collector.scheduler import UnifiedDataDownloader

# 创建下载器
downloader = UnifiedDataDownloader()

# 下载日线数据
downloader.download_daily_data(
    instruments=["000001.SZ", "600000.SH"],
    start_date="2024-01-01",
    end_date="2024-12-31",
    save_dir="E:/Database/.qlib/qlib_data/cn_data/raw/daily"
)

# 下载分钟线数据
downloader.download_minute_data(
    instruments=["000001.SZ"],
    start_date="2024-12-01",
    end_date="2024-12-31",
    save_dir="E:/Database/.qlib/qlib_data/cn_data/raw/1min"
)
```

### 3. 自定义配置

```python
from scripts.data_collector.scheduler import DataSourceScheduler

# 使用自定义配置文件
scheduler = DataSourceScheduler(config_path="path/to/custom_config.yaml")

# 手动选择数据源
success = scheduler.download_data(
    instruments=["000001.SZ"],
    interval="1d",
    save_dir="custom_data_dir"
)
```

## 🔧 配置管理

### 动态修改配置

```python
from scripts.data_collector.scheduler import DataSourceScheduler

scheduler = DataSourceScheduler()

# 临时启用tushare
scheduler.config["data_sources"]["daily"][2]["enabled"] = True

# 下载高精度数据（使用积分）
success = scheduler.download_data(
    instruments=["000001.SZ"],
    interval="1d",
    save_dir="premium_data"
)
```

## 📊 优势总结

### 1. 简单性

- 基于现有架构，最小化改动
- 配置文件驱动，易于理解和修改
- 统一API接口，降低使用复杂度

### 2. 灵活性

- 支持动态配置数据源优先级
- 自动失败切换机制
- 可扩展新的数据源

### 3. 可靠性

- 利用现有成熟的收集器
- 多重备份机制
- 完整的错误处理和日志

### 4. 成本控制

- 优先使用免费数据源
- 配置积分消耗限制
- 智能数据源选择

## 🔄 与现有流程集成

```bash
# 1. 下载数据（使用统一调度器）
python scripts/data_collector/scheduler.py --instruments "000001.SZ,600000.SH" --intervals "1d,1min"

# 2. 数据标准化（现有流程）
python scripts/dump_bin.py --csv_path data/csv --qlib_dir data/qlib_bin --region cn

# 3. 数据质量检查（现有流程）
python scripts/check_data_health.py check_data --qlib_dir data/qlib_bin
```

## 🎯 总结

这个简化方案完全符合您的思路：

1. ✅ **在 `scripts/data_collector` 中配置所有数据源接口**
2. ✅ **统一调度器根据优先级设置调用不同数据收集器**
3. ✅ **符合前面的设计思路**
4. ✅ **遵循KISS原则，简单高效**

`✶ Insight ─────────────────────────────────────`
这个简化方案的核心优势在于：
- **最小化架构复杂度**：直接基于现有BaseCollector，避免过度设计

- **配置驱动灵活性**：通过YAML文件轻松控制数据源优先级和启用状态

- **渐进式集成**：可以逐步添加新数据源而不影响现有功能

- **实用导向**：专注于解决实际的数据下载调度需求，而非理论架构

`─────────────────────────────────────────────────`

    def get_data(
        self,
        symbols: List[str] = None,
        start_date: str = None,
        end_date: str = None,
        frequency: str = '1d',
        **kwargs
    ) -> pd.DataFrame:
        """获取Tushare数据"""

        # 数据类型映射
        interface_map = {
            '1d': 'pro.daily',
            '1w': 'pro.weekly',
            '1m': 'pro.bar',
            '5m': 'pro.bar',
            'tick': 'pro.tick',
            'fund': 'fund_basic'
        }

        interface = interface_map.get(frequency, 'pro.daily')

        # 检查积分限制
        if not self._check_points_availability(interface, len(symbols or [])):
            # 积分不足，触发告警
            self.cost_calculator.alert_points_insufficient()

        try:
            # 调用Tushare接口
            if interface == 'pro.daily':
                data = self._get_daily_data(symbols, start_date, end_date)
            elif interface == 'pro.bar':
                data = self._get_bar_data(symbols, frequency, start_date, end_date)
            elif interface == 'pro.tick':
                data = self._get_tick_data(symbols, start_date, end_date)
            else:
                data = self._get_generic_data(interface, symbols, **kwargs)

            # 更新积分使用量
            self.points_used += self.cost_calculator.calculate_cost(
                interface, len(symbols or [])
            )

            # 数据验证
            validation_result = self.validate_data(data)
            if not validation_result['passed']:
                self._log_quality_issues(validation_result)

            return data

        except Exception as e:
            # 错误处理和回退策略
            logger.error(f"Tushare API error: {e}")
            raise DataSourceError(f"Tushare API failed: {e}", source="tushare")

    def _get_daily_data(self, symbols: List[str], start_date: str, end_date: str) -> pd.DataFrame:
        """获取日线数据"""
        all_data = []

        for symbol in symbols:
            try:
                df = self.client.daily(
                    ts_code=symbol,
                    start_date=start_date,
                    end_date=end_date
                )
                if not df.empty:
                    all_data.append(df)
            except Exception as e:
                logger.warning(f"Failed to get {symbol} daily data: {e}")
                continue

        if all_data:
            return pd.concat(all_data, ignore_index=True)
        else:
            return pd.DataFrame()

    def get_capabilities(self) -> Dict[str, Any]:
        """获取Tushare能力"""
        return {
            'supported_frequencies': ['tick', '1m', '5m', '15m', '30m', '1h', '1d', '1w', '1M'],
            'data_types': ['stock', 'fund', 'index', 'bond', 'futures', 'forex'],
            'real_time': True,
            'historical': True,
            'max_symbols_per_request': 5000,
            'rate_limits': self.config.get('rate_limit', {}),
            'quality_score': 0.95
        }
```

#### 3.3 QMT适配器
```python
class QMTAdapter(BaseDataSourceAdapter):
    """QMT数据源适配器"""

    def __init__(self, config: Dict):
        super().__init__(config)
        self.client = self._initialize_client()

    def _initialize_client(self):
        """初始化QMT客户端"""
        import xtquant.xtdata as xtdata

        try:
            # 连接QMT
            connection_result = xtdata.connect()
            if not connection_result:
                raise ConnectionError("Failed to connect to QMT")

            logger.info("QMT connected successfully")
            return xtdata

        except Exception as e:
            logger.error(f"QMT connection failed: {e}")
            raise DataSourceError(f"QMT initialization failed: {e}", source="qmt")

    def get_data(
        self,
        symbols: List[str] = None,
        start_date: str = None,
        end_date: str = None,
        frequency: str = '1d',
        **kwargs
    ) -> pd.DataFrame:
        """获取QMT数据"""

        # QMT频率映射
        qmt_freq_map = {
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '1d': '1d',
            'tick': 'tick'
        }

        period = qmt_freq_map.get(frequency, '1d')

        # 时间格式转换
        start_time = self._convert_to_qmt_time(start_date, frequency)
        end_time = self._convert_to_qmt_time(end_date, frequency)

        all_data = []

        try:
            for symbol in symbols:
                # 获取数据
                data = self.client.get_market_data(
                    stock_list=[symbol],
                    period=period,
                    start_time=start_time,
                    end_time=end_time,
                    dividend_type=1,  # 前复权
                    fill_data=True
                )

                if data is not None and not data.empty:
                    # 格式化数据
                    formatted_data = self._format_qmt_data(data, symbol)
                    all_data.append(formatted_data)

        except Exception as e:
            logger.error(f"QMT API error: {e}")
            raise DataSourceError(f"QMT API failed: {e}", source="qmt")

        if all_data:
            return pd.concat(all_data, ignore_index=True)
        else:
            return pd.DataFrame()

    def _format_qmt_data(self, data: Dict, symbol: str) -> pd.DataFrame:
        """格式化QMT数据为标准格式"""
        # 提取DataFrame
        df = data.get(symbol)
        if df is None:
            return pd.DataFrame()

        # 标准化字段名
        field_mapping = {
            'time': 'datetime',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'volume': 'volume',
            'amount': 'amount',
            'pre_close': 'pre_close'
        }

        # 选择存在的字段并重命名
        available_fields = [field for field in field_mapping.keys() if field in df.columns]
        df = df[available_fields].copy()
        df = df.rename(columns=field_mapping)

        # 添加股票代码
        df['symbol'] = symbol

        # 确保时间格式正确
        if 'datetime' in df.columns:
            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)

        return df.reset_index()

    def get_capabilities(self) -> Dict[str, Any]:
        """获取QMT能力"""
        return {
            'supported_frequencies': ['tick', '1m', '5m', '15m', '30m', '1h', '1d'],
            'data_types': ['stock'],
            'real_time': True,
            'historical': True,
            'max_symbols_per_request': 1000,
            'special_features': ['level2_data', 'tick_data', 'dividend_adjusted'],
            'quality_score': 0.98
        }
```

#### 3.4 AKShare适配器
```python
class AKShareAdapter(BaseDataSourceAdapter):
    """AKShare数据源适配器"""

    def get_data(
        self,
        symbols: List[str] = None,
        start_date: str = None,
        end_date: str = None,
        frequency: str = '1d',
        **kwargs
    ) -> pd.DataFrame:
        """获取AKShare数据"""

        import akshare as ak

        all_data = []

        for symbol in symbols:
            try:
                if frequency in ['1d', 'daily', 'D']:
                    data = ak.stock_zh_a_hist(
                        symbol=symbol,
                        period="daily",
                        start_date=start_date,
                        end_date=end_date,
                        adjust="qfq"  # 前复权
                    )
                elif frequency in ['1m', 'minute']:
                    data = ak.stock_zh_a_hist_min_em(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date,
                        period="1"
                    )
                else:
                    # 其他频率的数据获取
                    data = self._get_generic_data(symbol, frequency, start_date, end_date)

                if data is not None and not data.empty:
                    data['symbol'] = symbol
                    all_data.append(data)

            except Exception as e:
                logger.warning(f"Failed to get {symbol} data from AKShare: {e}")
                continue

        if all_data:
            return pd.concat(all_data, ignore_index=True)
        else:
            return pd.DataFrame()

    def get_capabilities(self) -> Dict[str, Any]:
        """获取AKShare能力"""
        return {
            'supported_frequencies': ['1m', '5m', '15m', '30m', '60m', '1d', '1w', '1M'],
            'data_types': ['stock', 'fund', 'index', 'futures'],
            'real_time': False,  # 有延迟
            'historical': True,
            'max_symbols_per_request': 1000,
            'cost': 0,
            'quality_score': 0.85
        }
```

### 4. 统一数据获取接口 (UnifiedDataGetter)

```python
class UnifiedDataGetter:
    """
    统一数据获取接口 - 为Qlib提供统一的数据访问接口
    """

    def __init__(self, config_file: str = None):
        self.config_manager = ConfigManager(config_file)
        self.selector = IntelligentDataSourceSelector(
            self.config_manager.config,
            self._initialize_data_sources()
        )

        self.adapters = self._initialize_adapters()
        self.cache_manager = CacheManager(self.config_manager.config)
        self.quality_validator = DataQualityValidator()

    def get_data(
        self,
        symbols: List[str] = None,
        start_date: str = None,
        end_date: str = None,
        frequency: str = '1d',
        data_type: str = 'stock',
        prefer_source: str = None,
        validate_quality: bool = True,
        use_cache: bool = True
    ) -> pd.DataFrame:
        """
        统一数据获取接口

        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            frequency: 数据频率
            data_type: 数据类型
            prefer_source: 优先数据源
            validate_quality: 是否验证数据质量
            use_cache: 是否使用缓存

        Returns:
            pd.DataFrame: 标准化的数据
        """

        # 1. 缓存检查
        if use_cache:
            cached_data = self._check_cache(symbols, start_date, end_date, frequency)
            if cached_data is not None:
                return cached_data

        # 2. 选择数据源
        if prefer_source:
            source_name = prefer_source
            selection_reason = f"用户指定: {prefer_source}"
        else:
            source_name, selection_reason = self.selector.select_optimal_source(
                data_type=data_type,
                symbols=symbols,
                frequency=frequency,
                requirements={
                    'high_priority_quality': validate_quality,
                    'cost_sensitive': self.config_manager.config.get('budget_limit', 2000) <= 2000
                }
            )

        # 3. 获取数据
        adapter = self.adapters.get(source_name)
        if not adapter:
            raise DataSourceError(f"Data source {source_name} not available")

        logger.info(f"Using data source: {source_name} ({selection_reason})")

        try:
            data = adapter.get_data(
                symbols=symbols,
                start_date=start_date,
                end_date=end_date,
                frequency=frequency
            )

            # 4. 数据质量验证
            if validate_quality:
                validation_result = self.quality_validator.validate(data, source_name)
                if not validation_result['passed']:
                    logger.warning(f"Data quality issues detected: {validation_result['issues']}")

            # 5. 格式标准化
            standardized_data = self._standardize_format(data)

            # 6. 缓存数据
            if use_cache and not standardized_data.empty:
                self._cache_data(standardized_data, symbols, start_date, end_date, frequency)

            return standardized_data

        except Exception as e:
            logger.error(f"Data retrieval failed from {source_name}: {e}")

            # 5. 故障切换到备用数据源
            if self.config_manager.config.get('intelligent_selection', {}).get('enable_auto_switch', False):
                backup_source = self._get_backup_source(source_name, data_type, frequency)
                if backup_source:
                    logger.info(f"Falling back to backup source: {backup_source}")
                    return self.get_data(
                        symbols=symbols,
                        start_date=start_date,
                        end_date=end_date,
                        frequency=frequency,
                        data_type=data_type,
                        prefer_source=backup_source,
                        validate_quality=validate_quality,
                        use_cache=use_cache
                    )

            raise DataSourceError(f"Failed to retrieve data: {e}", source=source_name)

    def _standardize_format(self, data: pd.DataFrame) -> pd.DataFrame:
        """标准化数据格式"""
        # 确保必要字段存在
        required_fields = ['datetime', 'symbol', 'open', 'high', 'low', 'close', 'volume']

        for field in required_fields:
            if field not in data.columns:
                if field == 'symbol' and 'code' in data.columns:
                    data['symbol'] = data['code']
                elif field == 'datetime' and 'date' in data.columns:
                    data['datetime'] = pd.to_datetime(data['date'])
                elif field == 'datetime' and 'time' in data.columns:
                    data['datetime'] = pd.to_datetime(data['time'])

        # 统一时间格式
        if 'datetime' in data.columns:
            data['datetime'] = pd.to_datetime(data['datetime'])

        # 确保数据类型
        numeric_fields = ['open', 'high', 'low', 'close', 'volume', 'amount']
        for field in numeric_fields:
            if field in data.columns:
                data[field] = pd.to_numeric(data[field], errors='coerce')

        # 排序
        if not data.empty and 'datetime' in data.columns:
            data = data.sort_values('datetime')

        return data
```

### 5. 配置文件示例

```yaml
# qlib_api_config.yaml
data_sources:
  tushare:
    enabled: true
    priority: 1
    token: "your_tushare_token_here"
    points_limit: 2000
    cost_per_call:
      daily: 1
      adj_factor: 1
      income: 20
      stock_basic: 10
    rate_limit:
      requests_per_minute: 60
      retry_delay: 1.0

  qmt:
    enabled: false
    priority: 1
    connection_config:
      qmt_path: "C:\\迅投\\MiniQMT"
      session_id: "your_session_id"
      auto_reconnect: true

  akshare:
    enabled: true
    priority: 3
    cache_config:
      enable_cache: true
      cache_duration: 300
    rate_limit:
      requests_per_minute: 30
      delay_between_requests: 2.0

  baostock:
    enabled: true
    priority: 3
    supported_stocks: 'hs300'
    update_frequency: 'daily'

intelligent_selection:
  enable_auto_switch: true
  quality_threshold: 0.95
  cost_priority_weight: 0.6
  quality_priority_weight: 0.4
  fallback_strategy: best_available

caching:
  enable: true
  cache_dir: "~/.qlib/cache"
  max_cache_size: "10GB"
  cache_duration:
    daily: "1d"
    minute: "1h"
    tick: "5m"

quality_control:
  enable_validation: true
  data_consistency_check: true
  anomaly_detection: true
  alert_threshold:
    price_deviation: 0.02
    volume_deviation: 0.1
    missing_data_threshold: 0.05

budget_limit: 2000
```

## 🚀 集成到Qlib现有逻辑

### 修改BaseCollector支持多数据源

```python
# 扩展Qlib的BaseCollector以支持API配置管理
class EnhancedBaseCollector(BaseCollector):
    """
    增强的BaseCollector，支持API配置管理
    """

    def __init__(self, save_dir, start=None, end=None, interval="1d",
                 max_workers=1, delay=0, config_file=None):
        # 调用父类初始化
        super().__init__(save_dir, start, end, interval, max_workers, delay)

        # 初始化API管理器
        self.api_manager = UnifiedDataGetter(config_file)

        # 设置数据源偏好（可配置）
        self.preferred_source = getattr(self, 'preferred_source', None)

        # 启用数据质量验证
        self.enable_quality_check = True

    def get_instrument_list(self) -> List[str]:
        """获取股票列表 - 支持多数据源"""
        # 优先使用配置的高质量数据源
        basic_stocks = self.api_manager.get_data(
            data_type='stock_basic',
            use_cache=True
        )

        if not basic_stocks.empty:
            return basic_stocks['symbol'].tolist()

        # 回退到默认实现
        return super().get_instrument_list()

    def get_data(
        self,
        symbol: str,
        interval: str,
        start_datetime: pd.Timestamp,
        end_datetime: pd.Timestamp
    ) -> pd.DataFrame:
        """获取数据 - 使用智能数据源选择"""

        # 转换日期格式
        start_date = start_datetime.strftime('%Y%m%d')
        end_date = end_datetime.strftime('%Y%m%d')

        # 使用统一数据获取接口
        try:
            data = self.api_manager.get_data(
                symbols=[symbol],
                start_date=start_date,
                end_date=end_date,
                frequency=interval,
                data_type='stock',
                prefer_source=self.preferred_source,
                validate_quality=self.enable_quality_check,
                use_cache=True
            )

            # 确保数据格式与原有逻辑兼容
            return self._format_for_qlib(data)

        except Exception as e:
            logger.error(f"Failed to get data for {symbol}: {e}")
            # 回退到原有逻辑
            return super().get_data(symbol, interval, start_datetime, end_datetime)

    def _format_for_qlib(self, data: pd.DataFrame) -> pd.DataFrame:
        """将数据格式化为Qlib标准格式"""
        # 确保包含Qlib需要的字段
        qlib_fields = ['symbol', 'datetime', 'open', 'high', 'low', 'close', 'volume', 'amount']

        # 添加缺失的字段
        for field in qlib_fields:
            if field not in data.columns:
                if field == 'amount' and 'turnover' in data.columns:
                    data['amount'] = data['turnover']
                elif field == 'volume' and 'vol' in data.columns:
                    data['volume'] = data['vol']

        # 确保数据类型正确
        for field in qlib_fields:
            if field in data.columns:
                if field in ['open', 'high', 'low', 'close', 'volume', 'amount']:
                    data[field] = pd.to_numeric(data[field], errors='coerce')

        return data

    def save_instrument(self, symbol: str, df: pd.DataFrame):
        """保存数据到文件 - 支持多数据源标记"""

        # 添加数据源标记
        df['data_source'] = self.api_manager.current_source

        # 使用原有保存逻辑
        return super().save_instrument(symbol, df)
```

## 🎯 实施建议

### 1. 渐进式迁移策略

#### 阶段1: 基础配置集成
- 在现有Qlib基础上添加配置管理
- 实现Tushare和AKShare适配器
- 保持向后兼容性

#### 阶段2: 智能选择机制
- 实现智能数据源选择
- 添加性能监控
- 集成缓存机制

#### 阶段3: 完整质量体系
- 实现多层级质量验证
- 添加异常检测和告警
- 建立成本优化机制

### 2. 配置文件管理

#### 用户配置文件位置
```python
# 推荐的配置文件路径
CONFIG_PATHS = [
    '~/.qlib/api_config.yaml',
    'config/api_config.yaml',
    'qlib_config/api_config.yaml'
]

# 环境变量支持
# export QLIB_API_CONFIG=path/to/config.yaml
# export TUSHARE_TOKEN=your_token
# export QMT_PATH=path/to/qmt
```

### 3. 监控和日志

#### 关键监控指标
```python
MONITORING_METRICS = {
    'data_quality_scores': '数据源质量得分趋势',
    'api_success_rates': 'API调用成功率',
    'cost_efficiency': '积分使用效率',
    'cache_hit_rates': '缓存命中率',
    'switch_frequency': '数据源切换频率'
}
```

## 🎯 核心优势

1. **向后兼容**: 完全兼容现有Qlib数据处理逻辑
2. **智能选择**: 根据需求自动选择最优数据源
3. **成本优化**: 基于积分限制智能控制成本
4. **质量保证**: 多层级数据验证和质量监控
5. **高可用性**: 自动故障切换和缓存机制

这个设计方案既保持了Qlib的现有架构优势，又大大提升了数据获取的智能化和效率，特别适合在有限预算下获得最优的数据质量和服务体验。