# QMT集成脚本目录

## 📋 概述

本目录包含所有QMT（迅投MiniQMT）与qlib集成的自定义脚本，包括数据下载、配置管理、测试验证等功能。

## 🗂️ 目录结构

```
scripts_custom/
├── qmt_config_setup.py          # QMT配置设置脚本
├── qmt_data_downloader.py         # 完整数据下载器
├── qlib_compatible_downloader.py  # qlib兼容数据下载器
├── fixed_downloader.py            # 修复版数据下载器
├── quick_download.py              # 快速数据下载器
├── data_format_validator.py       # 数据格式验证器
├── download_config.json           # 下载配置文件
├── qlib_download_config.json      # qlib下载配置
├── QMT数据下载使用指南.md          # 详细使用指南
├── QMT数据下载完整指南.md         # 完整配置指南
├── simple_qlib_test.py            # 简单qlib测试
├── test_qlib_basic.py             # qlib基础功能测试
├── working_qlib_test.py           # qlib工作流测试
└── README.md                      # 本文件
```

## 🚀 核心功能

### 1. 数据下载器

#### qlib_compatible_downloader.py (推荐)
- ✅ **qlib标准格式**: 完全兼容qlib项目数据格式
- ✅ **标准时间范围**: 按照指定时间范围下载
- ✅ **多周期支持**: tick、1m、5m、1d数据
- ✅ **智能批处理**: 分批下载，避免超时

```bash
# 下载沪深300日线数据
python qlib_compatible_downloader.py --market csi300 --period 1d

# 下载所有周期数据
python qlib_compatible_downloader.py --market csi300 --period all
```

#### quick_download.py (快速测试)
- ✅ **快速测试**: 小规模数据下载测试
- ✅ **简单配置**: 最少的参数设置
- ✅ **即时反馈**: 实时显示下载进度

```bash
# 快速测试下载
python quick_download.py --stocks 10 --periods 1d
```

#### qmt_data_downloader.py (完整功能)
- ✅ **高级配置**: 完整的配置选项
- ✅ **增量更新**: 支持增量数据更新
- ✅ **数据验证**: 自动数据质量检查

### 2. 数据验证

#### data_format_validator.py
- ✅ **格式验证**: 验证数据是否符合qlib标准
- ✅ **结构检查**: 验证目录结构完整性
- ✅ **示例生成**: 生成标准格式示例

```bash
# 验证数据格式
python data_format_validator.py

# 生成格式示例
python data_format_validator.py --generate-examples
```

### 3. 配置管理

#### download_config.json
```json
{
  "download_periods": ["1d", "1m", "5m"],
  "stock_lists": ["沪深A股", "上证A股", "深证A股"],
  "start_date": "20200101",
  "end_date": "20241231",
  "batch_size": 50,
  "enable_incremental": true
}
```

#### qlib_download_config.json
```json
{
  "download_time_ranges": {
    "tick": {
      "start_date": "20240601",
      "end_date": "20241209",
      "description": "Tick数据（最近6个月）"
    },
    "1m": {
      "start_date": "20211209",
      "end_date": "20241209",
      "description": "1分钟数据（最近3年）"
    },
    "5m": {
      "start_date": "20211209",
      "end_date": "20241209",
      "description": "5分钟数据（最近3年）"
    },
    "1d": {
      "start_date": "20190101",
      "end_date": "20241209",
      "description": "日线数据（2019年后）"
    }
  }
}
```

## 📊 数据下载时间范围

| 数据类型 | 时间范围 | 说明 | 存储估算（沪深300） |
|---------|---------|------|-----------------------|
| **Tick数据** | 最近6个月 | 高精度分笔数据 | ~500GB/年 |
| **1分钟数据** | 最近3年 | 分钟级K线数据 | ~10GB/年 |
| **5分钟数据** | 最近3年 | 5分钟K线数据 | ~2GB/年 |
| **日线数据** | 2019年1月后 | 日K线数据 | ~50MB/年 |

## 🔧 使用指南

### 快速开始

1. **环境准备**
   ```bash
   # 确保QMT客户端已启动
   # 检查xtquant模块
   python -c "from xtquant import xtdata; print('QMT模块可用')"
   ```

2. **基础下载**
   ```bash
   # 下载沪深300日线数据
   python qlib_compatible_downloader.py --market csi300 --period 1d

   # 验证数据格式
   python data_format_validator.py
   ```

3. **完整下载**
   ```bash
   # 下载所有周期数据
   python qlib_compatible_downloader.py --market csi300 --period all

   # 查看下载报告
   cat qlib_data/download_report.json
   ```

### 高级用法

#### 自定义股票池
```bash
# 下载中证500
python qlib_compatible_downloader.py --market csi500 --period 1d

# 下载全部A股
python qlib_compatible_downloader.py --market all --period 1d --stocks 100
```

#### 分批下载
```bash
# 先下载日线数据
python qlib_compatible_downloader.py --market csi300 --period 1d

# 再下载分钟数据
python qlib_compatible_downloader.py --market csi300 --period 1m
```

## 📋 数据格式标准

### qlib标准CSV格式

#### 日线数据
```csv
datetime,open,high,low,close,volume,instrument
2024-01-01,10.0,10.5,9.8,10.5,1000000,000001.SZ
2024-01-02,10.5,10.8,10.2,10.8,1200000,000001.SZ
```

#### 分钟数据
```csv
datetime,open,high,low,close,volume,instrument
2024-01-01 09:30:00,10.0,10.2,9.9,10.1,50000,000001.SZ
2024-01-01 09:31:00,10.1,10.3,10.0,10.2,60000,000001.SZ
```

#### Tick数据
```csv
datetime,price,volume,amount,instrument
2024-01-01 09:30:00,10.01,100,1001.0,000001.SZ
2024-01-01 09:30:01,10.02,200,2004.0,000001.SZ
```

## 🗂️ 目录结构（qlib标准）

```
qlib_data/
├── instruments/                 # 股票列表
│   └── all_stocks.json        # 所有股票信息
├── calendars/                  # 交易日历
│   └── day.txt               # 交易日列表
├── features/                   # 特征数据
│   ├── daily/                 # 日线数据
│   ├── 1min/                 # 1分钟数据
│   ├── 5min/                 # 5分钟数据
│   └── tick/                 # tick数据
└── format_examples/           # 格式示例
    ├── daily_example.csv
    ├── minute_example.csv
    └── tick_example.csv
```

## 📊 脚本功能对比

| 脚本名称 | 主要功能 | 适用场景 | 复杂度 |
|---------|---------|---------|--------|
| `qlib_compatible_downloader.py` | qlib标准格式下载 | 生产环境 | 高 |
| `quick_download.py` | 快速测试下载 | 开发测试 | 低 |
| `qmt_data_downloader.py` | 完整功能下载 | 高级用户 | 高 |
| `fixed_downloader.py` | 修复格式兼容 | 问题修复 | 中 |
| `data_format_validator.py` | 数据格式验证 | 质量检查 | 中 |

## ⚙️ 配置选项

### 通用参数
- `--market`: 股票池选择 (csi300/csi500/all)
- `--period`: 数据周期 (tick/1m/5m/1d/all)
- `--stocks`: 股票数量限制
- `--data-dir`: 数据存储目录

### 股票池说明
- **csi300**: 沪深300成分股 (~300只)
- **csi500**: 中证500成分股 (~500只)
- **all**: 全部A股 (~5000只)

## 🔍 故障排除

### 常见问题及解决方案

#### 1. QMT连接问题
```bash
# 检查QMT状态
python -c "
from xtquant import xtdata
result = xtdata.connect()
print(f'连接状态: {result}')
"
```

#### 2. 数据为空
```bash
# 检查股票列表
python -c "
from xtquant import xtdata
stocks = xtdata.get_stock_list_in_sector('沪深300')
print(f'股票数量: {len(stocks) if stocks else 0}')
"
```

#### 3. 格式不兼容
```bash
# 验证数据格式
python data_format_validator.py

# 查看标准示例
cat qlib_data/format_examples/daily_example.csv
```

#### 4. 下载速度慢
- 减少股票数量：`--stocks 10`
- 使用快速下载器：`quick_download.py`
- 增加下载间隔时间

## 📈 性能建议

### 存储优化
- 使用SSD存储提高I/O性能
- 预留足够的磁盘空间
- 定期清理过期数据

### 网络优化
- 在网络较好的时间下载
- 避免高峰期下载
- 使用稳定的网络连接

### 批次优化
- 合理设置批次大小（建议20-50）
- 适当的延迟避免请求过频
- 分时段下载大量数据

## 📞 技术支持

### 日志文件
下载过程中会生成详细日志：
- `qlib_data/download_log_*.log`
- `qlib_data/validation_report.json`

### 错误处理
- 自动重试机制（默认3次）
- 详细的错误信息记录
- 断点续传支持

### 联系支持
如遇到问题，请提供：
1. 错误日志文件
2. 使用的命令和参数
3. QMT客户端版本
4. 系统环境信息

---

## 🎉 开始使用

### 立即开始
```bash
# 进入脚本目录
cd scripts_custom

# 下载沪深300日线数据
python qlib_compatible_downloader.py --market csi300 --period 1d
```

### 查看更多选项
```bash
# 查看命令行帮助
python qlib_compatible_downloader.py --help
python quick_download.py --help
python data_format_validator.py --help
```

**祝您使用愉快！** 🚀

---

## 📝 更新日志

### 2024-12-09
- ✅ 创建qlib兼容数据下载器
- ✅ 配置标准时间范围
- ✅ 实现数据格式验证
- ✅ 添加完整使用指南
- ✅ 目录重命名为scripts_custom

### 测试脚本
- **simple_qlib_test.py** - qlib基础功能测试脚本
- **test_qlib_basic.py** - qlib基本操作测试
- **working_qlib_test.py** - qlib工作流程测试

### 配置工具
- **qmt_config_setup.py** - QMT配置设置和测试工具

## 🔧 QMT配置设置

### 快速设置

运行QMT配置工具：

```bash
cd scripts_custom
python qmt_config_setup.py
```

选择选项2，将自动设置您提供的QMT参数：
- QMT安装路径: `D:\国金QMT交易端模拟`
- QMT可执行文件: `D:\国金QMT交易端模拟\bin.x64\XtMiniQmt.exe`
- 交易账号: `40232221`
- 登录密码: `259800`

### 手动配置

配置文件位置: `examples/qmt/config.yaml`

已配置的参数：
```yaml
qmt:
  qmt_path: "D:\国金QMT交易端模拟"
  qmt_exe_path: "D:\国金QMT交易端模拟\bin.x64\XtMiniQmt.exe"
  session_id: 0
  account:
    account_id: "40232221"
    password: "259800"
```

## 🚀 使用QMT集成

### 1. 测试配置

```bash
python scripts_custom/qmt_config_setup.py
# 选择选项3测试配置
```

### 2. 运行示例策略

```bash
cd examples/qmt
python simple_strategy.py
```

### 3. 运行高频策略

```bash
cd examples/qmt
python high_frequency_example.py
```

## ⚠️ 注意事项

### QMT环境要求

1. **QMT客户端安装**：
   - 确保QMT已安装在指定路径
   - 客户端可以正常登录

2. **Python环境**：
   - 需要安装QMT的Python API (xtquant)
   - 将QMT的Python库路径添加到系统环境变量

3. **网络连接**：
   - 确保网络连接正常
   - 防火墙允许QMT连接

### 使用安全

1. **测试环境**：
   - 建议先在模拟环境测试
   - 确认策略稳定后再使用实盘

2. **风险管理**：
   - 设置合理的资金限制
   - 启用内置风险控制功能

3. **监控运行**：
   - 定期检查日志文件
   - 监控交易执行情况

## 📝 脚本开发规范

### 命名规范
- 使用下划线分隔的Python命名规范
- 测试脚本以test_开头
- 配置脚本以config_开头

### 文件结构
每个脚本应包含：
1. 清晰的文档字符串
2. 必要的导入语句
3. 配置和初始化
4. 主要功能实现
5. 错误处理和日志

## 📞 技术支持

如有问题，请参考：
1. QMT官方文档
2. qlib项目文档
3. GitHub Issues
4. 项目README: `docs_自定义/README.md`

---

**最后更新**: 2024年12月
**维护者**: Claude Code Assistant