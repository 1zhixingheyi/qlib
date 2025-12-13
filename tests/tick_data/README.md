# A股Tick数据接口测试

## 📁 目录说明

本目录包含针对A股Tick数据接口的各种测试脚本和报告。

## 📋 文件列表

### 测试脚本
- [`test_tick_data_apis.py`](./test_tick_data_apis.py) - 基础接口测试脚本
- [`test_real_tick_data.py`](./test_real_tick_data.py) - 深度数据测试脚本
- [`test_yesterday_tick.py`](./test_yesterday_tick.py) - 专门测试昨天数据的脚本

### 测试报告
- [`A股Tick数据接口测试报告.md`](./A股Tick数据接口测试报告.md) - 完整测试报告

## 🚀 使用方法

### 运行所有测试
```bash
cd tests/tick_data/
python test_tick_data_apis.py
python test_real_tick_data.py
python test_yesterday_tick.py
```

### 运行单个测试
```bash
# 基础接口测试
python test_tick_data_apis.py

# 昨天数据测试(推荐)
python test_yesterday_tick.py

# 深度测试
python test_real_tick_data.py
```

## 🎯 测试覆盖

### 数据源
- ✅ AKShare - 免费开源金融数据接口
- ✅ Baostock - 开源证券数据平台
- ✅ Tushare - 专业金融数据平台

### 数据类型
- ✅ 实时行情数据
- ✅ 历史1分钟线数据
- ✅ 历史5分钟线数据
- ✅ 历史日线数据

### 测试维度
- ⏱️ 响应时间测试
- 📊 数据完整性测试
- 📏 数据量统计
- 💰 数据质量分析
- 🔧 API稳定性测试

## 📊 测试结果

### 主要发现
- **AKShare**: 推荐首选，数据全面且免费
- **Baostock**: 速度快，适合历史数据分析
- **Tushare**: 专业级，tick数据需付费

### 详细报告
详见 [`A股Tick数据接口测试报告.md`](./A股Tick数据接口测试报告.md)

## 🔧 环境要求

### Python依赖
```bash
pip install akshare    # 主要推荐
pip install baostock   # 备用数据源
pip install tushare    # 专业数据源
```

### 系统要求
- Python 3.7+
- 稳定网络连接
- 非交易时间测试历史数据

## ⚠️ 注意事项

### 交易时间 vs 非交易时间
- **交易时间**: 可测试实时数据获取
- **非交易时间**: 仅可测试历史数据

### 网络限制
- 某些接口可能存在网络限制
- 建议在稳定网络环境下测试

### API限制
- 免费接口可能有调用频率限制
- 建议合理控制调用频率

## 📝 更新记录

- **2025-12-09**: 初始版本创建
- 测试了三个主要数据源的tick数据获取能力
- 生成了完整的测试报告

## 🤝 贡献

如需添加新的测试用例或修改现有测试，请：
1. 在本目录下创建新的测试脚本
2. 遵循现有的命名规范
3. 更新本README文件
4. 确保测试通过

## 📞 支持

如测试中遇到问题，请：
1. 检查网络连接
2. 确认依赖包版本
3. 查看详细错误信息
4. 参考官方文档

---

**最后更新**: 2025年12月9日
**测试环境**: Windows 11 + Python 3.12