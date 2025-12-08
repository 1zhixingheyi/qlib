# ClickHouse备选方案设计

## 🎯 方案概述

作为InfluxDB的备选方案，ClickHouse提供更强的分析查询性能，适合需要复杂策略分析和技术指标计算的场景。

### 适用场景
- 需要复杂的多维度数据分析
- 大批量历史数据回测
- 多表关联查询需求
- 具备较强技术背景的用户

## 📊 ClickHouse vs InfluxDB 对比

| 特性 | ClickHouse | InfluxDB | 说明 |
|------|------------|----------|------|
| **数据模型** | 列式存储 | 时序优化 | ClickHouse更适合分析查询 |
| **查询性能** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ClickHouse在复杂查询方面更优 |
| **写入性能** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 两者都很优秀 |
| **实时性** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | InfluxDB实时性略优 |
| **运维复杂度** | ⭐⭐ | ⭐⭐⭐⭐ | ClickHouse需要更多配置 |
| **资源消耗** | 更高 | 较低 | ClickHouse需要更多内存 |

## 🏗️ ClickHouse架构设计

### 集群架构 (可选)
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   ClickHouse    │    │   ClickHouse    │    │   ClickHouse    │
│   Node 1        │    │   Node 2        │    │   Node 3        │
│   (Primary)     │    │   (Replica)     │    │   (Replica)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Load Balancer │
                    │   (HAProxy)     │
                    └─────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Application   │
                    └─────────────────┘
```

### 单节点架构 (推荐个人使用)
```
┌─────────────────────────────────────────────────────────┐
│                    ClickHouse                           │
│                  (单节点部署)                            │
│                                                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│  │ Tick Data   │  │ Minute Data │  │ Daily Data  │     │
│  │   Table     │  │   Table     │  │   Table     │     │
│  └─────────────┘  └─────────────┘  └─────────────┘     │
│                                                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│  │ Index       │  │ Cache       │  │ Backup      │     │
│  │ System      │  │ Layer       │  │ Storage     │     │
│  └─────────────┘  └─────────────┘  └─────────────┘     │
└─────────────────────────────────────────────────────────┘
```

## 🔧 Podman部署ClickHouse

### 1. 数据目录准备
```bash
# 创建ClickHouse数据目录
mkdir -p /E/Database/clickhouse/data
mkdir -p /E/Database/clickhouse/logs
mkdir -p /E/Database/clickhouse/config
mkdir -p /E/Database/clickhouse/backup

# 设置权限
chmod 755 /E/Database/clickhouse/data
chmod 755 /E/Database/clickhouse/logs
chmod 755 /E/Database/clickhouse/config
chmod 755 /E/Database/clickhouse/backup
```

### 2. 配置文件
```xml
<!-- /E/Database/clickhouse/config/config.xml -->
<?xml version="1.0"?>
<yandex>
    <!-- 日志配置 -->
    <logger>
        <level>information</level>
        <console>true</console>
        <log>/var/log/clickhouse-server/clickhouse-server.log</log>
        <errorlog>/var/log/clickhouse-server/clickhouse-server.err.log</errorlog>
    </logger>

    <!-- HTTP接口 -->
    <http_port>8123</http_port>

    <!-- TCP接口 -->
    <tcp_port>9000</tcp_port>

    <!-- 数据目录 -->
    <path>/var/lib/clickhouse/</path>
    <tmp_path>/var/lib/clickhouse/tmp/</tmp_path>

    <!-- 用户配置 -->
    <users_config>users.xml</users_config>

    <!-- 性能优化 -->
    <max_connections>4096</max_connections>
    <keep_alive_timeout>3</keep_alive_timeout>
    <max_concurrent_queries>100</max_concurrent_queries>

    <!-- 内存管理 -->
    <max_memory_usage>8000000000</max_memory_usage>
    <max_memory_usage_for_user>8000000000</max_memory_usage>

    <!-- 压缩 -->
    <compression>
        <case>
            <min_part_size>1000000000</min_part_size>
            <min_part_size_ratio>0.01</min_part_size>
            <method>lz4</method>
        </case>
    </compression>

    <!-- TTL配置 -->
    <merge_tree>
        <max_suspicious_broken_parts>5</max_suspicious_broken_parts>
    </merge_tree>
</yandex>
```

### 3. 用户配置
```xml
<!-- /E/Database/clickhouse/config/users.xml -->
<?xml version="1.0"?>
<yandex>
    <profiles>
        <default>
            <max_memory_usage>10000000000</max_memory_usage>
            <use_uncompressed_cache>0</use_uncompressed_cache>
            <load_balancing>random</load_balancing>
        </default>

        <readonly>
            <readonly>1</readonly>
        </readonly>
    </profiles>

    <users>
        <default>
            <password></password>
            <networks>
                <ip>::/0</ip>
            </networks>
            <profile>default</profile>
            <quota>default</quota>
            <databases>
                <database>tick_data</database>
                <database>minute_data</database>
                <database>daily_data</database>
            </databases>
        </default>

        <trader>
            <password>trader_password</password>
            <networks>
                <ip>::/0</ip>
            </networks>
            <profile>default</profile>
            <quota>default</quota>
            <databases>
                <database>tick_data</database>
                <database>minute_data</database>
                <database>daily_data</database>
            </databases>
        </trader>
    </users>

    <quotas>
        <default>
            <interval>
                <duration>3600</duration>
                <queries>0</queries>
                <errors>0</errors>
                <result_rows>0</result_rows>
                <read_rows>0</read_rows>
                <execution_time>0</execution_time>
            </interval>
        </default>
    </quotas>
</yandex>
```

### 4. 启动ClickHouse
```bash
# 使用Podman启动ClickHouse
podman run -d \
  --name clickhouse \
  --restart unless-stopped \
  -p 8123:8123 \
  -p 9000:9000 \
  -v /E/Database/clickhouse/data:/var/lib/clickhouse \
  -v /E/Database/clickhouse/logs:/var/log/clickhouse-server \
  -v /E/Database/clickhouse/config:/etc/clickhouse-server \
  -v /E/Database/clickhouse/backup:/backup \
  --ulimit nofile=262144:262144 \
  clickhouse/clickhouse-server:latest

# 验证容器状态
podman ps -a | grep clickhouse

# 检查服务可用性
curl http://localhost:8123/ping
```

## 📊 数据表设计

### Tick数据表
```sql
-- 创建数据库
CREATE DATABASE IF NOT EXISTS tick_data;
CREATE DATABASE IF NOT EXISTS minute_data;
CREATE DATABASE IF NOT EXISTS daily_data;

-- Tick数据表 (高频交易数据)
CREATE TABLE tick_data.stock_tick (
    timestamp DateTime64(3) CODEC(DoubleDelta),
    instrument String CODEC(Delta),
    market String CODEC(Delta),
    price Float64 CODEC(Gorilla),
    volume UInt64 CODEC(Gorilla),
    bid1 Float64 CODEC(Gorilla),
    ask1 Float64 CODEC(Gorilla),
    bid1_volume UInt64 CODEC(Gorilla),
    ask1_volume UInt64 CODEC(Gorilla),
    trade_type Enum8('buy' = 1, 'sell' = 2, 'neutral' = 3) CODEC(Delta)
) ENGINE = MergeTree()
PARTITION BY toYYYYMMDD(timestamp)
ORDER BY (instrument, market, timestamp)
TTL timestamp + INTERVAL 30 DAY
SETTINGS index_granularity = 8192;
```

### 分钟级聚合表
```sql
-- 分钟级数据表 (从Tick数据聚合)
CREATE TABLE minute_data.stock_minute (
    timestamp DateTime CODEC(DoubleDelta),
    instrument String CODEC(Delta),
    market String CODEC(Delta),
    open Float64 CODEC(Gorilla),
    high Float64 CODEC(Gorilla),
    low Float64 CODEC(Gorilla),
    close Float64 CODEC(Gorilla),
    volume UInt64 CODEC(Gorilla),
    trade_count UInt32 CODEC(Delta)
) ENGINE = AggregatingMergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (instrument, market, timestamp)
TTL timestamp + INTERVAL 1 YEAR
SETTINGS index_granularity = 8192;
```

### 技术指标表
```sql
-- 技术指标计算结果表
CREATE TABLE minute_data.technical_indicators (
    timestamp DateTime CODEC(DoubleDelta),
    instrument String CODEC(Delta),
    market String CODEC(Delta),
    ma5 Float64 CODEC(Gorilla),
    ma10 Float64 CODEC(Gorilla),
    ma20 Float64 CODEC(Gorilla),
    rsi Float64 CODEC(Gorilla),
    macd Float64 CODEC(Gorilla),
    bollinger_upper Float64 CODEC(Gorilla),
    bollinger_lower Float64 CODEC(Gorilla)
) ENGINE = ReplacingMergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (instrument, market, timestamp)
TTL timestamp + INTERVAL 6 MONTH
SETTINGS index_granularity = 8192;
```

## 📈 数据写入优化

### 批量写入策略
```python
import clickhouse_connect
from datetime import datetime
import time

class ClickHouseManager:
    def __init__(self):
        self.client = clickhouse_connect.get_client(
            host='localhost',
            port=8123,
            username='trader',
            password='trader_password'
        )

    def create_database_tables(self):
        """创建数据库和表"""
        # 执行上面的SQL语句
        pass

    def batch_insert_ticks(self, tick_data_list):
        """批量插入Tick数据"""
        data = []
        for tick in tick_data_list:
            data.append([
                tick['timestamp'],
                tick['instrument'],
                tick['market'],
                tick['price'],
                tick['volume'],
                tick['bid1'],
                tick['ask1'],
                tick['bid1_volume'],
                tick['ask1_volume'],
                tick['trade_type']
            ])

        self.client.insert(
            'tick_data.stock_tick',
            data,
            column_names=[
                'timestamp', 'instrument', 'market', 'price', 'volume',
                'bid1', 'ask1', 'bid1_volume', 'ask1_volume', 'trade_type'
            ]
        )

    def aggregate_minute_data(self):
        """聚合Tick数据到分钟级"""
        query = """
        INSERT INTO minute_data.stock_minute
        SELECT
            toStartOfMinute(timestamp) as timestamp,
            instrument,
            market,
            any(price) as open,
            max(price) as high,
            min(price) as low,
            any(price) as close,
            sum(volume) as volume,
            count() as trade_count
        FROM tick_data.stock_tick
        WHERE timestamp >= now() - INTERVAL 1 HOUR
        GROUP BY instrument, market, toStartOfMinute(timestamp)
        """

        self.client.command(query)
```

## 🔍 高级查询示例

### 技术指标计算
```sql
-- 5日移动平均线
WITH
ma_data AS (
    SELECT
        instrument,
        timestamp,
        close,
        avg(close) OVER (
            PARTITION BY instrument
            ORDER BY timestamp
            ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
        ) as ma5
    FROM minute_data.stock_minute
    WHERE timestamp >= now() - INTERVAL 30 DAY
)
SELECT * FROM ma_data WHERE instrument = 'SH600000';

-- RSI指标计算
WITH
price_changes AS (
    SELECT
        instrument,
        timestamp,
        close,
        close - lag(close) OVER (PARTITION BY instrument ORDER BY timestamp) as price_change
    FROM minute_data.stock_minute
),
avg_gain AS (
    SELECT
        instrument,
        timestamp,
        avg(CASE WHEN price_change > 0 THEN price_change ELSE 0 END) OVER (
            PARTITION BY instrument
            ORDER BY timestamp
            ROWS BETWEEN 13 PRECEDING AND CURRENT ROW
        ) as avg_gain
    FROM price_changes
),
avg_loss AS (
    SELECT
        instrument,
        timestamp,
        avg(CASE WHEN price_change < 0 THEN ABS(price_change) ELSE 0 END) OVER (
            PARTITION BY instrument
            ORDER BY timestamp
            ROWS BETWEEN 13 PRECEDING AND CURRENT ROW
        ) as avg_loss
    FROM price_changes
)
SELECT
    instrument,
    timestamp,
    100 - (100 / (1 + (avg_gain / avg_loss))) as rsi
FROM avg_gain g
JOIN avg_loss l ON g.instrument = l.instrument AND g.timestamp = l.timestamp;
```

### 复杂策略分析
```sql
-- 策略回测查询
WITH
signal_data AS (
    SELECT
        instrument,
        timestamp,
        close,
        CASE
            WHEN ma5 > ma20 AND lag(ma5) OVER (PARTITION BY instrument ORDER BY timestamp) <= lag(ma20) OVER (PARTITION BY instrument ORDER BY timestamp)
            THEN 1  -- 买入信号
            WHEN ma5 < ma20 AND lag(ma5) OVER (PARTITION BY instrument ORDER BY timestamp) >= lag(ma20) OVER (PARTITION BY instrument ORDER BY timestamp)
            THEN -1  -- 卖出信号
            ELSE 0  -- 持有
        END as signal
    FROM (
        SELECT
            instrument,
            timestamp,
            close,
            avg(close) OVER (PARTITION BY instrument ORDER BY timestamp ROWS BETWEEN 4 PRECEDING AND CURRENT ROW) as ma5,
            avg(close) OVER (PARTITION BY instrument ORDER BY timestamp ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) as ma20
        FROM minute_data.stock_minute
        WHERE timestamp >= '2023-01-01' AND timestamp <= '2023-12-31'
    )
),
portfolio_performance AS (
    SELECT
        instrument,
        sum(CASE WHEN signal = 1 THEN close ELSE 0 END) as total_buy_cost,
        sum(CASE WHEN signal = -1 THEN close ELSE 0 END) as total_sell_revenue,
        count(CASE WHEN signal = 1 THEN 1 END) as buy_count,
        count(CASE WHEN signal = -1 THEN 1 END) as sell_count
    FROM signal_data
    WHERE signal != 0
    GROUP BY instrument
)
SELECT
    instrument,
    total_buy_cost,
    total_sell_revenue,
    total_sell_revenue - total_buy_cost as profit,
    profit / total_buy_cost * 100 as profit_percent,
    buy_count,
    sell_count
FROM portfolio_performance
WHERE total_buy_cost > 0;
```

## 🔧 性能优化配置

### 内存优化
```xml
<!-- 优化内存使用 -->
<max_memory_usage>12000000000</max_memory_usage>
<max_memory_usage_for_user>8000000000</max_memory_usage>
<max_bytes_before_external_group_by>2000000000</max_bytes_before_external_group_by>
<max_bytes_before_external_sort>2000000000</max_bytes_before_external_sort>
```

### 并发优化
```xml
<!-- 并发配置 -->
<max_concurrent_queries>100</max_concurrent_queries>
<max_threads>8</max_threads>
<background_pool_size>16</background_pool_size>
<background_schedule_pool_size>16</background_schedule_pool_size>
```

### 存储优化
```sql
-- 优化表结构
ALTER TABLE tick_data.stock_tick
MODIFY COLUMN price Float64 CODEC(Gorilla);

-- 创建物化视图
CREATE MATERIALIZED VIEW minute_data.stock_minute_mv
TO minute_data.stock_minute
AS SELECT
    toStartOfMinute(timestamp) as timestamp,
    instrument,
    market,
    argMinState(price, timestamp) as open,
    maxState(price) as high,
    minState(price) as low,
    argMaxState(price, timestamp) as close,
    sumState(volume) as volume,
    countState() as trade_count
FROM tick_data.stock_tick
GROUP BY instrument, market, toStartOfMinute(timestamp);
```

## 🛠️ 监控和维护

### 系统监控
```sql
-- 查看系统状态
SELECT * FROM system.metrics WHERE metric LIKE '%Memory%';

-- 查看表大小
SELECT
    database,
    table,
    formatReadableSize(sum(data_compressed_bytes) AS compressed_size),
    formatReadableSize(sum(data_uncompressed_bytes) AS uncompressed_size),
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.parts
WHERE active = 1
GROUP BY database, table
ORDER BY database, table;
```

### 备份策略
```bash
#!/bin/bash
# clickhouse_backup.sh

BACKUP_DIR="/E/Database/clickhouse/backup"
DATE=$(date +%Y%m%d_%H%M%S)

# 创建备份
clickhouse-client --query "BACKUP DATABASE tick_data TO File('/backup/tick_data_$DATE.zip')"
clickhouse-client --query "BACKUP DATABASE minute_data TO File('/backup/minute_data_$DATE.zip')"

# 清理30天前的备份
find $BACKUP_DIR -name "*.zip" -mtime +30 -delete

echo "ClickHouse backup completed: $DATE"
```

## 📋 迁移策略

### 从InfluxDB迁移到ClickHouse
```python
# 数据迁移脚本
def migrate_influxdb_to_clickhouse():
    # 1. 从InfluxDB读取数据
    # 2. 转换数据格式
    # 3. 批量写入ClickHouse
    pass
```

### 混合使用策略
- **实时数据**: InfluxDB处理Tick数据
- **分析查询**: ClickHouse处理复杂分析
- **历史数据**: 两者都保存，根据需求选择

## 💡 决策建议

### 选择ClickHouse的情况
- ✅ 需要复杂的SQL分析查询
- ✅ 大数据量的批量处理
- ✅ 多维度数据关联分析
- ✅ 有足够的硬件资源
- ✅ 具备较强的技术背景

### 继续使用InfluxDB的情况
- ✅ 主要是简单的时序数据存储
- ✅ 实时性要求极高
- ✅ 资源有限，需要轻量级方案
- ✅ 运维能力有限
- ✅ 主要使用内置函数

ClickHouse作为备选方案，为您的数据管理架构提供了更强的分析能力和扩展性，特别是在处理复杂策略分析方面具有明显优势。