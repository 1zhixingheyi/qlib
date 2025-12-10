# Qlib数据管理完整流程图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam monochrome false
skinparam shadowing false

title Qlib数据管理完整流程图

frame "数据源配置层" #LightBlue {
    [QSettings配置] as QSettings
    [配置文件config.json] as ConfigFile
    [环境变量QLIB配置] as EnvVars
}

frame "数据下载层" #LightGreen {
    [基础收集器] as BaseCollector
    [Yahoo收集器] as Yahoo
    [Baostock收集器] as Baostock
    [QMT收集器] as QMT
}

frame "数据处理层" #LightYellow {
    [基础标准化器] as BaseNormalize
    [QMT标准化器] as QMTNorm
    [QMTTick标准化器] as QMTNormTick
    [QMT分钟级标准化器] as QMTNorm1m
}

frame "数据保存层" #LightSalmon {
    [文件系统管理器] as FileSystem
    [格式统一器] as FormatUnifier
    [CSV文件存储] as CSVFiles
    [Qlib二进制格式] as QlibBin
}

frame "数据流转核心逻辑" #Lavender {
    (配置初始化) as ConfigInit
    (收集器选择) as CollectorSelect
    (数据下载) as DataDownload
    (格式统一) as FormatUnification
    (数据质量检查) as QualityCheck
    (增量更新) as IncrementalUpdate
    (二进制转换) as BinaryConversion
}

' 数据流向连接
QSettings --> ConfigInit : 提供默认配置
ConfigFile --> ConfigInit : 用户自定义配置
EnvVars --> ConfigInit : 环境变量覆盖

ConfigInit --> CollectorSelect : 选择数据源
CollectorSelect --> Yahoo : Yahoo数据源
CollectorSelect --> Baostock : Baostock数据源
CollectorSelect --> QMT : QMT数据源

Yahoo --> DataDownload : 获取美股数据
Baostock --> DataDownload : 获取A股数据
QMT --> DataDownload : 获取A股高频数据

DataDownload --> FormatUnification : 原始数据
FormatUnification --> FormatUnifier : 格式标准化
FormatUnifier --> FileSystem : 保存CSV格式

FileSystem --> QualityCheck : 质量检查
QualityCheck --> BaseNormalize : 数据标准化
BaseNormalize --> IncrementalUpdate : 增量合并

IncrementalUpdate --> CSVFiles : 持久化存储
CSVFiles --> BinaryConversion : 转换二进制
BinaryConversion --> QlibBin : 最终格式

' 继承关系
BaseCollector --> Yahoo : 继承
BaseCollector --> Baostock : 继承
BaseCollector --> QMT : 继承

BaseNormalize --> QMTNorm : 继承
QMTNorm --> QMTNormTick : 继承
QMTNorm --> QMTNorm1m : 继承

' 详细的数据格式统一流程
note right of FormatUnifier
  **格式统一核心逻辑**
  1. 字段映射标准化
  2. 数据类型统一
  3. 必要字段保证
  4. 跨平台文件命名
  5. 增量更新支持
end note

' QMT特殊流程
note bottom of QMT
  **QMT特殊处理**
  - 官方API集成
  - 多频率支持(tick/1m/5m/15m)
  - 连接管理和重连
  - 实时数据订阅
end note

' 数据质量控制点
note top of QualityCheck
  **质量检查要点**
  - 价格逻辑验证
  - 异常值检测
  - 交易时间过滤
  - 数据完整性校验
end note

@enduml
```

## 流程图说明

本流程图展示了Qlib数据管理的完整流转过程，从外部数据源到最终存储的各个环节。

### 四层数据管理架构

1. **数据源配置层**：负责配置管理和初始化
2. **数据下载层**：基于抽象基类的多数据源收集
3. **数据处理层**：数据标准化和质量控制
4. **数据保存层**：多格式存储和索引管理

### 核心流转逻辑

1. **配置初始化** → **收集器选择** → **数据下载**
2. **格式统一** → **数据质量检查** → **增量更新**
3. **二进制转换** → **最终存储格式**

### 关键特性

- **多数据源支持**：Yahoo、Baostock、QMT等
- **数据格式统一**：确保不同收集器输出一致
- **质量控制**：多层次的数据验证和检查
- **增量更新**：避免重复下载，支持断点续传
- **多格式存储**：CSV中间格式 + 高效二进制格式