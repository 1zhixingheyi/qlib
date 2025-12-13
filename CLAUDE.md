# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview | 项目概览

**Qlib (量化投资平台)** 是微软开源的AI导向量化投资平台，旨在通过AI技术在量化投资中实现潜力、赋能研究和创造价值。它支持多种机器学习范式，包括监督学习、市场动态建模和强化学习。

Qlib (Quantitative Investment Platform) is Microsoft's open-source AI-oriented quantitative investment platform that aims to realize the potential, empower research, and create value using AI technologies in quantitative investment. It supports diverse machine learning paradigms including supervised learning, market dynamics modeling, and reinforcement learning.

## Development Environment Setup | 开发环境设置

### Installation | 安装
```bash
# Install from source for development | 从源码安装开发版本
pip install -e .[dev]

# Install all optional dependencies | 安装所有可选依赖
make all  # or pip install -e .[pywinpty,dev,lint,docs,package,test,analysis,rl]

# For first-time setup, build C++ extensions | 首次设置时构建C++扩展
make prerequisite
```

### Common Development Commands | 常用开发命令

#### Testing and Quality Assurance | 测试和质量保证
```bash
# Run all tests | 运行所有测试
cd tests && python -m pytest . -m "not slow" --durations=0

# Code linting and formatting | 代码检查和格式化
make black          # Check code formatting with Black | 使用Black检查代码格式
make pylint         # Run Pylint code analysis | 运行Pylint代码分析
make flake8         # Run Flake8 linting | 运行Flake8代码检查
make mypy          # Run MyPy type checking | 运行MyPy类型检查
make nbqa          # Check Jupyter notebooks | 检查Jupyter笔记本
make nbconvert     # Execute and validate notebooks (requires data) | 执行并验证笔记本（需要数据）

# Full lint check | 完整代码检查
make lint          # Run all linting tools | 运行所有代码检查工具
```

#### Build and Package | 构建和打包
```bash
# Build the package | 构建包
make build         # Build wheel package | 构建wheel包
make upload        # Upload to PyPI | 上传到PyPI

# Documentation | 文档
make docs-gen      # Generate HTML documentation with Sphinx | 使用Sphinx生成HTML文档
```


#### Data Management | 数据管理
```bash
# Download sample data for testing | 下载测试用样本数据
python scripts/get_data.py qlib_data --name qlib_data_simple --target_dir E:/Database/.qlib/qlib_data/cn_data --interval 1d --region cn

# Check data health | 检查数据健康状况
python scripts/check_data_health.py check_data --qlib_dir E:/Database/.qlib/qlib_data/cn_data
```

### Running Workflows | 运行工作流

#### Quick Start with qrun | 使用qrun快速开始
```bash
# Run LightGBM benchmark example | 运行LightGBM基准示例
cd examples  # Avoid running under qlib directory | 避免在qlib目录下运行
qrun benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml

# Debug mode | 调试模式
python -m pdb qlib/cli/run.py examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml
```

#### Running Multiple Models | 运行多个模型
```bash
# Run specific models | 运行指定模型
python examples/run_all_model.py run --models=lightgbm

# Run all models for 10 iterations | 运行所有模型10次迭代
python examples/run_all_model.py run 10
```

## Architecture Overview | 架构概览

Qlib follows a modular, loosely-coupled architecture design | Qlib遵循模块化、松耦合架构设计:

### Core Components | 核心组件
- **Data Layer** (`qlib/data/`): Data processing, feature engineering, and caching | 数据处理、特征工程和缓存
- **Model Layer** (`qlib/model/`): ML model training, evaluation, and prediction | 机器学习模型训练、评估和预测
- **Strategy Layer** (`qlib/strategy/`): Trading strategy definitions and implementations | 交易策略定义和实现
- **Backtest Layer** (`qlib/backtest/`): Complete backtesting framework with execution simulation | 完整的回测框架和执行模拟
- **Workflow Layer** (`qlib/workflow/`): Experiment management and result tracking | 实验管理和结果跟踪

### Key Architectural Patterns | 关键架构模式
- **Provider Pattern**: Pluggable data sources and providers | 插件化数据源和提供者模式
- **Expression System**: Feature engineering through composable expressions | 通过可组合表达式进行特征工程
- **Strategy Pattern**: Extensible trading strategies and executors | 可扩展的交易策略和执行器模式
- **Experiment Management**: MLflow-based experiment tracking | 基于MLflow的实验跟踪

### Important Base Classes | 重要基类
- `qlib.data.dataset.DataHandlerLP`: Main data processing handler | 主要数据处理处理器
- `qlib.model.base.Model`: Base model interface | 基础模型接口
- `qlib.strategy.base.BaseStrategy`: Trading strategy base class | 交易策略基类
- `qlib.backtest.executor.BaseExecutor`: Trade execution interface | 交易执行接口
- `qlib.workflow.record.Recorder`: Experiment result management | 实验结果管理

## Working with Data | 数据处理

### Data Initialization | 数据初始化
```python
import qlib
from qlib.constant import REG_CN

# Initialize Qlib | 初始化Qlib
qlib.init(provider_uri="E:/Database/.qlib/qlib_data/cn_data", region=REG_CN)
```

### Data Sources and Formats | 数据源和格式
- Primary data format: Binary-optimized format for performance | 主要数据格式：为性能优化的二进制格式
- Supports CSV conversion via `scripts/dump_bin.py` | 支持通过`scripts/dump_bin.py`进行CSV转换
- Point-in-Time (PIT) data support for handling data revisions | 点在时(PIT)数据支持，处理数据修订
- Multi-frequency data (daily, 1min, etc.) | 多频率数据（日频、1分钟等）

### Feature Engineering | 特征工程
Features are defined using expressions | 特征通过表达式定义:
```python
fields = ['$close', '$volume', 'Ref($close, 1)', 'Mean($close, 3)', '$high-$low']
```

## Model Development | 模型开发

### Supported Model Types | 支持的模型类型
- Traditional ML: LightGBM, XGBoost, CatBoost, Linear models | 传统机器学习：LightGBM、XGBoost、CatBoost、线性模型
- Deep Learning: LSTM, GRU, Transformer, TabNet, GATs, etc. | 深度学习：LSTM、GRU、Transformer、TabNet、GATs等
- Advanced: Double Ensemble, ADARNN, HIST, TRA, TCTS, etc. | 高级模型：Double Ensemble、ADARNN、HIST、TRA、TCTS等

### Adding New Models | 添加新模型
1. Inherit from `qlib.contrib.model.pytorch_utils.PytorchModel` or `qlib.model.base.Model` | 继承自`PytorchModel`或`Model`
2. Implement `fit()`, `predict()`, and required interface methods | 实现`fit()`、`predict()`和必需的接口方法
3. Add model configuration in `examples/benchmarks/` | 在`examples/benchmarks/`中添加模型配置

## Testing Strategy | 测试策略

### Test Structure | 测试结构
- Unit tests: `tests/` directory organized by module | 单元测试：按模块组织在`tests/`目录
- Integration tests: `test_contrib_workflow.py`, `test_all_pipeline.py` | 集成测试
- Performance tests: Marked with `@pytest.mark.slow` | 性能测试：标记为`@pytest.mark.slow`
- Data tests: Validate data loading and processing | 数据测试：验证数据加载和处理

### Running Specific Tests | 运行特定测试
```bash
# Run tests for specific module | 运行特定模块的测试
python -m pytest tests/backtest/ -v

# Run specific test file | 运行特定测试文件
python -m pytest tests/test_workflow.py::TestWorkflow::test_run_workflow

# Run with coverage | 运行覆盖率测试
python -m pytest --cov=qlib tests/
```

## Configuration Management | 配置管理

### Workflow Configurations | 工作流配置
- Located in `examples/benchmarks/*/workflow_config_*.yaml` | 位于`examples/benchmarks/*/workflow_config_*.yaml`
- Define data, model, and backtest parameters | 定义数据、模型和回测参数
- Support inheritance and template patterns | 支持继承和模板模式

### Environment Configuration | 环境配置
- `qlib/contrib/config.py`: Default configurations | 默认配置
- `E:/Database/.qlib/config.json`: User-specific overrides | 用户特定覆盖配置
- Environment variables for data paths and regions | 数据路径和区域的环境变量

## Performance Considerations | 性能考虑

### Data Performance | 数据性能
- Use Expression Cache for repeated feature calculations | 使用表达式缓存进行重复特征计算
- Enable Dataset Cache for large datasets | 为大数据集启用数据集缓存
- Consider offline mode for development, online mode for production | 开发考虑离线模式，生产考虑在线模式

### Model Training | 模型训练
- LightGBM is generally fastest for baseline models | LightGBM通常是基线模型中最快的
- Use GPU acceleration for deep learning models | 深度学习模型使用GPU加速
- Consider parallel training for multiple experiments | 多个实验考虑并行训练

## Development Best Practices | 开发最佳实践

### Code Organization | 代码组织
- Follow the existing module structure | 遵循现有模块结构
- Use type hints where possible | 尽可能使用类型提示
- Add comprehensive docstrings | 添加全面的文档字符串
- Include tests with new functionality | 新功能包含测试

#### Code Style Guidelines | 代码风格指南
- **Line Length**: Maximum 120 characters per line | 行长度：每行最多120字符
- **Import Order**: Standard library, third-party, local imports | 导入顺序：标准库、第三方库、本地导入
- **Naming Conventions**: Follow PEP 8 for Python code | 命名规范：Python代码遵循PEP 8
- **Documentation**: Use docstrings for all public functions and classes | 文档：所有公共函数和类使用docstring

#### Project Structure Standards | 项目结构标准
```
qlib/
├── data/           # Data processing components | 数据处理组件
├── model/          # Model interfaces and base classes | 模型接口和基类
├── backtest/       # Backtesting framework | 回测框架
├── strategy/       # Trading strategies | 交易策略
├── contrib/        # Contributed models and tools | 贡献的模型和工具
└── workflow/       # Experiment management | 实验管理
```

#### File Naming Conventions | 文件命名规范
- Python files: `snake_case.py` (e.g., `data_handler.py`) | Python文件：`snake_case.py`
- Configuration files: `kebab-case.yaml` (e.g., `workflow-config.yaml`) | 配置文件：`kebab-case.yaml`
- Use descriptive names that clearly indicate purpose | 使用描述性名称，清楚表明用途

#### Documentation Standards | 文档规范
- Use README-style documentation for project overview | 项目概览使用README风格文档
- API documentation follows Google docstring format | API文档遵循Google docstring格式
- Include example usage in docstrings | docstring中包含使用示例
- Maintain changelog for version updates | 维护版本更新的变更日志

#### Testing Standards | 测试规范
- Unit tests should be independent and fast | 单元测试应该独立且快速
- Use descriptive test names that explain what is being tested | 使用描述性测试名称，说明测试内容
- Mock external dependencies in tests | 在测试中模拟外部依赖
- Maintain test coverage above 80% | 保持测试覆盖率在80%以上

#### Code Review Guidelines | 代码审查指南
- All code changes require peer review | 所有代码变更需要同行审查
- Focus on logic, performance, and security | 重点关注逻辑、性能和安全性
- Ensure backward compatibility for public APIs | 确保公共API的向后兼容性
- Verify documentation updates with code changes | 验证文档更新与代码变更同步

### Contributions | 贡献
- Models: Add to `qlib/contrib/model/` with benchmark config | 模型：添加到`qlib/contrib/model/`并附带基准配置
- Data handlers: Implement `DataHandlerLP` interface | 数据处理器：实现`DataHandlerLP`接口
- Strategies: Extend `BaseStrategy` with backtest validation | 策略：扩展`BaseStrategy`并进行回测验证
- Documentation: Update relevant sections in `docs/` | 文档：更新`docs/`中的相关部分

### Debugging Tips | 调试技巧
- Use `qrun` with debug mode for workflow issues | 工作流问题使用`qrun`的调试模式
- Check data health with `scripts/check_data_health.py` | 使用`scripts/check_data_health.py`检查数据健康状况
- Enable MLflow UI for experiment tracking | 启用MLflow UI进行实验跟踪
- Use `python -m pdb` for step-through debugging | 使用`python -m pdb`进行单步调试

## Common Issues and Solutions | 常见问题和解决方案

### Installation Problems | 安装问题
- Missing C++ compiler for extensions: Install build tools | 扩展缺少C++编译器：安装构建工具
- LightGBM on macOS: `brew install libomp` before installation | macOS上的LightGBM：安装前运行`brew install libomp`
- PyTorch compatibility: Match CUDA versions for GPU support | PyTorch兼容性：匹配CUDA版本以支持GPU

### Data Issues | 数据问题
- Missing data files: Run data download scripts | 数据文件缺失：运行数据下载脚本
- Corrupted cache: Clear `E:/Database/.qlib/` and rebuild | 缓存损坏：清理`E:/Database/.qlib/`并重建
- Memory issues: Use data chunking or reduce timeframe | 内存问题：使用数据分块或减少时间范围

### Performance Issues | 性能问题
- Slow data loading: Enable caching, check disk I/O | 数据加载慢：启用缓存，检查磁盘I/O
- Memory usage: Monitor with `htop`/`top`, reduce batch sizes | 内存使用：用`htop`/`top`监控，减少批次大小
- Model training: Consider data parallelism or smaller models | 模型训练：考虑数据并行或更小模型

## Additional Guidelines | 补充指南

### Documentation Organization | 文档组织
- Custom documentation should be placed in `docs_custom/` directory | 自定义相关文档放在docs_custom/目录
- Follow the existing documentation structure for consistency | 为保持一致性，遵循现有文档结构
- Use Markdown format with proper headers and tables | 使用带有适当标题和表格的Markdown格式

### Security Considerations | 安全考虑
- Never commit sensitive data (API keys, passwords) | 永远不要提交敏感数据（API密钥、密码）
- Use environment variables for configuration | 使用环境变量进行配置
- Regular security audits for dependencies | 定期对依赖项进行安全审计

### Performance Optimization | 性能优化
- Profile code before optimization | 在优化之前分析代码性能
- Use vectorized operations with NumPy/Pandas | 在NumPy/Pandas中使用向量化操作
- Implement caching for expensive computations | 为昂贵计算实现缓存
- Monitor memory usage in data processing | 在数据处理中监控内存使用
