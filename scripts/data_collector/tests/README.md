# 数据下载功能测试套件

这是为Qlib项目中的Tushare、AKShare、QMT三个数据源收集器创建的全面测试套件。

## 📋 测试概述

### 测试架构
```
test_data_download_integration.py    # 综合集成测试
├── test_tushare_daily_data_download()          # Tushare日线数据测试
├── test_tushare_minute_data_download()         # Tushare分钟数据测试
├── test_akshare_basic_data_download()          # AKShare基础数据测试
├── test_akshare_extended_data_download()       # AKShare扩展数据测试
├── test_qmt_connection_and_listing()           # QMT连接和股票列表测试
└── test_qmt_minute_data_download()             # QMT分钟数据测试

test_akshare_specific.py              # AKShare专项测试
├── test_fundamental_data_financial()           # 财务报表数据测试
├── test_fundamental_data_indicator()           # 财务指标数据测试
├── test_macro_data_gdp()                      # GDP宏观数据测试
├── test_money_flow_data()                     # 资金流向数据测试
└── test_research_report_data()                 # 研报数据测试

test_qmt_specific.py                    # QMT专项测试
├── test_qmt_connection_establishment()          # 连接建立测试
├── test_qmt_kline_data_retrieval()            # K线数据获取测试
├── test_qmt_tick_data_retrieval()             # Tick数据获取测试
├── test_qmt_multi_frequency_data()            # 多频率数据测试
└── test_qmt_download_performance()            # 下载性能测试

test_data_file_validation.py           # 数据文件内容验证测试
├── test_csv_file_structure_validation()       # CSV文件结构验证
├── test_data_quality_validation()             # 数据质量验证
├── test_data_consistency_validation()         # 数据一致性验证
├── test_data_completeness_validation()        # 数据完整性验证
└── test_file_integrity_validation()           # 文件完整性验证

test_multi_source_integration.py        # 多数据源协同测试
├── test_cross_source_data_consistency()      # 跨数据源数据一致性测试
├── test_data_source_fallback_mechanism()     # 故障转移机制测试
├── test_data_source_complementarity()        # 数据源互补性测试
└── test_data_integration_quality_metrics()    # 集成质量指标测试
```

## 🚀 快速开始

### 1. 环境准备
```bash
# 安装测试依赖
pip install pytest pytest-json-report

# 安装数据源依赖（按需）
pip install tushare
pip install akshare
pip install xtquant  # QMT

# 设置环境变量（可选）
export TUSHARE_TOKEN="your_token_here"
```

### 2. 运行所有测试
```bash
# 进入测试目录
cd scripts/data_collector/tests

# 运行所有测试
python run_data_tests.py

# 或者使用pytest直接运行
pytest . -v
```

### 3. 运行特定测试
```bash
# 只测试特定数据源
python run_data_tests.py --sources tushare akshare

# 只测试特定类型
python run_data_tests.py --types integration validation

# 运行单个测试文件
pytest test_data_download_integration.py -v
pytest test_akshare_specific.py -v
pytest test_qmt_specific.py -v
pytest test_data_file_validation.py -v
pytest test_multi_source_integration.py -v
```

## 📊 测试内容详解

### 🔗 集成测试 (test_data_download_integration.py)

**目标**: 验证三个数据源的基本下载功能和集成能力

**主要测试**:
- **Tushare数据下载**: 测试日线和分钟数据的下载，验证积分管理和API调用
- **AKShare数据下载**: 测试基础和扩展数据下载功能
- **QMT数据下载**: 测试连接建立和分钟数据获取
- **数据格式一致性**: 验证不同数据源的数据格式标准化
- **下载性能**: 对比各数据源的响应速度和吞吐量

**关键验证点**:
- 数据文件是否正确生成
- 数据格式是否符合项目标准
- 下载性能是否满足要求
- 错误处理是否完善

### 📈 AKShare专项测试 (test_akshare_specific.py)

**目标**: 深入测试AKShare扩展数据收集器的各项功能

**主要测试**:
- **基本面数据**: 财务报表、财务指标、估值数据
- **宏观数据**: GDP、CPI、PMI等宏观经济指标
- **市场数据**: 资金流向、股票基本信息、行业概念数据
- **研报新闻**: 研究报告和新闻数据获取
- **API性能**: 各接口的响应时间和稳定性

**关键验证点**:
- 各类数据是否能正确获取
- 数据字段是否完整
- API响应时间是否合理
- 错误处理是否正确

### ⚡ QMT专项测试 (test_qmt_specific.py)

**目标**: 验证QMT高频数据收集器的特殊功能

**主要测试**:
- **连接管理**: QMT客户端连接建立和维护
- **高频数据**: 分钟级和tick级数据获取
- **多频率支持**: 1m、5m、15m等不同频率数据
- **数据格式**: QMT数据格式标准化处理
- **性能优化**: 并发下载和数据合并性能

**关键验证点**:
- QMT连接是否稳定
- 高频数据是否完整
- 数据时间戳是否准确
- 内存使用是否合理

### 🔍 数据文件验证 (test_data_file_validation.py)

**目标**: 确保下载的数据文件质量达标

**主要验证**:
- **文件结构**: CSV格式、编码、列名规范性
- **数据质量**: 价格合理性、成交量非负、时间序列连续
- **数据一致性**: OHLC价格逻辑、时间排序正确性
- **文件完整性**: 文件大小、哈希值、可读性
- **错误处理**: 缺失值、异常值、格式错误的处理

**质量标准**:
- 价格数据有效性 ≥ 90%
- 成交量数据有效性 ≥ 95%
- 时间序列连续性 ≥ 80%
- 整体数据完整性 ≥ 85%

### 🌐 多数据源协同 (test_multi_source_integration.py)

**目标**: 验证多个数据源的协同工作和数据一致性

**主要测试**:
- **并行访问**: 多数据源同时访问的性能和稳定性
- **数据一致性**: 同一股票在不同数据源的价格相关性
- **故障转移**: 主数据源失败时的备用数据源切换
- **数据互补**: 不同数据源的优势功能互补
- **质量评估**: 集成数据的质量指标计算

**一致性标准**:
- 价格相关性 ≥ 0.8
- 时间重叠率 ≥ 50%
- 数据源可用性 ≥ 60%
- 整体集成质量 ≥ 50%

## 📋 测试结果解读

### 成功标准
- ✅ **测试通过**: 所有断言验证成功
- ⚠️ **部分通过**: 主要功能正常，次要问题存在
- ❌ **测试失败**: 关键功能存在问题

### 跳过情况
- 🔸 **依赖缺失**: 数据源库未安装
- 🔸 **环境问题**: 配置错误或网络不可达
- 🔸 **权限问题**: API token无效或账户权限不足

### 常见问题排查

#### 1. Tushare测试失败
```bash
# 检查token配置
echo $TUSHARE_TOKEN

# 测试API连接
python -c "import tushare as ts; print(ts.pro_api('your_token').trade_cal())"
```

#### 2. AKShare测试失败
```bash
# 检查akshare版本
pip show akshare

# 测试基础功能
python -c "import akshare as ak; print(ak.tool_trade_date_hist_sina())"
```

#### 3. QMT测试失败
```bash
# 检查xtquant安装
pip show xtquant

# 检查QMT客户端
# 确保QMT客户端已启动并登录
```

## 📊 测试报告

### 自动生成报告
运行测试后，会自动生成JSON格式的详细报告：
```
test_report_20250110_143022.json
├── test_time          # 测试时间信息
├── summary           # 总体统计信息
└── details           # 各测试文件详细结果
```

### 关键指标
- **测试成功率**: 通过测试 / 总测试数
- **文件成功率**: 成功文件 / 总文件数
- **平均响应时间**: 各数据源的平均响应时间
- **数据质量评分**: 基于完整性、一致性、正确性的综合评分

## 🛠️ 扩展和定制

### 添加新测试
1. 在相应的测试文件中添加新的测试方法
2. 使用标准的pytest命名规范: `test_*`
3. 添加适当的pytest标记: `@pytest.mark.integration`
4. 编写清晰的测试文档字符串

### 自定义测试配置
```python
# 在测试文件中自定义配置
CUSTOM_CONFIG = {
    'test_symbols': ['000001.SZ', '600000.SH'],
    'date_range': 30,  # 天数
    'timeout': 300,    # 秒
    'retry_count': 3
}
```

### 集成到CI/CD
```yaml
# .github/workflows/test.yml
- name: Run Data Tests
  run: |
    cd scripts/data_collector/tests
    python run_data_tests.py --sources tushare akshare
```

## 📚 相关文档

- [Qlib数据收集器架构](../README.md)
- [Tushare API文档](https://tushare.pro/document/2)
- [AKShare文档](https://www.akshare.xyz/)
- [QMT文档](https://www.xtquant.com/)

## 🤝 贡献指南

1. **Fork项目**并创建特性分支
2. **添加测试**覆盖新功能或修复bug
3. **运行测试**确保所有测试通过
4. **更新文档**包含新的测试内容
5. **提交PR**并描述测试改进

---

**注意**: 这些测试设计为在真实环境中运行，需要相应的数据源访问权限和配置。在生产环境运行前，请确保：

- 🔐 API密钥和权限已正确配置
- 🌐 网络连接稳定
- 💾 磁盘空间充足
- ⏱️ 考虑API调用限制和费用