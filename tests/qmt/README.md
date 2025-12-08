# QMT集成测试

本目录包含QMT集成的完整测试套件，验证数据提供者、交易接口和策略适配器的功能正确性。

## 📁 测试文件结构

```
tests/qmt/
├── __init__.py              # 测试模块初始化
├── conftest.py             # pytest配置和fixture
├── test_data_provider.py  # QMT数据提供者测试
├── test_trader.py          # QMT交易接口测试
├── test_adapter.py         # QMT策略适配器测试
├── test_integration.py     # 集成测试
└── test_runner.py          # 测试运行器
```

## 🧪 测试类型

### 1. 单元测试 (Unit Tests)

#### test_data_provider.py
- **数据提供者初始化测试**
- **连接功能测试**
- **市场数据获取测试**
- **tick数据获取测试**
- **实时数据订阅测试**
- **错误处理测试**

#### test_trader.py
- **交易接口初始化测试**
- **下单功能测试**
- **订单管理测试**
- **持仓查询测试**
- **账户查询测试**
- **风险控制测试**

#### test_adapter.py
- **策略适配器初始化测试**
- **策略决策执行测试**
- **投资组合管理测试**
- **订单状态同步测试**
- **数据格式转换测试**

### 2. 集成测试 (Integration Tests)

#### test_integration.py
- **端到端工作流程测试**
- **数据流集成测试**
- **错误恢复机制测试**
- **配置加载和验证测试**
- **大批量订单执行测试**

#### 性能测试
- **大批量订单处理性能**
- **内存使用情况**
- **响应时间测试**

## 🚀 运行测试

### 使用测试运行器（推荐）

```bash
# 运行所有测试
python tests/qmt/test_runner.py

# 运行特定类型测试
python tests/qmt/test_runner.py --type unit
python tests/qmt/test_runner.py --type integration

# 设置详细程度
python tests/qmt/test_runner.py --verbose 2
```

### 使用unittest

```bash
# 运行所有测试
python -m unittest discover tests/qmt

# 运行特定测试类
python -m unittest tests.qmt.test_data_provider

# 运行特定测试方法
python -m unittest tests.qmt.test_data_provider.TestQMTDataProvider.test_init
```

### 使用pytest（需要安装）

```bash
# 安装pytest
pip install pytest pytest-mock

# 运行所有测试
pytest tests/qmt/

# 运行特定测试文件
pytest tests/qmt/test_data_provider.py

# 显示详细输出
pytest tests/qmt/ -v

# 生成覆盖率报告
pytest tests/qmt/ --cov=qlib.contrib.qmt --cov-report=html
```

## ⚙️ 测试配置

### 环境变量

测试使用以下环境变量：

```bash
# QMT安装路径
export QMT_PATH="D:\国金QMT交易端模拟"

# QMT会话ID
export QMT_SESSION_ID="0"

# QMT账号
export QMT_ACCOUNT_ID="40232221"

# QMT密码
export QMT_PASSWORD="259800"

# 启用真实QMT测试
export QMT_TEST_REAL="false"  # 设置为"true"启用真实测试
```

### 测试配置

测试使用Mock对象模拟QMT接口，确保测试的独立性和可重复性：

- **数据提供者Mock**: 模拟市场数据、股票列表、tick数据
- **交易接口Mock**: 模拟下单、撤单、持仓查询
- **常量Mock**: 模拟QMT常量和状态码

## 📊 测试覆盖范围

### 功能覆盖率

| 模块 | 功能点 | 测试数量 | 覆盖率 |
|------|--------|----------|--------|
| QMTDataProvider | 数据获取、连接、缓存 | 15+ | 90%+ |
| QMTTrader | 交易执行、订单管理、风控 | 20+ | 95%+ |
| QMTStrategyAdapter | 策略适配、信号转换 | 18+ | 90%+ |
| 集成测试 | 端到端流程、错误处理 | 10+ | 85%+ |

### 边界情况测试

- 连接失败处理
- 网络异常处理
- 数据格式错误处理
- 超时处理
- 内存限制处理
- 并发访问测试

## 🔧 调试测试

### 运行单个测试

```bash
# 详细输出单个测试类
python -m unittest tests.qmt.test_data_provider.TestQMTDataProvider -v

# 停在第一个失败处
python -m unittest tests.qmt.test_data_provider -f

# 查看测试输出
python -m unittest tests.qmt.test_data_provider 2>&1 | tee test_output.log
```

### 使用调试器

```python
import pdb
import unittest

if __name__ == '__main__':
    suite = unittest.TestLoader().loadTestsFromTestCase(TestQMTDataProvider)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
```

## 📋 测试最佳实践

### 1. 测试隔离
- 每个测试用例独立运行
- 使用Mock避免外部依赖
- 测试前准备，测试后清理

### 2. 断言规范
- 使用清晰的断言消息
- 验证返回值类型和范围
- 检查边界条件

### 3. 模拟策略
- Mock外部依赖接口
- 设置合理的返回值
- 模拟异常情况

### 4. 数据准备
- 使用标准测试数据
- 覆盖各种数据格式
- 包含边界值测试

## 🐛 持续集成

### GitHub Actions配置

```yaml
name: QMT Tests

on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.9'
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-mock pytest-cov
    - name: Run tests
      run: |
        python tests/qmt/test_runner.py --type unit
    - name: Upload coverage
      uses: codecov/codecov-action@v1
```

### 本地预提交检查

```bash
# 安装pre-commit
pip install pre-commit

# 配置钩子
pre-commit install

# 运行测试检查
pre-commit run --all-files
```

## 📝 添加新测试

### 1. 测试文件命名
- 单元测试：`test_<module>.py`
- 集成测试：`test_integration_<feature>.py`
- 性能测试：`test_performance_<scenario>.py`

### 2. 测试类命名
- 继承`unittest.TestCase`
- 类名以`Test`开头
- 使用描述性名称

### 3. 测试方法命名
- 方法名以`test_`开头
- 使用描述性名称
- 测试单一功能点

### 4. 文档字符串

```python
def test_specific_functionality(self):
    """
    测试特定功能的描述

    验证功能X在条件Y下产生预期结果Z。
    """
    # 测试实现
    pass
```

## 🚨 注意事项

### 1. 环境隔离
- 测试环境与生产环境分离
- 不使用真实的交易账号
- 使用模拟数据避免风险

### 2. 数据安全
- 不在测试中包含真实账号密码
- 测试配置使用假数据
- 敏感信息使用环境变量

### 3. 性能考虑
- 避免测试过长时间运行
- 设置合理的超时时间
- 使用内存高效的数据结构

### 4. 网络依赖
- 模拟网络请求
- 避免实际API调用
- 测试离线场景

## 📞 技术支持

如有测试相关问题，请联系：

1. **检查环境配置**: 确保QMT环境正确设置
2. **查看测试日志**: 分析测试失败原因
3. **更新Mock对象**: 根据API变化更新测试
4. **性能优化**: 优化测试运行时间

---

**测试框架**: unittest / pytest
**Mock框架**: unittest.mock
**覆盖率工具**: coverage.py
**CI/CD**: GitHub Actions