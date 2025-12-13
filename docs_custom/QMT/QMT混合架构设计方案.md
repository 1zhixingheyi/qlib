# QMT数据收集混合架构设计方案

## 1. 项目概述

### 1.1 设计目标

本方案整合现有QMT数据收集两种模式，构建统一、高效的数据收集架构：

- **收集器模式**: 基于Qlib框架的标准化数据收集
- **下载器模式**: 独立的全能数据下载系统

**核心设计原则**:
- ✅ 分层架构：清晰的职责分离
- ✅ API优先：标准化接口设计
- ✅ 渐进迁移：保持向后兼容
- ✅ 配置统一：集中化配置管理

### 1.2 图表类型要求

> **图表类型要求**: 详见 [[UML图表类型映射表]](../data_management/数据流转图/PlantUML图表编写指南.md)
> **容器使用规范**: 详见 [[UML图表类型映射表#容器使用规范]](../data_management/数据流转图/PlantUML图表编写指南.md#重要规范-使用frame容器替代package容器)

## 2. 系统架构设计

### 2.1 整体架构图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam classFontSize 12
skinparam classAttributeFontSize 11
skinparam sequenceMessageFontSize 12
skinparam sequenceParticipantFontSize 12
skinparam monochrome false
skinparam shadowing false

title QMT混合架构整体设计

frame "用户接口层" #E1F5FE {
  [命令行接口] as CLI
  [REST API接口] as API
  [Python SDK] as SDK
}

frame "业务逻辑层" #C8E6C9 {
  [统一协调器] as UC
  [任务管理器] as TM
  [进度管理器] as PM
  [质量管理器] as QM
}

frame "数据访问层" #FFF3E0 {
  [收集器API] as CA
  [数据处理器] as DH
  [格式管理器] as FM
}

frame "数据源层" #FCE4EC {
  [QMT数据源] as QMT
  [缓存层] as CACHE
  [配置系统] as CONFIG
}

frame "存储层" #E8F5E8 {
  [标准格式存储] as STD
  [原始格式存储] as RAW
  [元数据存储] as META
}

CLI --> UC
API --> UC
SDK --> UC

UC --> TM
UC --> PM
UC --> QM

TM --> CA
PM --> CA
QM --> CA

CA --> DH
DH --> FM

FM --> QMT
FM --> CACHE
FM --> CONFIG

CA --> STD
DH --> RAW
FM --> META

@enduml
```

### 2.2 核心交互时序图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam sequenceMessageFontSize 12
skinparam sequenceParticipantFontSize 12

title QMT数据收集核心交互时序

actor "用户" as User
participant "命令行接口" as CLI
participant "统一协调器" as UC
participant "收集器API" as CA
participant "QMT数据源" as QMT
participant "进度管理器" as PM
participant "存储系统" as Storage

User -> CLI: 执行下载命令
CLI -> UC: 解析请求参数
UC -> UC: 验证配置和权限
UC -> CA: 初始化收集器API
CA -> QMT: 建立连接
QMT --> CA: 连接确认

UC -> CA: 获取股票列表
CA -> QMT: 查询可交易股票
QMT --> CA: 返回股票代码列表
CA --> UC: 返回标准化股票列表

UC -> PM: 初始化进度管理器
UC -> CA: 开始批量数据下载

loop 下载每批股票
    CA -> QMT: 请求数据
    QMT --> CA: 返回原始数据
    CA -> CA: 数据格式标准化
    CA -> Storage: 保存标准化数据
    CA --> PM: 更新进度信息
end

PM --> UC: 下载完成通知
UC --> CLI: 返回执行结果
CLI --> User: 显示下载报告

@enduml
```

### 2.3 数据流转时序图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam sequenceMessageFontSize 12
skinparam sequenceParticipantFontSize 12

title QMT数据流转详细时序

participant "收集器API" as API
participant "数据处理器" as Processor
participant "格式管理器" as Formatter
participant "QMT数据源" as QMT
participant "存储层" as Storage
database "数据库" as DB

API -> QMT: 请求数据连接
QMT --> API: 连接成功

API -> Processor: 初始化数据处理
Processor -> Formatter: 加载格式配置
Formatter --> Processor: 配置加载完成

API -> QMT: 获取股票列表
QMT --> API: 股票列表返回

loop 处理每只股票数据
    API -> QMT: 请求单只股票数据
    QMT --> API: 原始数据返回

    API -> Processor: 处理原始数据
    Processor -> Processor: 数据清洗
    Processor -> Formatter: 格式标准化

    Formatter -> Formatter: 字段映射转换
    Formatter -> Formatter: 数据质量验证
    Formatter --> Processor: 标准化数据

    Processor -> Storage: 保存数据
    Storage -> DB: 持久化存储
    DB --> Storage: 存储确认
    Storage --> Processor: 保存成功

    Processor --> API: 处理完成
end

@enduml
```

## 3. 核心组件设计

### 3.1 收集器API架构类图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam classFontSize 12
skinparam classAttributeFontSize 11

title QMT收集器API核心类设计

class "QMTCollectorAPI" as QMTAPI {
  -collector: QMTCollector
  -config: Dict
  -_connected: bool
  --
  +__init__(config: Dict)
  +get_available_symbols(limit: int) List[str]
  +download_data(symbols, frequency, start, end) Dict[str, DataFrame]
  +standardize_data_format(data, frequency, symbol) DataFrame
  +validate_connection() bool
  +get_config_info() Dict
  +batch_download(tasks) DownloadResult
}

class "QMTCollector" as Collector {
  -session_id: int
  -interval: str
  -max_workers: int
  -_connected: bool
  --
  +get_stock_list() List[str]
  +get_data(symbol, interval, start, end) DataFrame
  +_format_dataframe(data) DataFrame
  +_init_qmt_connection() void
}

class "数据标准化器" as Standardizer {
  +standardize_kline_format(data, symbol) DataFrame
  +standardize_tick_format(data, symbol) DataFrame
  +validate_data_quality(data, frequency) bool
  +map_field_names(data, frequency) DataFrame
}

class "连接管理器" as ConnManager {
  -connection_pool: Dict
  -max_connections: int
  --
  +get_connection() Connection
  +release_connection(conn) void
  +validate_connection(conn) bool
  +reconnect() bool
}

QMTAPI --> Collector: 使用
QMTAPI --> Standardizer: 使用
QMTAPI --> ConnManager: 使用

@enduml
```

### 3.2 增强下载器架构类图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam classFontSize 12
skinparam classAttributeFontSize 11

title 增强下载器架构类设计

class "优化下载器" as OptimizedDL {
  -config: DownloadConfig
  -collector_api: QMTCollectorAPI
  -progress_manager: ProgressManager
  -task_scheduler: TaskScheduler
  --
  +__init__(config, use_api)
  +run_full_download(frequencies, symbols) void
  +download_single_task(task) DownloadResult
  +get_api_status() Dict
  +fallback_to_native() void
}

class "任务调度器" as TaskScheduler {
  -task_queue: PriorityQueue
  -running_tasks: Dict
  -completed_tasks: Set
  --
  +schedule_download(tasks) void
  +get_next_task() Task
  +mark_task_completed(task_id) void
  +handle_failed_task(task) void
}

class "进度管理器" as ProgressManager {
  -overall_progress: ProgressBar
  -task_progress: Dict
  -stats: DownloadStats
  --
  +create_overall_progress(total) ProgressBar
  +update_task_progress(task_id, progress) void
  +show_data_preview(symbol, data) void
  +generate_final_report() Report
}

class "质量管理器" as QualityManager {
  -validation_rules: List[ValidationRule]
  -error_threshold: float
  --
  +validate_data(data, frequency) ValidationResult
  +check_data_completeness(data) float
  +detect_price_anomalies(data) List[Anomaly]
  +generate_quality_report() QualityReport
}

OptimizedDL --> QMTCollectorAPI: 使用
OptimizedDL --> TaskScheduler: 使用
OptimizedDL --> ProgressManager: 使用
OptimizedDL --> QualityManager: 使用

@enduml
```

### 3.3 数据格式映射类图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam classFontSize 12
skinparam classAttributeFontSize 11

title 数据格式映射关系设计

class "QMT原始数据" as QMTRaw {
  +time: string
  +open: float
  +high: float
  +low: float
  +close: float
  +volume: float
  +amount: float
  +lastPrice: float
  +preClose: float
  +askPrice: string
  +bidPrice: string
}

class "Qlib标准格式" as QlibStd {
  +datetime: datetime
  +symbol: string
  +open: float
  +high: float
  +low: float
  +close: float
  +volume: float
  +amount: float
  +pre_close: float
  +change: float
  +pct_change: float
}

class "Tick标准格式" as TickStd {
  +datetime: datetime
  +symbol: string
  +price: float
  +volume: int
  +amount: float
  +ask_price_1: float
  +ask_volume_1: int
  +bid_price_1: float
  +bid_volume_1: int
}

class "格式转换器" as Converter {
  +convert_kline_data(raw_data) QlibStd
  +convert_tick_data(raw_data) TickStd
  +map_field_names(raw_data, target_format) DataFrame
  +validate_conversion(data) bool
}

QMTRaw --> Converter: 输入
Converter --> QlibStd: K线数据输出
Converter --> TickStd: Tick数据输出

@enduml
```

## 4. 业务流程设计

### 4.1 数据下载流程图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title QMT数据下载完整流程

start
:开始下载;

:加载配置信息;
if (配置验证通过?) then (是)
  :初始化收集器API;
  :连接QMT数据源;
else (否)
  :使用安全默认配置;
  :记录配置错误;
  stop
endif

if (API连接成功?) then (是)
  :获取股票列表;
  :创建下载任务;
  :启动进度管理;
else (否)
  :回退到原生模式;
  :使用原生连接方式;
endif

:批量下载数据;

partition "数据处理" {
  :数据格式标准化;
  :数据质量检查;
  if (质量检查通过?) then (是)
    :保存到存储系统;
  else (否)
    :记录质量失败;
    :尝试数据修复;
  endif
}

:更新下载进度;
if (所有任务完成?) then (是)
  :生成下载报告;
  :清理临时资源;
  stop
else (否)
  :继续下一批任务;
endif

@enduml
```

### 4.2 错误处理状态图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 错误处理状态转换图

state "API初始化" as API_Init
state "API连接成功" as API_Connected
state "原生模式" as Native_Mode
state "API数据请求" as API_Data_Request
state "API数据成功" as API_Data_Success
state "API数据失败" as API_Data_Failed
state "数据验证" as Data_Validation
state "验证通过" as Validation_Pass
state "验证失败" as Validation_Failed
state "保存数据" as Save_Data
state "质量重试" as Quality_Retry
state "原生回退" as Native_Fallback
state "原生数据请求" as Native_Data_Request
state "原生成功" as Native_Success
state "任务失败" as Task_Failed
state "更新进度" as Update_Progress
state "结束" as End

[*] --> API_Init: 启动下载器
API_Init --> API_Connected: API连接成功
API_Init --> Native_Mode: API连接失败

API_Connected --> API_Data_Request: 请求数据
API_Data_Request --> API_Data_Success: 数据获取成功
API_Data_Request --> API_Data_Failed: 数据获取失败

API_Data_Success --> Data_Validation: 验证数据质量
API_Data_Failed --> Native_Fallback: 回退到原生模式

Data_Validation --> Validation_Pass: 验证通过
Data_Validation --> Validation_Failed: 验证失败

Validation_Pass --> Save_Data: 保存数据
Validation_Failed --> Quality_Retry: 质量重试

Save_Data --> Update_Progress: 更新进度
Quality_Retry --> Native_Fallback: 重试失败

Native_Mode --> Native_Data_Request: 原生数据请求
Native_Fallback --> Native_Data_Request

Native_Data_Request --> Native_Success: 原生成功
Native_Data_Request --> Task_Failed: 任务失败

Native_Success --> Save_Data
Task_Failed --> End
Update_Progress --> End

note right of API_Init: 尝试使用API模式
note right of Native_Fallback: 自动回退机制
note right of Save_Data: 统一保存格式

@enduml
```

### 4.3 任务调度活动图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 任务调度活动图

start
:接收下载请求;

:解析请求参数;
:创建下载任务列表;

partition "任务调度" {
  while (任务队列不为空?) (是)
    :获取下一个任务;

    if (API可用?) then (是)
      partition "API模式" {
        :使用收集器API;
        :获取标准化数据;
      }
    else (否)
      partition "原生模式" {
        :使用原生下载方法;
        :获取原始数据;
        :转换为标准格式;
      }
    endif

    :数据质量检查;
    if (质量合格?) then (是)
      :保存数据到存储;
      :标记任务完成;
      :更新进度信息;
    else (否)
      :记录质量失败;
      if (重试次数未超限?) then (是)
        :加入重试队列;
      else (否)
        :标记任务失败;
      endif
    endif

    :释放资源;
  endwhile
}

partition "结果汇总" {
  :统计下载结果;
  :生成质量报告;
  :更新系统状态;
}

:返回执行结果;
stop

@enduml
```

## 5. 配置管理架构

### 5.1 配置层次组件图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam classFontSize 12

title 配置管理层次架构

frame "根配置" #E3F2FD {
  [QMT统一配置] as RootConfig
}

frame "连接配置" #E8F5E8 {
  [QMT路径配置] as QMTPath
  [会话ID配置] as SessionID
  [超时设置] as Timeout
}

frame "性能配置" #FFF3E0 {
  [最大并发数] as MaxWorkers
  [请求延迟] as RequestDelay
  [批处理大小] as BatchSize
}

frame "数据配置" #FCE4EC {
  [数据验证开关] as DataValidation
  [存储格式配置] as StorageFormat
  [压缩设置] as Compression
}

frame "API配置" #F3E5F5 {
  [API开关] as APISwitch
  [回退策略] as FallbackStrategy
  [缓存配置] as CacheConfig
}

RootConfig --> QMTPath: 包含
RootConfig --> SessionID: 包含
RootConfig --> Timeout: 包含
RootConfig --> MaxWorkers: 包含
RootConfig --> RequestDelay: 包含
RootConfig --> BatchSize: 包含
RootConfig --> DataValidation: 包含
RootConfig --> StorageFormat: 包含
RootConfig --> Compression: 包含
RootConfig --> APISwitch: 包含
RootConfig --> FallbackStrategy: 包含
RootConfig --> CacheConfig: 包含

@enduml
```

### 5.2 配置加载流程图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 配置加载策略流程

start
:配置请求;

if (配置文件存在?) then (是)
  :加载文件配置;
  note right: 优先使用配置文件
else (否)
  :使用默认配置;
  note right: 安全默认值
endif

:验证配置完整性;
if (配置验证通过?) then (是)
  :合并环境变量;
  note right: 环境变量覆盖
else (否)
  :使用安全默认值;
  note right: 兜底策略
endif

:命令行参数覆盖;
note right: 最高优先级

:生成最终配置;
:配置缓存;
stop

@enduml
```

## 6. 部署架构设计

### 6.1 系统部署图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title QMT混合架构部署图

frame "开发环境" #E1F5FE {
  [开发服务器] as DevServer
  [测试服务器] as TestServer
}

frame "生产环境" #C8E6C9 {
  [生产服务器] as ProdServer
  [备份服务器] as BackupServer
}

frame "监控系统" #FFF3E0 {
  [日志系统] as LogSystem
  [性能监控] as Metrics
  [告警系统] as AlertSystem
}

DevServer --> TestServer: 测试验证
TestServer --> ProdServer: 生产部署
ProdServer --> BackupServer: 数据备份

ProdServer --> LogSystem: 日志收集
ProdServer --> Metrics: 性能数据
ProdServer --> AlertSystem: 告警触发

BackupServer --> LogSystem: 备份日志
BackupServer --> Metrics: 备份指标

@enduml
```

### 6.2 监控指标架构图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 监控指标架构

frame "性能指标监控" #E8F5E8 {
  [下载速度监控] as DownloadSpeed
  [API成功率监控] as APISuccessRate
  [资源使用监控] as ResourceUsage
}

frame "业务指标监控" #FFF3E0 {
  [数据完整率监控] as DataCompleteness
  [质量合格率监控] as QualityPassRate
  [任务完成率监控] as TaskCompletionRate
}

frame "系统指标监控" #FCE4EC {
  [内存使用率] as MemoryUsage
  [CPU使用率] as CPUUsage
  [磁盘I/O监控] as DiskIO
}

frame "告警管理" #F3E5F5 {
  [阈值检测] as ThresholdCheck
  [告警触发] as AlertTrigger
  [通知发送] as NotificationSend
}

DownloadSpeed --> ThresholdCheck
APISuccessRate --> ThresholdCheck
ResourceUsage --> ThresholdCheck

DataCompleteness --> ThresholdCheck
QualityPassRate --> ThresholdCheck
TaskCompletionRate --> ThresholdCheck

MemoryUsage --> ThresholdCheck
CPUUsage --> ThresholdCheck
DiskIO --> ThresholdCheck

ThresholdCheck --> AlertTrigger
AlertTrigger --> NotificationSend

@enduml
```

## 7. 迁移实施计划

### 7.1 迁移时间线甘特图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title QMT混合架构迁移计划

project "QMT架构迁移" as MIGRATION

section 第一阶段
  [API接口设计] as PHASE1_1 from 2024-01-01 to 2024-01-07
  [基础API实现] as PHASE1_2 from 2024-01-08 to 2024-01-17
  [单元测试] as PHASE1_3 from 2024-01-18 to 2024-01-22

section 第二阶段
  [下载器集成] as PHASE2_1 from 2024-01-23 to 2024-01-29
  [配置系统统一] as PHASE2_2 from 2024-01-30 to 2024-02-03
  [集成测试] as PHASE2_3 from 2024-02-04 to 2024-02-10

section 第三阶段
  [性能优化] as PHASE3_1 from 2024-02-11 to 2024-02-20
  [文档完善] as PHASE3_2 from 2024-02-21 to 2024-02-25
  [生产部署] as PHASE3_3 from 2024-02-26 to 2024-02-28

PHASE1_1 --> PHASE1_2
PHASE1_2 --> PHASE1_3
PHASE1_3 --> PHASE2_1

PHASE2_1 --> PHASE2_2
PHASE2_2 --> PHASE2_3
PHASE2_3 --> PHASE3_1

PHASE3_1 --> PHASE3_2
PHASE3_2 --> PHASE3_3

@enduml
```

### 7.2 迁移检查清单

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 迁移检查清单

frame "阶段一：API基础实现" #E8F5E8 {
  [ ] 实现QMTCollectorAPI核心接口
  [ ] 完成数据格式标准化功能
  [ ] 编写单元测试(覆盖率>80%)
  [ ] 性能基准测试
}

frame "阶段二：系统集成" #FFF3E0 {
  [ ] 下载器API集成
  [ ] 统一配置管理系统
  [ ] 错误处理和回退机制
  [ ] 集成测试和回归测试
}

frame "阶段三：生产就绪" #FCE4EC {
  [ ] 性能优化和调优
  [ ] 监控和告警系统
  [ ] 用户文档和API文档
  [ ] 生产环境部署验证
}

@enduml
```

## 8. 风险评估和应对

### 8.1 技术风险评估矩阵

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 技术风险评估矩阵

frame "高风险区域" #FFCDD2 {
  [API兼容性问题] as Risk1
  [性能下降风险] as Risk2
}

frame "中风险区域" #FFF3E0 {
  [依赖复杂性增加] as Risk3
  [迁移风险] as Risk4
}

frame "低风险区域" #E8F5E8 {
  [代码复用率] as Risk5
  [维护成本] as Risk6
}

frame "应对措施" #E1F5FE {
  [严格的兼容性测试] as Solution1
  [性能基准对比] as Solution2
  [清晰的架构分层] as Solution3
  [渐进式迁移策略] as Solution4
}

Risk1 --> Solution1: 解决方案
Risk2 --> Solution2: 解决方案
Risk3 --> Solution3: 解决方案
Risk4 --> Solution4: 解决方案

@enduml
```

### 8.2 业务风险应对策略图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 业务风险应对策略

frame "高风险业务风险" #FFCDD2 {
  [数据质量风险] as BizRisk1
}

frame "中风险业务风险" #FFF3E0 {
  [服务中断风险] as BizRisk2
  [配置错误风险] as BizRisk3
}

frame "应对策略框架" #E8F5E8 {
  [质量验证机制] as Strategy1
  [健壮的回退机制] as Strategy2
  [配置验证和默认值] as Strategy3
}

BizRisk1 --> Strategy1: 主要应对
BizRisk2 --> Strategy2: 主要应对
BizRisk3 --> Strategy3: 主要应对

BizRisk1 -.-> Strategy2: 辅助应对
BizRisk2 -.-> Strategy1: 辅助应对

@enduml
```

## 9. 成功标准和验收

### 9.1 技术指标验收图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 技术指标验收标准

frame "技术指标" #E8F5E8 {
  [API调用成功率 > 99%] as Tech1
  [数据下载速度提升 > 20%] as Tech2
  [代码复用率 > 70%] as Tech3
  [单元测试覆盖率 > 85%] as Tech4
}

frame "用户体验指标" #FFF3E0 {
  [配置复杂度降低 > 50%] as UX1
  [错误恢复时间 < 30秒] as UX2
  [学习成本降低 > 40%] as UX3
  [用户满意度 > 90%] as UX4
}

frame "维护性指标" #FCE4EC {
  [新功能开发效率提升 > 30%] as Maintain1
  [Bug修复时间减少 > 50%] as Maintain2
  [代码维护成本降低 > 40%] as Maintain3
}

Tech1 --> Maintain1: 技术支撑
Tech2 --> UX1: 用户体验
Tech3 --> Maintain2: 维护支撑

@enduml
```

## 10. 附录

### 10.1 技术栈组件图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14
skinparam classFontSize 12

title 技术栈组件架构

frame "编程语言层" #E1F5FE {
  [Python 3.8+] as Python
}

frame "核心库层" #C8E6C9 {
  [xtquant] as XTQuant
  [pandas] as Pandas
  [numpy] as NumPy
}

frame "异步处理层" #FFF3E0 {
  [ThreadPoolExecutor] as ThreadPool
  [asyncio] as Asyncio
}

frame "配置管理层" #FCE4EC {
  [pydantic] as Pydantic
  [pyyaml] as PyYAML
}

frame "日志系统层" #F3E5F5 {
  [loguru] as Loguru
}

frame "测试框架层" #E8F5E8 {
  [pytest] as Pytest
  [pytest-asyncio] as PytestAsync
}

Python --> XTQuant: 使用
Python --> Pandas: 使用
Python --> NumPy: 使用
Python --> ThreadPool: 使用
Python --> Asyncio: 使用
Python --> Pydantic: 使用
Python --> PyYAML: 使用
Python --> Loguru: 使用
Python --> Pytest: 使用
Python --> PytestAsync: 使用

@enduml
```

### 10.2 文档关系图

```plantuml
@startuml
!theme plain
skinparam defaultFontName "Microsoft YaHei"
skinparam defaultFontSize 14

title 相关文档关系

[Qlib官方文档] as QlibDocs
[QMT API文档] as QMTDocs
[项目架构规范] as ArchSpec
[UML图表编写指南] as UMLGuide
[本设计方案] as ThisDesign

ThisDesign --> QlibDocs: 参考架构
ThisDesign --> QMTDocs: 参考API
ThisDesign --> ArchSpec: 遵循规范
ThisDesign --> UMLGuide: 图表规范

@enduml
```

---

## 文档信息

- **文档版本**: v1.0
- **创建时间**: 2024-12-13
- **最后更新**: 2024-12-13
- **作者**: Claude Code Assistant
- **状态**: 设计方案阶段
- **图表类型**: 符合UML图表类型映射表要求

## 版本控制

| 版本 | 日期 | 修改内容 | 修改人 |
|------|------|---------|--------|
| v1.0 | 2024-12-13 | 初始创建，包含完整的架构设计、UML图表和实施计划 | Claude |

---

**重要说明**:
- 本文档遵循PlantUML图表编写指南的所有规范要求
- 所有图表使用frame容器，避免package容器
- 配置统一使用标准模板，确保中文显示正确
- 图表复杂度经过评估，避免渲染问题