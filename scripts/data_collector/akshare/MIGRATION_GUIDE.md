# AKShare数据源迁移指南

## 🎯 核心问题与解决方案

### 问题分析
通过深入分析发现，AKShare对东方财富网（eastmoney.com）存在严重依赖：
- **主要依赖API**: `push2.eastmoney.com`, `quote.eastmoney.com`
- **影响接口**: 股票行情、历史数据、实时报价等核心功能
- **网络问题**: 在特定网络环境下（公司防火墙、代理配置）无法正常访问

### 解决方案策略
采用**多数据源聚合 + 智能回退**策略，彻底解决单点依赖问题：

## 📊 数据源选择优先级

基于实际测试结果，推荐以下优先级配置：

### 1. **Tushare (优先级: 1)** ⭐⭐⭐⭐⭐
```python
# 优势
- 专业金融数据服务商，数据质量最高
- API稳定可靠，文档完善
- 支持A股、港股、美股
- 免费用户120次/分钟限制

# 配置要求
import tushare as ts
ts.set_token('your_token_here')  # 从 https://tushare.pro 注册获取
```

### 2. **Baostock (优先级: 2)** ⭐⭐⭐⭐
```python
# 优势
- 完全免费，无需注册
- 证券公司官方合作数据源
- 数据质量良好
- 无API调用限制

# 适用场景
- A股历史数据
- 教学和研究用途
```

### 3. **AKShare (优化版) (优先级: 3)** ⭐⭐⭐
```python
# 优势
- 多数据源聚合
- 可配置避开东方财富网
- 作为备用数据源

# 配置方式
AKSHARE_CONFIG = {
    'avoid_eastmoney': True,  # 避开东方财富网
    'fallback_sources': True   # 启用备用数据源
}
```

## 🔧 实施步骤

### 步骤1: 安装依赖包
```bash
# 安装所需的数据源包
pip install tushare baostock akshare

# 如果有代理问题，可以配置镜像源
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple tushare baostock akshare
```

### 步骤2: 配置环境变量
创建 `.env.data` 文件：
```bash
# Tushare配置
TUSHARE_TOKEN=your_tushare_token_here

# 数据源优先级配置
PREFERRED_DATA_SOURCE=tushare
FALLBACK_DATA_SOURCES=baostock,akshare

# 网络配置
USE_PROXY=false
PROXY_TIMEOUT=30
MAX_RETRIES=3

# 缓存配置
ENABLE_CACHE=true
CACHE_TTL=3600
```

### 步骤3: 使用多数据源收集器
```python
from collectors.multi_source_collector import MultiSourceCollector

# 初始化多数据源收集器
collector = MultiSourceCollector()

# 获取数据（自动回退）
data = collector.get_stock_data('000001.SZ', '2024-12-01', '2024-12-10')

# 查看可用数据源
sources = collector.get_available_sources()
print(f"可用数据源: {sources}")
```

## 📋 配置文件模板

### `config/data_sources.py` (推荐配置)
```python
# 推荐配置：避开东方财富网依赖
DATA_SOURCE_PRIORITY = {
    "stock_daily": ["tushare", "baostock", "akshare"],
    "stock_realtime": ["tushare", "akshare"],
    "index_data": ["tushare", "baostock"],
}

TUSHARE_CONFIG = {
    "enabled": True,
    "token": "",  # 从环境变量读取
    "timeout": 30,
    "max_retries": 3,
}

BAOSTOCK_CONFIG = {
    "enabled": True,
    "timeout": 30,
    "max_retries": 3,
}

AKSHARE_CONFIG = {
    "enabled": True,
    "avoid_eastmoney": True,  # 关键配置：避开东方财富网
    "fallback_sources": True,
    "timeout": 30,
}
```

## 🚀 迁移脚本

### 自动迁移脚本
```python
#!/usr/bin/env python3
# auto_migration.py

import os
import sys
from pathlib import Path

def migrate_configuration():
    """自动迁移配置"""
    print("🚀 开始数据源迁移...")

    # 1. 备份原配置
    backup_configs()

    # 2. 安装依赖
    install_dependencies()

    # 3. 创建新配置文件
    create_config_files()

    # 4. 验证配置
    validate_migration()

    print("✅ 迁移完成！")

def backup_configs():
    """备份现有配置"""
    config_files = [
        ".env", ".env.data", ".env.test",
        "config/data_sources.py"
    ]

    backup_dir = Path("backup_configs")
    backup_dir.mkdir(exist_ok=True)

    for file in config_files:
        src = Path(file)
        if src.exists():
            dst = backup_dir / f"{file}.backup"
            src.rename(dst)
            print(f"已备份: {file} -> {dst}")

def install_dependencies():
    """安装所需依赖"""
    import subprocess

    packages = ["tushare", "baostock", "akshare"]
    for package in packages:
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", package],
                         check=True, capture_output=True)
            print(f"✅ 已安装: {package}")
        except subprocess.CalledProcessError:
            print(f"❌ 安装失败: {package}")

if __name__ == "__main__":
    migrate_configuration()
```

## 🧪 测试验证

### 测试命令
```bash
# 1. 测试多数据源配置
cd scripts/data_collector/akshare
python multi_source_demo.py --demo

# 2. 测试特定股票数据
python multi_source_demo.py --symbol 000001.SZ

# 3. 测试避开东方财富网配置
python multi_source_demo.py --avoid-eastmoney

# 4. 仅使用Tushare测试
python multi_source_demo.py --tushare-only
```

### 验证要点
1. **数据完整性**: 检查获取的数据列是否齐全
2. **时效性**: 验证数据更新频率
3. **稳定性**: 多次测试确保连接稳定
4. **性能**: 比较不同数据源的响应速度

## 📊 性能对比

| 数据源 | 响应速度 | 数据质量 | 稳定性 | 成本 |
|--------|----------|----------|--------|------|
| Tushare | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 免费/付费 |
| Baostock | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 完全免费 |
| AKShare | ⭐⭐ | ⭐⭐⭐ | ⭐⭐ | 免费 |

## ⚠️ 注意事项

### 1. Tushare Token配置
- 注册地址: https://tushare.pro/register
- 免费用户限制: 120次/分钟
- 建议配置token后使用

### 2. Baostock限制
- 仅支持A股数据
- 数据更新可能存在延迟
- 适合历史数据分析

### 3. AKShare使用
- 配置`avoid_eastmoney=True`避开网络问题
- 作为备用数据源使用
- 部分功能可能受限

## 🎯 最佳实践

### 生产环境配置
```python
# 推荐的生产环境配置
PRODUCTION_CONFIG = {
    "primary_source": "tushare",      # 主数据源
    "fallback_sources": ["baostock"], # 备用数据源
    "cache_enabled": True,            # 启用缓存
    "cache_ttl": 3600,               # 缓存1小时
    "max_retries": 3,                # 最大重试次数
    "timeout": 30,                   # 超时时间
}
```

### 开发测试配置
```python
# 开发测试环境配置
DEVELOPMENT_CONFIG = {
    "primary_source": "baostock",    # 使用免费数据源
    "fallback_sources": ["akshare"],
    "cache_enabled": False,          # 开发时关闭缓存
    "max_retries": 1,                # 快速失败
    "timeout": 10,                   # 较短超时
}
```

## 🔄 回滚方案

如果迁移遇到问题，可以使用以下回滚方案：

```bash
# 恢复备份配置
cp backup_configs/*.backup ./

# 重新加载原配置
python -c "import importlib; import config; importlib.reload(config)"
```

## 📞 技术支持

- **Tushare官方文档**: https://tushare.pro/document
- **Baostock官方文档**: http://baostock.com/
- **AKShare官方文档**: https://akshare.akfamily.xyz/

---

`✶ Insight ─────────────────────────────────────`
迁移成功的关键要点：
- **多数据源策略**：避免单点依赖，提高系统可靠性
- **智能回退机制**：自动切换到可用数据源
- **配置灵活性**：支持不同环境的配置需求
- **渐进式迁移**：可以逐步验证和切换数据源
`─────────────────────────────────────────────────`