# Qlib数据格式统一逻辑流程图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam monochrome false
skinparam shadowing false

title Qlib数据格式统一逻辑流程图

frame "原始数据源格式" #LightCoral {
    [Yahoo Finance格式] as YahooFormat
    [Baostock格式] as BaostockFormat
    [QMT格式] as QMTFormat
}

frame "数据收集器处理" #LightBlue {
    [Yahoo收集器] as YahooCollector
    [Baostock收集器] as BaostockCollector
    [QMT收集器] as QMTCollector
}

frame "股票代码标准化" #LightGreen {
    [Yahoo代码标准化] as YahooCode
    [Baostock代码标准化] as BaostockCode
    [QMT代码标准化] as QMTCode
}

frame "字段映射统一" #LightYellow {
    [Yahoo字段映射] as YahooField
    [Baostock字段映射] as BaostockField
    [QMT字段映射] as QMTField
}

frame "时间格式标准化" #LightSalmon {
    [字符串时间] as StringTime
    [时间戳] as TimestampTime
    [标准化时间] as StandardTime
}

frame "数据类型统一" #Lavender {
    [价格字段类型] as PriceFields
    [成交量字段类型] as VolumeFields
    [标识字段类型] as IDFields
}

frame "文件名标准化" #LightSeaGreen {
    [特殊文件名处理] as SpecialNames
    [跨平台兼容] as CrossPlatform
}

frame "增量更新逻辑" #LightCyan {
    [文件存在检查] as FileCheck
    [数据合并] as DataMerge
}

frame "标准CSV格式" #MistyRose {
    [标准字段定义] as StandardFields
    [文件路径结构] as FileStructure
}

' 数据流向
YahooFormat --> YahooCollector : 原始数据
BaostockFormat --> BaostockCollector : 原始数据
QMTFormat --> QMTCollector : 原始数据

YahooCollector --> YahooCode : 代码标准化
BaostockCollector --> BaostockCode : 代码标准化
QMTCollector --> QMTCode : 代码标准化

YahooCode --> YahooField : 字段映射
BaostockCode --> BaostockField : 字段映射
QMTCode --> QMTField : 字段映射

YahooField --> StringTime : 时间格式化
BaostockField --> StringTime : 时间格式化
QMTField --> TimestampTime : 时间戳转换

StringTime --> StandardTime : 统一时间格式
TimestampTime --> StandardTime : 统一时间格式

StandardTime --> PriceFields : 数据类型转换
StandardTime --> VolumeFields : 数据类型转换
StandardTime --> IDFields : 标识字段处理

PriceFields --> SpecialNames : 文件名处理
VolumeFields --> CrossPlatform : 跨平台兼容
IDFields --> FileStructure : 文件路径

SpecialNames --> FileCheck : 增量更新检查
CrossPlatform --> DataMerge : 数据合并逻辑

FileCheck --> StandardFields : 最终格式
DataMerge --> StandardFields : 最终格式

' 处理说明
note right of YahooCollector
  **Yahoo收集器**
  - 支持美股数据
  - 英文字段名
  - 复权数据处理
  - 分钟级和日线数据
end note

note right of QMTCollector
  **QMT收集器**
  - A股高频数据
  - 多频率支持
  - 实时数据处理
  - 混合字段名
end note

note right of DataMerge
  **增量更新核心**
  1. 检查文件是否存在
  2. 读取现有数据
  3. 合并新旧数据
  4. 基于时间去重
  5. 时间序列排序
  6. 保存最终数据
end note

note top of StandardFields
  **最终输出标准**
  - 统一字段格式
  - 一致数据类型
  - 标准时间格式
  - 支持增量更新
end note

' 数据流向
YahooFormat --> YahooCollector : 原始数据
BaostockFormat --> BaostockCollector : 原始数据
QMTFormat --> QMTCollector : 原始数据

YahooCollector --> YahooCode : 代码标准化
BaostockCollector --> BaostockCode : 代码标准化
QMTCollector --> QMTCode : 代码标准化

YahooCode --> YahooField : 字段映射
BaostockCode --> BaostockField : 字段映射
QMTCode --> QMTField : 字段映射

YahooField --> StringTime : 时间格式化
BaostockField --> StringTime : 时间格式化
QMTField --> TimestampTime : 时间戳转换

StringTime --> StandardTime : 统一时间格式
TimestampTime --> StandardTime : 统一时间格式

StandardTime --> PriceFields : 数据类型转换
StandardTime --> VolumeFields : 数据类型转换
StandardTime --> IDFields : 标识字段处理

PriceFields --> SpecialNames : 文件名处理
VolumeFields --> CrossPlatform : 跨平台兼容
IDFields --> FileStructure : 文件路径

SpecialNames --> FileCheck : 增量更新检查
CrossPlatform --> DataMerge : 数据合并逻辑

FileCheck --> StandardFields : 最终格式
DataMerge --> StandardFields : 最终格式

' 关键处理说明
note right of YahooCollector
  **Yahoo收集器特点**
  - 支持.rea复权数据
  - 全球市场数据
  - 分钟级和日线数据
  - 英文字段名映射
end note

note right of QMTCollector
  **QMT收集器特点**
  - A股高频数据
  - tick级到15min级
  - 实时数据支持
  - 中文和英文混合字段
end note

note right of DataMerge
  **增量更新核心逻辑**
  1. 检查文件是否存在
  2. 读取现有数据(如果存在)
  3. 合并新旧数据
  4. 基于datetime去重
  5. 保存合并后数据
end note

note top of StandardFields
  **最终输出标准**
  所有收集器都必须输出
  相同的字段格式和数据类型
  确保上层应用数据一致性
end note

@enduml
```

## 数据格式统一逻辑说明

本流程图详细展示了Qlib项目中不同数据源如何通过多层处理实现数据格式的统一标准化。

### 数据处理八大层级

#### 1. **原始数据源格式层**
不同数据源的原始格式差异：
- **Yahoo Finance**: 英文字段，支持复权，全球市场
- **Baostock**: 中文字段，A股专用，包含前复权标识
- **QMT**: 混合字段，高频数据，实时更新

#### 2. **数据收集器处理层**
每个收集器执行三个核心操作：
- `normalize_symbol()`: 股票代码标准化
- `get_data()`: 从API获取原始数据
- `field_mapping()`: 字段名映射转换

#### 3. **股票代码标准化层**
统一不同数据源的股票代码格式：
- Yahoo: `600519.SS` → `sh600519`
- Baostock: `sh.600519` → `SH600519`
- QMT: `000001.SZ` → `000001`

#### 4. **字段映射统一层**
将不同字段名映射到标准字段：
- 时间字段: `date/time` → `datetime`
- 代码字段: `code/symbol` → `symbol`
- 价格字段: 保持一致的OHLC格式
- 扩展字段: 如pctChg → pct_change

#### 5. **时间格式标准化层**
处理多种时间格式：
- 字符串时间: `2024-01-01`, `2024-01-01 09:30:00`
- 时间戳: 毫秒级和秒级时间戳
- 统一输出: `pd.Timestamp`格式

#### 6. **数据类型统一层**
确保数据类型一致性：
- 价格数据: `float64`
- 成交量: `int64`
- 成交额: `float64`
- 标识字段: `string`和`datetime64`

#### 7. **文件名标准化层**
解决跨平台文件名问题：
- Windows特殊文件名处理 (CON, PRN, AUX等)
- 禁用字符过滤
- 长度限制处理

#### 8. **增量更新逻辑层**
支持数据的增量更新：
- 文件存在性检查
- 旧数据读取和新数据合并
- 基于时间戳去重
- 时间序列排序

### 核心设计优势

1. **数据源无关性**: 上层应用无需关心数据来源差异
2. **格式一致性**: 所有数据遵循相同的标准规范
3. **增量支持**: 避免重复下载，支持数据追加
4. **跨平台兼容**: 处理不同操作系统的文件系统限制
5. **类型安全**: 统一的数据类型确保计算正确性
6. **可扩展性**: 新增数据源只需实现标准化接口

### 关键技术实现

#### 股票代码映射规则
```python
# Yahoo映射规则
if symbol.endswith('.SS'):
    return f"sh{symbol[:-3]}"
elif symbol.endswith('.SZ'):
    return f"sz{symbol[:-3]}"

# Baostock映射规则
return symbol.replace('.', '').upper()

# QMT映射规则
return symbol.split('.')[0] if '.' in symbol else symbol
```

#### 字段映射表
```python
STANDARD_FIELD_MAPPING = {
    'datetime': ['date', 'time'],
    'symbol': ['symbol', 'code', 'instrument'],
    'open': ['open', 'Open'],
    'high': ['high', 'High'],
    'low': ['low', 'Low'],
    'close': ['close', 'Close', 'adjclose'],
    'volume': ['volume', 'Volume'],
    'amount': ['amount', 'money', 'turnover']
}
```

#### 时间处理逻辑
```python
def normalize_time(time_col):
    if pd.api.types.is_datetime64_any_dtype(time_col):
        return time_col
    elif pd.api.types.is_numeric_dtype(time_col):
        return pd.to_datetime(time_col, unit='ms')
    else:
        return pd.to_datetime(time_col)
```

通过这种多层次的数据格式统一处理，Qlib成功实现了从多个异构数据源到统一数据格式的转换，为后续的量化分析和模型训练提供了可靠、一致的数据基础。