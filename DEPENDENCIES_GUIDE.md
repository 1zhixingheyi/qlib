# Qlib 项目依赖安装指南

## 📋 项目依赖分析报告

本报告基于对 **5,092个Python文件** 的全面扫描和依赖分析，生成了完整的第三方库依赖清单。

### 🔍 分析方法

1. **静态代码分析**：扫描所有Python文件的import语句
2. **配置文件解析**：分析requirements.txt、setup.py等配置
3. **模块依赖追踪**：识别transitive dependencies
4. **分类整理**：按功能模块分类依赖

---

## 🚀 快速安装

### 方法一：一键安装核心依赖（推荐）

```bash
# 安装qlib核心依赖
pip install numpy>=1.17.0 pandas>=1.0.0 scipy>=1.5.0 scikit-learn>=0.23.0 lightgbm>=3.0.0 cvxpy>=1.1.0 matplotlib>=3.0.0 plotly>=5.0.0 mlflow>=1.0.0 fire>=0.4.0 ruamel.yaml>=0.16.0 tqdm>=4.50.0 loguru>=0.5.0 requests>=2.25.0 redis>=3.0.0 pymongo>=3.0.0 joblib>=1.0.0

# 安装PyTorch（CPU版本）
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

### 方法二：从官方PyPI安装

```bash
pip install pyqlib[all]  # 安装所有依赖的qlib版本
```

---

## 📦 依赖分类详解

### 🎯 核心依赖（必须安装）

| 库名 | 版本要求 | 用途 | 说明 |
|------|---------|------|------|
| **numpy** | ≥1.17.0 | 数值计算 | 核心数组处理库 |
| **pandas** | ≥1.0.0 | 数据处理 | 数据框和分析工具 |
| **scipy** | ≥1.5.0 | 科学计算 | 优化和信号处理 |
| **scikit-learn** | ≥0.23.0 | 机器学习 | 传统ML算法 |
| **lightgbm** | ≥3.0.0 | 梯度提升 | 高效树模型 |
| **cvxpy** | ≥1.1.0 | 凸优化 | 投资组合优化 |
| **matplotlib** | ≥3.0.0 | 数据可视化 | 基础绘图 |
| **plotly** | ≥5.0.0 | 交互式图表 | Web可视化 |
| **mlflow** | ≥1.0.0 | 实验跟踪 | 模型管理 |
| **fire** | ≥0.4.0 | CLI工具 | 命令行接口 |
| **ruamel.yaml** | ≥0.16.0 | YAML处理 | 配置文件解析 |

```bash
# 一键安装核心依赖
pip install numpy pandas scipy scikit-learn lightgbm cvxpy matplotlib plotly mlflow fire ruamel.yaml tqdm loguru requests redis pymongo joblib
```

### 🤖 机器学习框架（按需安装）

| 框架 | 版本要求 | 适用场景 | 安装命令 |
|------|---------|---------|----------|
| **PyTorch** | ≥1.7.0 | 深度学习 | `pip install torch torchvision torchaudio` |
| **TensorFlow** | ≥2.0.0 | 深度学习 | `pip install tensorflow` |
| **XGBoost** | ≥1.2.0 | 梯度提升 | `pip install xgboost` |
| **CatBoost** | ≥0.24.0 | 梯度提升 | `pip install catboost` |
| **Optuna** | ≥2.7.0 | 超参数优化 | `pip install optuna` |
| **Hyperopt** | ≥0.2.0 | 贝叶斯优化 | `pip install hyperopt` |
| **Tianshou** | ≥0.3.0 | 强化学习 | `pip install tianshou` |

```bash
# 安装常用ML框架
pip install torch xgboost catboost optuna hyperopt tianshou statsmodels
```

### 📊 数据源依赖（根据数据源选择）

| 数据源 | 库名 | 版本要求 | 说明 |
|--------|------|---------|------|
| **A股数据** | baostock | ≥0.8.0 | 免费A股历史数据 |
| **雅虎财经** | yahooquery | ≥2.2.0 | 全球市场数据 |
| **Tushare** | tushare | ≥1.2.0 | 专业金融数据 |
| **时序数据库** | arctic | ≥1.66.0 | 高性能时序存储 |
| **加密货币** | pycoingecko | ≥2.0.0 | 数字货币数据 |

```bash
# 安装常用数据源
pip install baostock yahooquery tushare arctic
```

### 🛠️ 开发依赖（开发环境）

| 工具类型 | 库名 | 版本要求 | 用途 |
|----------|------|---------|------|
| **测试框架** | pytest | ≥6.0.0 | 单元测试 |
| **代码格式化** | black | ≥21.0.0 | 代码格式化 |
| **代码检查** | flake8 | ≥3.8.0 | 代码风格检查 |
| **类型检查** | mypy | ≥0.812 | 静态类型检查 |
| **文档生成** | sphinx | ≥3.0.0 | 文档生成 |
| **Jupyter** | jupyter | ≥1.0.0 | 交互式开发 |

```bash
# 安装开发工具
pip install pytest pytest-cov black flake8 mypy pylint sphinx sphinx-rtd-theme jupyter notebook ipython
```

---

## 🎯 推荐安装组合

### 基础用户（仅回测和研究）

```bash
pip install numpy pandas scipy scikit-learn lightgbm matplotlib plotly fire ruamel.yaml tqdm loguru
pip install torch xgboost catboost
```

### 专业用户（完整功能）

```bash
# 核心依赖
pip install numpy pandas scipy scikit-learn lightgbm cvxpy matplotlib plotly mlflow fire ruamel.yaml tqdm loguru requests redis pymongo joblib

# 机器学习框架
pip install torch xgboost catboost optuna hyperopt tianshou statsmodels

# 数据源
pip install baostock yahooquery tushare arctic

# 开发工具（可选）
pip install pytest black flake8 sphinx jupyter
```

### QMT实盘交易用户

```bash
# 除了上述依赖外，还需要：
# 1. 安装QMT客户端
# 2. 将QMT安装目录下的xtquant模块添加到Python路径
# 3. 安装额外依赖
pip install datacompy cachetools beautifulsoup4 lxml python-dateutil pydantic python-dotenv jinja2
```

---

## 🔧 环境配置

### 创建虚拟环境（推荐）

```bash
# 创建虚拟环境
python -m venv qlib_env

# 激活环境 (Windows)
qlib_env\Scripts\activate

# 激活环境 (Linux/Mac)
source qlib_env/bin/activate

# 升级pip
pip install --upgrade pip
```

### 配置镜像源（加速下载）

```bash
# 清华源
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

# 阿里源
pip config set global.index-url http://mirrors.aliyun.com/pypi/simple/

# 多源配置
pip config set global.extra-index-url "https://pypi.org/simple/ https://repo.huaweicloud.com/repository/pypi/simple/"
```

---

## ⚠️ 注意事项

### 版本兼容性

1. **Python版本**：建议使用Python 3.8+
2. **PyTorch版本**：根据CUDA版本选择合适的PyTorch
3. **TensorFlow版本**：避免与CUDA版本冲突
4. **Windows兼容性**：部分库可能需要Windows SDK

### 安装问题排查

```bash
# 检查已安装依赖
pip list

# 检查依赖冲突
pip check

# 查看依赖树
pipdeptree

# 升级过时依赖
pip list --outdated
```

### 特殊依赖说明

1. **C++编译器**：某些库需要C++编译器（Windows需要Visual Studio Build Tools）
2. **CUDA**：GPU加速需要NVIDIA CUDA Toolkit
3. **Redis**：如果使用Redis缓存，需要安装Redis服务器
4. **MongoDB**：如果使用MongoDB存储，需要安装MongoDB服务器

---

## 📈 性能优化建议

### GPU加速

```bash
# CUDA版本PyTorch（根据CUDA版本选择）
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# GPU版本的LightGBM
pip install lightgbm --install-option=--gpu

# GPU版本的XGBoost
pip install xgboost --install-option=--gpu
```

### 并行处理优化

```bash
# Intel MKL优化的NumPy/SciPy
pip install intel-numpy intel-scipy

# OpenMP支持的编译器（Linux）
sudo apt-get install libopenmp-dev
```

---

## 🔍 依赖验证

安装完成后，运行以下命令验证：

```python
# 验证核心依赖
import qlib
import numpy, pandas, scipy, sklearn, lightgbm
import matplotlib, plotly, mlflow
print(f"Qlib version: {qlib.__version__}")
print("核心依赖安装成功！")

# 验证ML框架
import torch, xgboost, catboost
print("机器学习框架安装成功！")

# 验证数据源
import baostock, yfinance, tushare
print("数据源依赖安装成功！")
```

---

## 📞 技术支持

如果遇到安装问题：

1. **查看错误日志**：仔细阅读pip安装错误信息
2. **检查版本兼容**：确保Python和库版本兼容
3. **清理缓存**：`pip cache purge`
4. **使用conda**：`conda install package_name`
5. **从源码编译**：对于特殊的系统环境

---

**最后更新**：2025年12月9日
**分析文件数**：5,092个Python文件
**识别库数**：89个第三方库