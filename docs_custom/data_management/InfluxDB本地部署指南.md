# InfluxDB本地部署指南（Podman版）

## 🎯 部署概述

基于您的需求分析，选择InfluxDB本地部署方案，使用Podman容器化技术，支持Tick数据的高性能存储和查询。

### 部署目标
- ✅ 完全本地化部署，无网络依赖
- ✅ 支持Tick数据实时存储
- ✅ 毫秒级查询响应
- ✅ 成本可控，运维简化
- ✅ 使用Podman容器技术

## 🔧 环境准备

### 硬件要求
| 组件 | 最低要求 | 推荐配置 | 说明 |
|------|----------|----------|------|
| CPU | 4核心 | 8核心 | Tick数据处理需要CPU资源 |
| 内存 | 8GB | 16GB | 缓存和查询性能优化 |
| 存储 | 500GB SSD | 1TB SSD | Tick数据写入速度要求 |
| 网络 | 本地网络 | 本地网络 | 无外网依赖 |

### 软件要求
```bash
# 1. Podman安装
# Windows (通过WSL2)
sudo apt update
sudo apt install podman

# 2. 验证安装
podman --version
podman info
```

## 🚀 Podman部署步骤

### 1. 创建数据目录
```bash
# 创建InfluxDB数据存储目录
mkdir -p /E/Database/influxdb/data
mkdir -p /E/Database/influxdb/config
mkdir -p /E/Database/influxdb/backup

# 设置权限
chmod 755 /E/Database/influxdb/data
chmod 755 /E/Database/influxdb/config
chmod 755 /E/Database/influxdb/backup
```

### 2. InfluxDB配置文件
```bash
# 创建配置文件
cat > /E/Database/influxdb/config/influxdb.conf << 'EOF'
[meta]
  dir = "/var/lib/influxdb/meta"

[data]
  dir = "/var/lib/influxdb/data"
  wal-dir = "/var/lib/influxdb/wal"

  # Tick数据优化配置
  cache-max-memory-size = "1g"
  cache-snapshot-memory-size = "25m"
  cache-snapshot-write-cold-duration = "10m"

  # 压缩配置
  max-series-per-database = 0
  max-values-per-tag = 0

[coordinator]
  write-timeout = "30s"
  max-concurrent-queries = 0
  query-timeout = "0s"
  log-queries-after = "0s"
  max-select-point = 0
  max-select-series = 0
  max-select-buckets = 0

[retention]
  enabled = true
  check-interval = "30m"

[http]
  enabled = true
  bind-address = ":8086"
  auth-enabled = false
  log-enabled = true
  write-tracing = false
  pprof-enabled = false
  https-enabled = false

[logging]
  format = "auto"
  level = "info"
  suppress-logo = false
EOF
```

### 3. 启动InfluxDB容器
```bash
# 使用Podman启动InfluxDB
podman run -d \
  --name influxdb \
  --restart unless-stopped \
  -p 8086:8086 \
  -v /E/Database/influxdb/data:/var/lib/influxdb \
  -v /E/Database/influxdb/config/influxdb.conf:/etc/influxdb/influxdb.conf:ro \
  -v /E/Database/influxdb/backup:/backup \
  influxdb:2.7-alpine

# 验证容器状态
podman ps -a | grep influxdb
```

### 4. 初始化数据库
```bash
# 进入容器初始化
podman exec -it influxdb influx

# 创建数据库
CREATE DATABASE tick_data;
CREATE DATABASE minute_data;
CREATE DATABASE daily_data;

# 创建用户 (可选)
CREATE USER trader WITH PASSWORD 'your_password' WITH ALL PRIVILEGES;

# 退出
exit
```

## 📊 Tick数据模型设计

### 数据结构
```sql
-- Tick数据表结构
measurement: stock_tick
tags:
  - instrument: 股票代码 (如: SH600000)
  - market: 市场类型 (如: SH, SZ)
fields:
  - price: 成交价格
  - volume: 成交量
  - bid1: 买一价
  - ask1: 卖一价
  - bid1_volume: 买一量
  - ask1_volume: 卖一量
time: 时间戳 (纳秒级)

-- 示例数据点
stock_tick,instrument=SH600000,market=SH price=12.34,volume=1000,bid1=12.33,ask1=12.35 1609459200000000000
```

### 数据保留策略
```sql
-- 创建保留策略 (优化存储)
CREATE RETENTION POLICY "tick_30d" ON "tick_data" DURATION 30d REPLICATION 1 DEFAULT;
CREATE RETENTION POLICY "minute_1y" ON "minute_data" DURATION 365d REPLICATION 1 DEFAULT;
CREATE RETENTION POLICY "daily_10y" ON "daily_data" DURATION 3650d REPLICATION 1 DEFAULT;

-- 连续查询自动聚合 (可选)
CREATE CONTINUOUS QUERY "cq_minute_1m" ON "tick_data"
BEGIN
  SELECT mean(price) AS close, sum(volume) AS total_volume
  INTO "minute_data"."1m".stock_tick
  FROM "tick_data"."autogen".stock_tick
  GROUP BY time(1m), instrument, market
END;
```

## 🔌 数据接入配置

### Python客户端配置
```python
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
import pandas as pd

class InfluxDBManager:
    def __init__(self):
        self.url = "http://localhost:8086"
        self.token = "your_token"  # 如果启用了认证
        self.org = "your_org"
        self.client = InfluxDBClient(url=self.url, token=self.token, org=self.org)
        self.write_api = self.client.write_api(write_options=SYNCHRONOUS)
        self.query_api = self.client.query_api()

    def write_tick_data(self, instrument, market, price, volume, timestamp):
        """写入Tick数据"""
        point = Point("stock_tick") \
            .tag("instrument", instrument) \
            .tag("market", market) \
            .field("price", price) \
            .field("volume", volume) \
            .time(timestamp)

        self.write_api.write(bucket="tick_data", record=point)

    def query_recent_data(self, instrument, minutes=5):
        """查询最近几分钟的数据"""
        query = f'''
        from(bucket: "tick_data")
        |> range(start: -{minutes}m)
        |> filter(fn: (r) => r._measurement == "stock_tick")
        |> filter(fn: (r) => r.instrument == "{instrument}")
        |> sort(columns: ["_time"])
        '''
        result = self.query_api.query(query)
        return result
```

### 数据写入优化
```python
# 批量写入优化
def write_batch_ticks(self, tick_data_list):
    """批量写入Tick数据，提高性能"""
    points = []
    for tick in tick_data_list:
        point = Point("stock_tick") \
            .tag("instrument", tick['instrument']) \
            .tag("market", tick['market']) \
            .field("price", tick['price']) \
            .field("volume", tick['volume']) \
            .field("bid1", tick['bid1']) \
            .field("ask1", tick['ask1']) \
            .time(tick['timestamp'])
        points.append(point)

    # 批量写入
    self.write_api.write(bucket="tick_data", record=points)
```

## 📈 性能监控

### 容器监控
```bash
# 查看容器资源使用
podman stats influxdb

# 查看容器日志
podman logs -f influxdb

# 查看InfluxDB内部指标
curl http://localhost:8086/metrics
```

### 数据库监控
```sql
-- 查看数据库状态
SHOW STATS FOR 'httpd'
SHOW STATS FOR 'write'
SHOW STATS FOR 'query'

-- 查看数据量和大小
SHOW SERIES CARDINALITY ON "tick_data"
SHOW MEASUREMENT CARDINALITY ON "tick_data"
SHOW FIELD KEY CARDINALITY ON "tick_data"
```

## 🔒 备份和恢复

### 自动备份脚本
```bash
#!/bin/bash
# backup_influxdb.sh

BACKUP_DIR="/E/Database/influxdb/backup"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/influxdb_backup_$DATE.tar.gz"

# 创建备份
podman exec influxdb influxd backup -portable -database tick_data /backup/temp_$DATE

# 压缩备份文件
cd /E/Database/influxdb/backup
tar -czf $BACKUP_FILE temp_$DATE/
rm -rf temp_$DATE

# 清理7天前的备份
find $BACKUP_DIR -name "influxdb_backup_*.tar.gz" -mtime +7 -delete

echo "Backup completed: $BACKUP_FILE"
```

### 恢复数据
```bash
# 恢复数据库
podman exec influxdb influxd restore -portable /backup/influxdb_backup_20231201_120000.tar.gz

# 设置定时备份 (可选)
echo "0 2 * * * /path/to/backup_influxdb.sh" | crontab -
```

## 🛠️ 故障排除

### 常见问题及解决方案

#### 1. 容器启动失败
```bash
# 查看详细错误日志
podman logs influxdb

# 检查配置文件语法
podman run --rm -v /E/Database/influxdb/config/influxdb.conf:/etc/influxdb/influxdb.conf:ro \
  influxdb:2.7-alpine influxd -config /etc/influxdb/influxdb.conf -debug
```

#### 2. 数据写入慢
```sql
-- 检查写入延迟
SHOW STATS FOR 'write'

-- 优化配置
-- 调整 cache-max-memory-size
-- 调整 write-timeout
-- 检查磁盘I/O性能
```

#### 3. 查询性能差
```sql
-- 检查查询统计
SHOW STATS FOR 'query'

-- 优化查询
-- 添加适当的索引
-- 限制时间范围
-- 使用连续查询预聚合
```

#### 4. 磁盘空间不足
```bash
# 检查磁盘使用
podman exec influxdb du -sh /var/lib/influxdb

# 清理过期数据
influx -execute "DROP SERIES FROM /.*/ WHERE time < now() - 30d"

# 压缩数据库
podman exec influxdb influxd compact
```

## 📝 维护清单

### 日常检查 (每日)
- [ ] 检查容器运行状态
- [ ] 监控磁盘空间使用
- [ ] 查看关键性能指标
- [ ] 检查数据写入正常性

### 定期维护 (每周)
- [ ] 执行数据备份
- [ ] 清理过期日志文件
- [ ] 分析性能趋势
- [ ] 更新安全配置

### 月度检查 (每月)
- [ ] 全面系统性能评估
- [ ] 数据保留策略调整
- [ ] 灾难恢复测试
- [ ] 版本更新评估

## 🚀 与现有系统集成

### 与Qlib集成
```python
# 创建统一数据访问接口
class UnifiedDataManager:
    def __init__(self):
        self.qlib_client = None  # Qlib客户端
        self.influxdb_client = InfluxDBManager()

    def get_daily_data(self, instruments, start_date, end_date):
        """从Qlib获取日频数据"""
        return self.qlib_client.features(
            instruments=instruments,
            fields=["$close", "$volume"],
            start_time=start_date,
            end_time=end_date
        )

    def get_tick_data(self, instrument, start_time, end_time):
        """从InfluxDB获取Tick数据"""
        return self.influxdb_client.query_tick_data(instrument, start_time, end_time)
```

这个部署指南为您提供了完整的InfluxDB本地部署方案，专门针对A股Tick数据存储优化，使用Podman容器技术确保部署简单且易于维护。