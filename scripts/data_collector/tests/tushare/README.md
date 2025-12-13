# Tushare测试套件

完整的Tushare数据收集器测试体系，遵循TDD原则，确保代码质量和数据准确性。

## 测试架构

### 测试分层策略
- **70% 单元测试** - 快速验证独立功能模块
- **20% 集成测试** - 验证组件间协作
- **10% 端到端测试** - 验证完整工作流程

### 测试类型

#### 1. 单元测试 (`test_*_unit.py`)
- **`test_collector_unit.py`** - 基础收集器单元测试
- **`test_board_collector_unit.py`** - 打板收集器单元测试

**测试覆盖**:
- 初始化和配置验证
- 积分权限系统测试
- API方法参数验证
- 错误处理和边界条件
- 数据格式验证

#### 2. 集成测试 (`test_integration.py`)
- 多收集器数据流集成
- 多积分层级数据集成
- 数据质量一致性验证
- 错误处理集成
- 性能集成测试
- 配置管理集成
- 数据管道集成

#### 3. 端到端测试 (`test_e2e.py`)
- 完整数据收集工作流
- 数据管道鲁棒性测试
- 多收集器协调测试

#### 4. 性能测试 (`test_performance.py`)
- 单请求响应时间
- 并发处理能力
- 内存使用效率
- API限流处理
- 打板收集器性能
- 数据处理性能

#### 5. 综合API测试 (`test_tushare_comprehensive.py`)

- **新增**: 基于测试专家最佳实践的全面API测试
- **API连接测试** - 认证、稳定性、权限验证
- **市场数据测试** - 日线、周线、月线数据获取
- **财务数据测试** - 财务指标、利润表、资产负债表
- **数据质量测试** - 一致性、完整性、价格逻辑验证
- **错误处理测试** - 异常情况处理和边界条件

## 核心特性

### 真实数据测试
- **严格禁止Mock**: 所有测试使用真实API数据
- **环境配置**: 通过环境变量配置测试环境
- **权限管理**: 支持不同积分层级的权限测试

### 测试数据管理
- **智能缓存**: 自动缓存和管理测试数据
- **过期管理**: 自动清理过期测试数据
- **数据验证**: 完整的数据质量检查

### CI/CD集成
- **自动化测试**: 完整的CI流水线支持
- **报告生成**: 多格式的测试报告
- **性能监控**: 性能回归检测

## 快速开始

### 环境准备

1. **设置环境变量**:
```bash
# 必需配置
export TUSHARE_TOKEN="your_tushare_token"
export TUSHARE_POINTS_LEVEL="2000"  # 或 5000/8000

# 可选配置
export TUSHARE_TEST_TOKEN="test_token"
export TUSHARE_TEST_POINTS_LEVEL="2000"
```

2. **安装依赖**:
```bash
pip install pytest pytest-cov pytest-html pytest-xdist
pip install tushare pandas psutil memory_profiler
```

### 运行测试

#### 使用综合测试运行器（新增 - 推荐）

```bash
# 运行完整的综合测试
python run_comprehensive_tests.py

# 运行特定类型的测试
python run_comprehensive_tests.py --api              # 只运行API连接测试
python run_comprehensive_tests.py --market-data      # 只运行市场数据测试
python run_comprehensive_tests.py --financial        # 只运行财务数据测试
python run_comprehensive_tests.py --data-quality     # 只运行数据质量测试
python run_comprehensive_tests.py --performance      # 只运行性能测试
python run_comprehensive_tests.py --error-handling  # 只运行错误处理测试

# 生成HTML和覆盖率报告
python run_comprehensive_tests.py --report --coverage

# 清理30天前的测试报告
python run_comprehensive_tests.py --clean 30

# 详细输出模式
python run_comprehensive_tests.py --verbose
```

#### 使用原有测试运行器

```bash
# 运行所有测试
python test_runner.py

# 运行特定类型测试
python test_runner.py unit
python test_runner.py integration
python test_runner.py performance

# 生成覆盖率报告
python test_runner.py --coverage --html-report

# 只运行真实数据测试
python test_runner.py --real-data-only
```

#### 直接使用pytest
```bash
# 运行综合API测试
pytest test_tushare_comprehensive.py -v

# 运行所有单元测试
pytest test_collector_unit.py test_board_collector_unit.py -v

# 运行集成测试
pytest test_integration.py -v -m integration

# 运行性能测试
pytest test_performance.py -v -m performance

# 生成覆盖率报告
pytest --cov=collector --cov=board_collector --cov-report=html
```

## 测试配置

### Pytest标记

```python
@pytest.mark.unit              # 单元测试
@pytest.mark.integration       # 集成测试
@pytest.mark.e2e              # 端到端测试
@pytest.mark.performance      # 性能测试
@pytest.mark.real_data        # 需要真实数据的测试
@pytest.mark.slow             # 慢速测试
@pytest.mark.points_2000      # 需要2000积分
@pytest.mark.points_5000      # 需要5000积分
@pytest.mark.points_8000      # 需要8000积分
```

### 环境变量

| 变量名 | 必需 | 默认值 | 说明 |
|--------|------|--------|------|
| `TUSHARE_TOKEN` | 是 | - | Tushare API token |
| `TUSHARE_POINTS_LEVEL` | 否 | 2000 | 积分层级 (2000/5000/8000) |
| `TUSHARE_TEST_TOKEN` | 否 | - | 测试专用token |
| `TUSHARE_TEST_POINTS_LEVEL` | 否 | 2000 | 测试积分层级 |

## 测试数据管理

### 数据管理器 (`test_data_manager.py`)

```python
from test_data_manager import get_test_data_manager

# 获取数据管理器
manager = get_test_data_manager()

# 保存测试数据
manager.save_test_data(
    name="daily_data_2024",
    data=dataframe,
    data_type="daily_data",
    expires_days=7
)

# 加载测试数据
cached_data = manager.load_test_data("daily_data_2024")

# 列出可用数据
available = manager.list_available_data()

# 清理过期数据
cleaned = manager.cleanup_expired_data()
```

### 数据缓存策略

- **默认过期**: 7天
- **基础数据**: 30天
- **实时数据**: 3天
- **性能数据**: 1天

## CI/CD集成

### GitHub Actions示例

```yaml
name: Tushare Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]
  schedule:
    - cron: '0 2 * * *'  # 每天凌晨2点运行

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'

    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov pytest-html

    - name: Run unit tests
      env:
        TUSHARE_TOKEN: ${{ secrets.TUSHARE_TOKEN }}
        TUSHARE_POINTS_LEVEL: 2000
      run: |
        python test_runner.py unit --coverage --junit-report

    - name: Run integration tests
      env:
        TUSHARE_TOKEN: ${{ secrets.TUSHARE_TOKEN }}
        TUSHARE_POINTS_LEVEL: 2000
      run: |
        python test_runner.py integration --html-report

    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./reports/coverage.xml
```

## 性能基准

### 响应时间基准

| API类型 | 预期响应时间 | 最大可接受时间 |
|---------|-------------|---------------|
| 股票基础信息 | < 3s | 10s |
| 日线数据 | < 2s | 5s |
| 财务数据 | < 5s | 8s |
| 龙虎榜数据 | < 5s | 10s |
| 打板数据 | < 8s | 15s |

### 内存使用基准

- **单次请求**: < 50MB增长
- **批量处理**: < 200MB总增长
- **并发处理**: 线性内存增长

## 故障排除

### 常见问题

#### 1. Token认证失败
```bash
# 检查token配置
echo $TUSHARE_TOKEN

# 验证token有效性
python -c "import tushare as ts; print(ts.pro_api('$TUSHARE_TOKEN').trade_cal(exchange='SSE', start_date='20240101', end_date='20240101'))"
```

#### 2. 积分权限不足
```bash
# 检查当前积分层级
python -c "
import tushare as ts
pro = ts.pro_api('$TUSHARE_TOKEN')
try:
    pro.limit_list_d(trade_date='20241210')
    print('积分权限充足')
except Exception as e:
    print(f'积分权限不足: {e}')
"
```

#### 3. 测试数据过期
```python
# 清理并重新生成测试数据
from test_data_manager import get_test_data_manager
manager = get_test_data_manager()
manager.cleanup_expired_data()
```

#### 4. 网络连接问题
```python
# 检查网络连接
import requests
response = requests.get('https://api.tushare.pro')
print(f"网络状态: {response.status_code}")
```

### 调试模式

```bash
# 详细输出模式
pytest -v -s --tb=long test_collector_unit.py

# 只运行失败的测试
pytest --lf

# 运行到第一个失败停止
pytest -x

# 并行运行测试
pytest -n auto
```

## 贡献指南

### 添加新测试

1. **遵循命名规范**:
   - 单元测试: `test_<module>_unit.py`
   - 集成测试: `test_integration.py`
   - 性能测试: `test_performance.py`

2. **使用适当标记**:
   ```python
   @pytest.mark.unit
   @pytest.mark.real_data
   @pytest.mark.points_5000
   def test_new_feature(self):
       pass
   ```

3. **添加文档字符串**:
   ```python
   def test_example(self):
       """
       测试示例功能

       验证场景：
       1. 正常情况处理
       2. 异常情况处理
       3. 边界条件验证
       """
   ```

### 测试质量标准

- **覆盖率要求**: > 80%
- **真实数据**: 100%禁止Mock外部系统
- **性能要求**: 满足基准指标
- **错误处理**: 完整的异常场景覆盖

## 报告分析

### 测试报告位置
- **JSON报告**: `reports/test_report_<type>_<timestamp>.json`
- **HTML报告**: `reports/test_report_<type>_<timestamp>.html`
- **覆盖率报告**: `reports/htmlcov/index.html`
- **最新报告**: `reports/latest_test_report_<type>.json`

### 关键指标

```python
# 解析测试报告
import json

with open('reports/latest_test_report_all.json', 'r') as f:
    report = json.load(f)

summary = report['summary']
print(f"成功率: {summary['success_rate']:.1%}")
print(f"总测试数: {summary['total_tests']}")
print(f"执行时间: {report['total_execution_time']:.2f}s")
```

## 许可证

本测试套件遵循与主项目相同的许可证。