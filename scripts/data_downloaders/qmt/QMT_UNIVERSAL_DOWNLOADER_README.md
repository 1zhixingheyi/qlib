# QMT全能数据下载系统

基于QMT（迅投MiniQMT）接口的全功能数据下载解决方案，满足量化投资数据的全面需求。

## 🎯 核心特性

### 数据下载范围
- **tick数据**：下载1年历史逐笔成交数据
- **1分钟数据**：下载3年历史分钟K线数据
- **5分钟数据**：下载3年历史5分钟K线数据
- **其他频率**：15分钟、30分钟、1小时、日线等全部历史数据

### 系统功能
- ✅ **多频率并发下载**：支持同时下载多种频率数据
- ✅ **智能断点续传**：支持中断后继续下载
- ✅ **数据质量验证**：自动验证价格逻辑和数据完整性
- ✅ **进度监控报告**：实时显示下载进度和统计信息
- ✅ **批量处理优化**：智能分批处理，避免内存溢出
- ✅ **错误重试机制**：自动重试失败的下载任务
- ✅ **灵活存储格式**：支持CSV、Parquet、HDF5等格式

## 📁 文件结构

```
scripts/data_downloaders/
├── qmt_universal_downloader.py      # 核心下载器
├── run_qmt_universal.py              # 快速启动脚本
└── QMT_UNIVERSAL_DOWNLOADER_README.md  # 本文档
```

## 🚀 快速开始

### 1. 基础环境准备
```bash
# 安装QMT Python SDK
pip install xtquant

# 安装依赖包
pip install pandas numpy tqdm
```

### 2. 快速启动
```bash
# 进入下载器目录
cd scripts/data_downloaders

# 一键下载全部数据
python run_qmt_universal.py all

# 只下载高频数据（tick、1m、5m）
python run_qmt_universal.py high-freq

# 只下载低频数据（15m、30m、1h、1d）
python run_qmt_universal.py low-freq

# 测试下载（限制100只股票）
python run_qmt_universal.py test

# 交互模式配置
python run_qmt_universal.py interactive
```

### 3. 高级用法
```bash
# 直接使用核心下载器
python qmt_universal_downloader.py run-full

# 自定义参数下载
python qmt_universal_downloader.py run-full \
    --frequencies tick 1m 5m \
    --limit 100 \
    --max-workers 8 \
    --output-dir my_data

# 跳过数据验证以加快速度
python qmt_universal_downloader.py run-full --no-validate

# 不显示进度条
python qmt_universal_downloader.py run-full --no-progress
```

## 📊 配置选项

### 时间范围配置
- `--tick-years 1`：tick数据下载年数（默认：1年）
- `--minute-years 3`：分钟数据下载年数（默认：3年）
- `--five-minute-years 3`：5分钟数据下载年数（默认：3年）

### 并发控制配置
- `--max-workers 4`：最大并发线程数（默认：4）
- `--batch-size 50`：批处理大小（默认：50）
- `--delay 0.2`：请求间隔秒数（默认：0.2秒）

### 数据控制选项
- `--frequencies`：指定下载数据频率
- `--limit`：限制下载数量（测试用）
- `--symbols`：指定股票代码列表

### 功能开关
- `--no-validate`：跳过数据质量验证
- `--no-progress`：不显示进度条
- `--output-dir`：自定义输出目录
- `--log-level`：日志级别（DEBUG/INFO/WARNING/ERROR）

## 📈 使用场景示例

### 场景1：完整数据采集
```bash
# 下载全部频率的全部历史数据
python run_qmt_universal.py all
```

### 场景2：高频策略数据
```bash
# 只获取高频数据用于短线策略
python run_qmt_universal.py high-freq
```

### 场景3：中长期策略数据
```bash
# 获取低频数据用于中长期策略
python run_qmt_universal.py low-freq
```

### 场景4：指定股票数据
```bash
# 下载特定股票的全频率数据
python qmt_universal_downloader.py run-full \
    --symbols 000001.SZ 600036.SH 600519.SH
```

### 场景5：测试和验证
```bash
# 小规模测试下载
python run_qmt_universal.py test
```

## 📋 输出结果

### 数据目录结构
```
qmt_universal_data/
├── tick/          # tick级数据
│   ├── 000001_SZ.csv
│   ├── 000002_SZ.csv
│   └── ...
├── 1m/            # 1分钟数据
│   ├── 000001_SZ.csv
│   └── ...
├── 5m/            # 5分钟数据
├── 15m/           # 15分钟数据
├── 30m/           # 30分钟数据
├── 1h/            # 1小时数据
└── 1d/            # 日线数据
```

### 下载报告
每次下载完成后，系统会生成详细的下载报告：
- `download_report_YYYYMMDD_HHMMSS.json`
- 包含配置信息、统计数据、成功率等

### 日志文件
- `logs/qmt_universal_YYYYMMDD_HHMMSS.log`
- 记录详细的下载过程和错误信息

## ⚙️ 高级配置

### 配置文件方式
创建 `qmt_download_config.json`：
```json
{
  "tick_years": 1,
  "minute_years": 3,
  "five_minute_years": 3,
  "max_workers": 4,
  "batch_size": 50,
  "delay_between_requests": 0.2,
  "validate_data": true,
  "retry_failed": true,
  "max_retries": 3,
  "output_dir": "qmt_universal_data",
  "save_format": "csv",
  "compress_data": true,
  "enable_progress": true,
  "save_progress": true,
  "log_level": "INFO"
}
```

使用配置文件：
```bash
python qmt_universal_downloader.py run-full --config qmt_download_config.json
```

## 🔧 技术特性

### 数据质量保证
- **价格逻辑验证**：检查high ≥ low、open/close在high-low范围内
- **成交量检查**：识别异常的零成交量记录
- **数据完整性**：确保必要字段存在且格式正确

### 性能优化
- **智能批处理**：自动分批处理股票，避免内存溢出
- **并发下载**：多线程并发提高下载效率
- **请求限流**：控制请求频率，避免被限制
- **增量更新**：支持断点续传，避免重复下载

### 错误处理
- **自动重试**：网络异常时自动重试
- **指数退避**：重试间隔递增，避免频繁请求
- **优雅退出**：支持Ctrl+C安全中断
- **详细日志**：记录所有错误和警告信息

## 🐛 故障排除

### 常见问题

#### QMT连接失败
```
❌ QMT连接失败，错误码: -1
```
**解决方案**：
1. 确保QMT客户端已启动
2. 确保QMT客户端已完成登录
3. 检查网络连接

#### 数据为空
```
⚠️ 000001.SZ: 无数据
```
**解决方案**：
1. 检查股票代码格式是否正确（如：000001.SZ）
2. 确认QMT账户有相应数据权限
3. 检查时间范围是否合理

#### 内存不足
```
MemoryError: Unable to allocate array
```
**解决方案**：
1. 减少批处理大小：`--batch-size 20`
2. 减少并发数：`--max-workers 2`
3. 分批次下载股票

### 调试模式
启用详细日志：
```bash
python qmt_universal_downloader.py run-full --log-level DEBUG
```

## 📞 技术支持

### 依赖要求
- Python 3.7+
- xtquant库（QMT官方Python SDK）
- pandas、numpy、tqdm

### 系统要求
- 内存：建议8GB以上
- 磁盘：根据数据量，建议预留足够空间
- 网络：稳定的网络连接

### 更新日志
- v1.0.0：初始版本发布
  - 支持全频率数据下载
  - 实现并发下载和断点续传
  - 添加数据质量验证
  - 提供丰富的配置选项

## 📄 许可证

本系统遵循项目的开源许可证。使用时请确保遵守相关法律法规和QMT的使用条款。

---

**🎉 享受高效的数据下载体验！**