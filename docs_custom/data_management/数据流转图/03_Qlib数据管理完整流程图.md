# Qlib数据管理完整流程图

## 1. 整体数据流转架构

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 12
skinparam monochrome false

title Qlib数据管理整体流程

package "统一配置管理" #LightBlue {
    [ConfigManager] as ConfigMgr
    [.env.data配置] as EnvData
}

package "数据下载器系统" #LightGreen {
    [Tushare下载器] as TushareDL
    [AKShare下载器] as AKShareDL
    [QMT下载器] as QMTDL
}

package "数据处理引擎" #LightYellow {
    [格式统一器] as FormatUnifier
    [质量检查器] as QualityChecker
    [标准化引擎] as NormalizeEngine
}

package "存储管理系统" #LightSalmon {
    [文件系统管理] as FileSystem
    [CSV存储] as CSVStorage
    [二进制存储] as BinaryStorage
}

ConfigMgr --> EnvData
ConfigMgr --> TushareDL
ConfigMgr --> AKShareDL
ConfigMgr --> QMTDL

TushareDL --> FormatUnifier
AKShareDL --> FormatUnifier
QMTDL --> FormatUnifier

FormatUnifier --> QualityChecker
QualityChecker --> NormalizeEngine
NormalizeEngine --> FileSystem

FileSystem --> CSVStorage
CSVStorage --> BinaryStorage

note right of ConfigMgr
  **统一配置管理**
  - ConfigManager核心
  - .env.data时间配置
  - 环境变量支持
end note

note right of FormatUnifier
  **数据处理引擎**
  - 多数据源格式统一
  - 质量控制和验证
  - 标准化处理
end note

note right of FileSystem
  **存储管理系统**
  - CSV中间格式
  - 二进制高效存储
  - 增量更新支持
end note

@enduml
```

## 2. 详细数据流转时序

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 12

title 数据流转时序图

actor "用户" as User
participant "ConfigManager" as Config
participant "下载器" as Downloader
participant "数据API" as API
participant "数据处理" as Process
participant "存储系统" as Storage

== 配置阶段 ==
User -> Config: 加载.env.data
Config -> Config: 解析时间配置
Config --> User: 返回配置信息

== 下载阶段 ==
User -> Downloader: 选择数据源
Downloader -> Config: 获取时间范围
Config --> Downloader: 返回时间配置

Downloader -> API: 请求数据
API --> Downloader: 返回原始数据

== 处理阶段 ==
Downloader -> Process: 数据标准化
Process -> Process: 质量检查
Process -> Process: 格式统一

== 存储阶段 ==
Process -> Storage: 保存CSV
Storage -> Storage: 转换二进制
Storage --> User: 存储完成

@enduml
```

## 3. 核心处理流程图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 12

title 核心数据处理流程

start
:加载统一配置;
:选择下载器类型;

if (Tushare?) then (是)
  :调用Tushare API;
elseif (AKShare?) then (是)
  :调用AKShare API;
elseif (QMT?) then (是)
  :调用QMT API;
else
  :错误提示;
endif

:获取原始数据;
:数据格式统一;
:质量检查验证;
:数据标准化处理;

if (质量通过?) then (是)
  :保存CSV格式;
  :转换二进制格式;
  :更新索引文件;
  :生成质量报告;
  stop
else (否)
  :记录错误日志;
  :重试或跳过;
  stop
endif

@enduml
```

## 流程图说明

本流程图通过三个不同视角展示了Qlib数据管理的完整流转过程，解决了单个图表过于复杂导致的显示问题。

### 图表结构说明

#### 1. 整体数据流转架构
- **视角**：静态架构视角，展示系统组件关系
- **内容**：统一配置管理、三大下载器系统、数据处理引擎、存储管理系统
- **特点**：简化的组件图，清晰展示各模块依赖关系

#### 2. 详细数据流转时序
- **视角**：动态时序视角，展示操作流程
- **内容**：用户交互、配置加载、数据下载、处理存储的完整时序
- **特点**：分阶段展示，包含配置阶段、下载阶段、处理阶段、存储阶段

#### 3. 核心处理流程
- **视角**：业务逻辑视角，展示决策流程
- **内容**：下载器选择、质量检查、错误处理的完整流程
- **特点**：包含条件判断和错误处理路径

### 四层数据管理架构

1. **统一配置管理层**：ConfigManager + .env.data统一配置系统
2. **数据下载器层**：Tushare、AKShare、QMT三大下载器系统
3. **数据处理层**：数据格式统一、质量控制和标准化处理
4. **存储管理层**：CSV中间格式 + 二进制高效存储

### 核心流转逻辑

#### 配置流转
1. **统一配置初始化**：ConfigManager加载.env.data配置
2. **时间配置获取**：根据频率获取时间范围
3. **环境变量支持**：支持配置覆盖和部署环境管理

#### 数据流转
1. **下载器选择**：根据需求选择Tushare/AKShare/QMT
2. **数据下载执行**：调用对应API获取原始数据
3. **格式统一处理**：确保不同下载器输出一致格式

#### 质量流转
1. **质量检查验证**：数据验证、异常检测、完整性校验
2. **标准化处理**：字段映射标准化、数据类型统一
3. **错误处理**：记录错误日志、支持重试或跳过

#### 存储流转
1. **增量更新**：避免重复下载，支持断点续传
2. **格式转换**：CSV中间格式转换为二进制高效格式
3. **索引更新**：更新索引文件，生成质量报告

### 下载器系统状态

- **Tushare下载器 (✅已验证)**：完整的六大模块系统，7,088条/秒下载速度
- **AKShare下载器 (🟧修复中)**：轻量级设计，API接口修复中
- **QMT下载器 (📋待测试)**：集成QMT客户端，支持高频数据下载

### 关键技术特性

#### 统一配置管理
- **ConfigManager**：提供统一的配置接口和时间管理
- **频率映射**：支持tick、1m、5m、1d、1w、1M等标准频率
- **环境变量**：支持配置覆盖和部署环境管理

#### 多数据源支持
- **Tushare Pro**：专业金融数据API，已验证
- **Yahoo Finance**：美股等国际市场数据
- **Baostock**：A股历史数据
- **AKShare**：开源金融数据接口
- **QMT/XTQuant**：高频交易数据

#### 数据质量控制
- **格式统一**：确保不同下载器输出一致格式
- **质量检查**：价格逻辑验证、异常值检测、交易时间过滤
- **完整性校验**：数据完整性和一致性检查

#### 高效存储机制
- **CSV中间格式**：便于调试和数据交换
- **二进制存储**：高效存储和快速访问
- **增量更新**：避免重复下载，节省时间和资源
- **索引管理**：快速检索和数据访问优化