# AKShare测试套件目录结构

## 优化后的目录组织

`✶ Insight ─────────────────────────────────────`
目录结构优化要点：
- **模块化组织**：将AKShare相关测试集中在独立目录
- **便于维护**：清晰的文件分类和职责分离
- **可扩展性**：支持添加更多数据源的测试模块
- **入口统一**：提供多种方式的测试入口
`─────────────────────────────────────────────────`

## 目录结构

```
scripts/data_collector/tests/
├── akshare/                              # AKShare测试模块 ✨
│   ├── __init__.py                      # 模块初始化
│   ├── conftest.py                      # 测试配置和共享fixture
│   ├── run_akshare_tests.py            # AKShare专用测试运行器
│   ├── AKSHARE_TEST_GUIDE.md           # 详细使用指南
│   ├── test_collector_unit.py          # 单元测试
│   ├── test_collector_comprehensive.py  # 完整功能测试
│   ├── test_integration_real.py        # 真实数据集成测试
│   ├── test_performance_benchmark.py   # 性能基准测试
│   └── test_integration.py             # 通用集成测试
│
├── qmt/                                 # QMT测试模块
│   ├── conftest.py
│   ├── run_qmt_tests.py
│   ├── test_collector_unit.py
│   └── test_integration.py
│
├── tushare/                             # Tushare测试模块
│   ├── __init__.py
│   ├── conftest.py
│   └── [多个测试文件...]
│
├── run_akshare_tests.py                # 统一测试入口 ⭐
├── pytest.ini                          # 全局pytest配置
├── logs/                                # 测试日志目录
└── [其他共享测试文件...]
```

## 使用方式

### 方式1：从tests目录运行（推荐）
```bash
cd scripts/data_collector/tests
python run_akshare_tests.py --check
python run_akshare_tests.py --quick
python run_akshare_tests.py --unit
```

### 方式2：直接进入akshare目录运行
```bash
cd scripts/data_collector/tests/akshare
python run_akshare_tests.py --check
python run_akshare_tests.py --quick
```

### 方式3：使用pytest直接运行
```bash
cd scripts/data_collector/tests
pytest akshare/ -m unit -v
pytest akshare/test_collector_unit.py -v
```

## 优势

### 1. 模块化组织
- **清晰分离**：每个数据源的测试独立管理
- **减少冲突**：不同数据源的配置和依赖隔离
- **便于维护**：修改某个数据源不影响其他模块

### 2. 入口灵活性
- **统一入口**：`tests/run_akshare_tests.py` 提供便捷访问
- **直接访问**：`akshare/run_akshare_tests.py` 提供专门功能
- **pytest原生**：支持标准pytest命令和工作流

### 3. 可扩展性
- **新数据源**：可轻松添加新的测试目录（如`baostock/`, `yahoo/`等）
- **共享配置**：`conftest.py`提供通用的测试配置
- **独立演进**：每个模块可独立开发测试用例

### 4. CI/CD友好
- **路径清晰**：CI脚本中的路径引用更加明确
- **并行执行**：不同模块可以并行运行测试
- **独立报告**：每个模块可生成独立的测试报告

## 最佳实践

### 文件命名规范
- **测试运行器**：`run_[module]_tests.py`
- **单元测试**：`test_[module]_unit.py`
- **集成测试**：`test_[module]_integration.py`
- **性能测试**：`test_[module]_performance.py`
- **配置文件**：`conftest.py` (共享配置)

### 目录创建规范
```bash
# 添加新的数据源测试模块
mkdir tests/new_datasource/
cd tests/new_datasource/
touch __init__.py conftest.py run_new_datasource_tests.py
```

### 路径引用规范
```python
# 在测试运行器中正确引用路径
CUR_DIR = Path(__file__).resolve().parent.parent  # tests目录
PROJECT_ROOT = CUR_DIR.parent.parent  # qlib目录
```

## 迁移说明

### 从旧结构迁移
1. **保持兼容性**：原`tests/`目录下的入口脚本继续有效
2. **逐步迁移**：可以逐步将特定数据源的测试移动到独立目录
3. **文档更新**：更新相关文档和README

### CI/CD更新
```yaml
# GitHub Actions示例
- name: Run AKShare Tests
  run: |
    cd scripts/data_collector/tests
    python run_akshare_tests.py --all

# 或直接运行
- name: Run AKShare Tests
  run: |
    cd scripts/data_collector/tests/akshare
    python run_akshare_tests.py --all
```

## 总结

新的目录结构提供了：
- ✅ **更好的组织性**：模块化、清晰的文件分类
- ✅ **更强的可维护性**：独立模块、减少耦合
- ✅ **更高的灵活性**：多种使用方式、易于扩展
- ✅ **更好的可读性**：直观的目录结构、明确的职责

这样的组织方式使得测试套件更加专业、易维护，为后续添加更多数据源测试奠定了良好的基础。

---

**更新时间**：2025-01-10
**维护者**：Claude Code Assistant