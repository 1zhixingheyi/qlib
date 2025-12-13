# Pytest配置迁移映射表

## 传统 ini 配置 → pyproject.toml 配置

### 基础配置映射

| pytest.ini | pyproject.toml | 说明 |
|-------------|---------------|------|
| `[pytest]` | `[tool.pytest.ini_options]` | 配置节名称 |
| `minversion = 6.0` | `minversion = "6.0"` | pytest最小版本 |
| `testpaths = .` | `testpaths = ["."]` | 测试搜索路径 |
| `python_files = test_*.py` | `python_files = ["test_*.py"]` | 测试文件模式 |
| `addopts = -v --tb=short` | `addopts = ["-v", "--tb=short"]` | 命令行选项 |

### 标记配置映射

**pytest.ini**:
```ini
[pytest]
markers =
    unit: 单元测试
    slow: 慢速测试
    real_data: 真实数据测试
```

**pyproject.toml**:
```toml
[tool.pytest.ini_options]
markers = [
    "unit: 单元测试",
    "slow: 慢速测试",
    "real_data: 真实数据测试"
]
```

### 路径配置映射

**pytest.ini**:
```ini
[pytest]
pythonpath = scripts
          scripts/data_collector
```

**pyproject.toml**:
```toml
[tool.pytest.ini_options]
pythonpath = [
    "scripts",
    "scripts/data_collector"
]
```

## 实际使用示例

### 1. 运行特定标记的测试

**命令完全相同**:
```bash
# 使用新配置运行
pytest -m "unit and real_data"
pytest -m "not slow"
pytest -m "tushare or akshare"
```

### 2. 使用配置的选项

**自动应用配置**:
```bash
# pyproject.toml 中的 addopts 会自动应用
pytest  # 等同于 pytest -v --tb=short --color=yes --durations=10 --strict-markers
```

### 3. 覆盖率集成

**pyproject.toml 配置**:
```toml
[tool.coverage.run]
source = ["qlib", "scripts/data_collector"]
parallel = true

[tool.coverage.report]
show_missing = true
```

**使用命令**:
```bash
# 覆盖率配置自动应用
pytest --cov
pytest --cov-report=html
```

## 迁移验证

### 验证配置加载
```bash
# 显示加载的配置
pytest --version
pytest --collect-only -q

# 显示应用的选项
pytest --debug-config
```

### 验证具体功能
```bash
# 测试标记系统
pytest -m "tushare" --collect-only

# 测试路径配置
pytest scripts/data_collector/tests/ --collect-only

# 测试警告过滤
pytest scripts/data_collector/tests/tushare/ -v
```

## 优势对比

### 传统 pytest.ini 缺点
- 配置分散，难以管理
- 不支持列表等复杂数据结构
- 功能相对有限
- 与其他工具配置不统一

### pyproject.toml 优势
- **统一管理**: 所有工具配置在一个文件
- **类型安全**: TOML支持更丰富的数据类型
- **标准化**: 遵循PEP 518等现代Python标准
- **工具链集成**: 与pip、poetry等工具无缝集成
- **IDE支持**: 更好的IDE支持和语法高亮

## 配置继承和覆盖

### 目录结构中的配置优先级
```
qlib/
├── pyproject.toml              # 项目级配置
├── scripts/
│   └── data_collector/
│       └── tests/
│           ├── pyproject.toml  # 可选的子目录配置（会覆盖父级）
│           └── conftest.py     # 测试配置和fixtures
└── tests/
    └── conftest.py
```

### 动态配置示例
```toml
# pyproject.toml
[tool.pytest.ini_options]
# 基础配置
addopts = ["-v"]

# 根据环境变量动态配置
# 可以通过 conftest.py 中的 pytest_configure 钩子进一步定制
```

## 最佳实践建议

1. **统一使用 pyproject.toml**: 删除所有 pytest.ini 文件
2. **保持配置简洁**: 只配置必要的选项
3. **使用 conftest.py**: 处理动态配置和复杂逻辑
4. **版本控制**: 将 pyproject.toml 纳入版本控制
5. **文档化**: 为复杂配置添加注释说明

这种迁移不仅保持了所有原有功能，还提供了更好的可维护性和扩展性。