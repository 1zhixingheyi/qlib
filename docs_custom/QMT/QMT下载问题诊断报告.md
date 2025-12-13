# QMT数据下载问题诊断报告

## 🚨 问题概述

**根本问题**: QMT 250516.1.1版本API变更导致数据下载失败

## 🔍 详细分析

### 1. QMT版本和API变更
- **当前版本**: xtquant 250516.1.1（2025年最新版）
- **问题**: API接口发生重大变更，原有的`get_market_data`方法可能已弃用
- **证据**: 连接成功，但数据获取返回None

### 2. API方法测试结果

| API方法 | 状态 | 说明 |
|---------|------|------|
| `get_market_data()` | ❌ 失败 | 返回None，可能已弃用 |
| `get_market_data_ex()` | ✅ 可用 | 但需要先下载历史数据 |
| `get_local_data()` | ✅ 可用 | 同样需要先下载历史数据 |
| `download_history_data()` | ❌ 参数不匹配 | API签名已变更 |

### 3. 问题根因

**1. QMT版本不兼容**
```
错误信息: download_history_data(): incompatible function arguments
```
说明QMT 250516.1.1版本的API签名与旧版本不同

**2. 缺少历史数据缓存**
```
数据形状: (0, 5)  # 空数据
```
QMT需要先下载历史数据到本地缓存，然后才能读取

**3. 依赖环境问题**
项目缺少QMT相关的依赖配置

## 🔧 解决方案

### 方案1: 降级到兼容版本（推荐）
```bash
# 卸载当前版本
pip uninstall xtquant

# 安装兼容版本（需要从QMT官方获取）
pip install xtquant==<兼容版本号>
```

### 方案2: 更新API调用方式
基于QMT 250516.1.1版本，需要更新数据获取方法：

```python
# 新的API调用方式（需要确认正确参数）
def download_historical_data_qmt_2025(stock_list, period, start_time, end_time):
    try:
        # 方法1: 尝试新的download_history_data API
        for stock in stock_list:
            result = xtdata.download_history_data(
                stock, period, start_time, end_time
            )
            print(f"{stock} 下载结果: {result}")

        # 然后使用get_market_data_ex获取数据
        data = xtdata.get_market_data_ex(
            ['close', 'open', 'high', 'low', 'volume'],
            stock_list
        )
        return data

    except Exception as e:
        print(f"新API失败: {e}")
        return None
```

### 方案3: 使用QMT内置Python环境
QMT提供内置的Python环境，可能更稳定：

```python
# 在QMT客户端内运行
from xtquant import xtdata
import time

# 使用QMT内置的方法
def get_data_in_qmt():
    # 下载历史数据
    xtdata.download_history_data('000001.SZ', '1d', '20241201', '20241208')
    time.sleep(5)  # 等待下载完成

    # 获取数据
    data = xtdata.get_market_data_ex(['close'], ['000001.SZ'])
    return data
```

## 📋 项目依赖分析

### 当前依赖状态
- ✅ **基础依赖**: numpy, pandas, scipy等已安装
- ❌ **QMT特定依赖**: 缺少xtquant兼容版本
- ❌ **数据收集依赖**: 缺少QMT数据收集器配置

### 建议的依赖配置
创建 `scripts_custom/qmt_requirements.txt`:

```txt
# QMT依赖
xtquant>=2.0.0,<3.0.0
# 或者指定兼容版本
# xtquant==<兼容版本号>

# 数据处理
pandas>=1.3.0
numpy>=1.20.0
scipy>=1.7.0

# 工具库
tqdm>=4.60.0
loguru>=0.5.0
```

## 🚀 立即可行的解决方案

### 1. 使用QMT客户端内置功能
```bash
# 1. 在QMT客户端中运行Python脚本
# 2. 使用QMT提供的数据下载界面
# 3. 手动下载历史数据到本地
```

### 2. 修复下载器代码
更新 `qlib_compatible_downloader.py` 中的数据获取方法：

```python
def download_market_data_fixed(self, stocks, period, start_date, end_date):
    """适配QMT 250516.1.1版本的数据下载"""
    try:
        # 步骤1: 下载历史数据（新API）
        for stock in stocks:
            print(f"正在下载 {stock} 历史数据...")
            # 使用新的API签名
            xtdata.download_history_data(
                stock,  # 单个股票代码（字符串）
                period,
                start_time,
                end_time
            )
            time.sleep(0.1)  # 避免请求过频

        # 步骤2: 等待下载完成
        time.sleep(2)

        # 步骤3: 获取数据
        data = xtdata.get_market_data_ex(
            ['close', 'open', 'high', 'low', 'volume'],
            stocks,
            period=period,
            start_time=start_time,
            end_time=end_time
        )

        return data

    except Exception as e:
        logger.error(f"下载失败: {e}")
        return {}
```

### 3. 使用替代数据源
在QMT问题解决前，可以使用：
- Yahoo Finance数据
- Tushare数据
- 其他A股数据提供商

## 📊 建议的修复优先级

### 高优先级（立即执行）
1. **确认QMT版本兼容性**: 联系QMT官方确认正确的API使用方式
2. **测试新版API**: 在QMT客户端内测试新的数据下载方法
3. **更新下载器**: 修复API调用以适配新版本

### 中优先级（本周内）
1. **创建依赖文件**: 添加QMT相关依赖配置
2. **添加错误处理**: 改进下载器的容错机制
3. **测试下载功能**: 验证修复后的下载功能

### 低优先级（后续优化）
1. **性能优化**: 优化大批量数据下载性能
2. **监控机制**: 添加下载进度和状态监控
3. **文档更新**: 更新API使用文档

## 🎯 总结

**问题核心**: QMT 250516.1.1版本API变更导致数据下载失败
**解决方案**: 需要适配新的API调用方式或降级到兼容版本
**建议**: 联系QMT官方获取正确的API文档，优先修复下载器代码

---

**最后更新**: 2024年12月9日
**状态**: 需要QMT官方支持解决API兼容性问题