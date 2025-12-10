# 🚀 Tushare测试体系快速开始指南

## ⚡ 5分钟快速运行

### 第1步：环境配置
```bash
# 设置环境变量
export TUSHARE_POINTS_LEVEL=2000

# 验证配置
python scripts/data_collector/tests/tushare/validate_tests.py
```

### 第2步：运行测试
```bash
# 方法1: 使用专用测试运行器（推荐）
python scripts/data_collector/tests/tushare/test_runner.py unit

# 方法2: 生成覆盖率报告
python scripts/data_collector/tests/tushare/test_runner.py unit --coverage --html-report
```

### 第3步：查看结果
```bash
# 查看测试报告
ls scripts/data_collector/tests/tushare/reports/

# 查看HTML报告（如果有）
open scripts/data_collector/tests/tushare/reports/test_report_unit_*.html
```

## 🔧 常见问题解决

### Q: 测试导入错误？
```bash
# 解决方案1：使用专用运行器
python scripts/data_collector/tests/tushare/test_runner.py unit

# 解决方案2：设置PYTHONPATH
export PYTHONPATH="$PYTHONPATH:scripts/data_collector/tushare"
python -m pytest scripts/data_collector/tests/tushare/test_collector_unit.py -v
```

### Q: 真实API测试失败？
```bash
# 检查token配置
echo $TUSHARE_TOKEN

# 验证token有效性
python -c "import tushare as ts; print(ts.pro_api('$TUSHARE_TOKEN').trade_cal(exchange='SSE', start_date='20241210', end_date='20241210'))"
```

### Q: 性能测试太慢？
```bash
# 跳过性能测试
python scripts/data_collector/tests/tushare/test_runner.py unit --skip-slow

# 只运行单元测试
python scripts/data_collector/tests/tushare/test_runner.py unit
```

## 📊 测试分类运行

```bash
# 单元测试（快速）
python scripts/data_collector/tests/tushare/test_runner.py unit

# 集成测试（中等）
python scripts/data_collector/tests/tushare/test_runner.py integration

# 性能测试（较慢）
python scripts/data_collector/tests/tushare/test_runner.py performance

# 端到端测试（最慢，需要真实API）
python scripts/data_collector/tests/tushare/test_runner.py e2e --include-e2e

# 全部测试
python scripts/data_collector/tests/tushare/test_runner.py all
```

## 🎯 关键测试命令

```bash
# 生成覆盖率报告
python scripts/data_collector/tests/tushare/test_runner.py unit --coverage

# 生成HTML报告
python scripts/data_collector/tests/tushare/test_runner.py unit --html-report

# 生成JUnit报告（用于CI/CD）
python scripts/data_collector/tests/tushare/test_runner.py unit --junit-report

# 只运行需要真实数据的测试
python scripts/data_collector/tests/tushare/test_runner.py unit --real-data-only

# 跳过慢速测试
python scripts/data_collector/tests/tushare/test_runner.py unit --include-slow
```

## 📋 测试报告位置

```
scripts/data_collector/tests/tushare/reports/
├── test_report_unit_YYYYMMDD_HHMMSS.json      # JSON格式报告
├── test_report_unit_YYYYMMDD_HHMMSS.html      # HTML格式报告
├── test_results_unit_YYYYMMDD_HHMMSS.xml      # JUnit格式报告
├── latest_test_report_unit.json               # 最新报告
└── overall_test_report_YYYYMMDD_HHMMSS.json   # 总体报告
```

## 🔍 实时监控测试

```bash
# 详细输出模式
python scripts/data_collector/tests/tushare/test_runner.py unit --extra-args="--v -s"

# 显示最慢的测试
python scripts/data_collector/tests/tushare/test_runner.py unit --extra-args="--durations=10"

# 失败时立即停止
python scripts/data_collector/tests/tushare/test_runner.py unit --extra-args="-x"
```

## 🛠️ 开发模式测试

```bash
# 运行单个测试文件
cd scripts/data_collector/tests/tushare
python -m pytest test_collector_unit.py::TestTushareCollectorUnit::test_collector_initialization_basic -v

# 运行特定类别的测试
python -m pytest test_collector_unit.py -v -k "test_collector_initialization"

# 显示详细的失败信息
python -m pytest test_collector_unit.py -v --tb=long

# 只运行上次失败的测试
python -m pytest test_collector_unit.py --lf
```

## 📈 性能基准测试

```bash
# 运行性能基准
python scripts/data_collector/tests/tushare/test_runner.py performance

# 生成性能对比报告
python scripts/data_collector/tests/tushare/test_runner.py performance --extra-args="--benchmark-compare"
```

## 🎯 成功标准

### ✅ 测试通过的标志
- 所有配置验证通过
- 至少80%的单元测试通过
- 无关键功能测试失败
- 性能指标在基准范围内

### 📊 质量指标
- **代码覆盖率**: 目标 > 80%
- **成功率**: 目标 > 90%
- **性能**: 满足基准要求
- **无阻塞错误**: 0个严重错误

## 🚨 故障排除

### 常见错误码
- **Exit Code 1**: 部分测试失败
- **Exit Code 2**: 测试收集错误（导入问题）
- **Exit Code 3**: 用户中断
- **Exit Code 4**: pytest内部错误

### 紧急恢复
```bash
# 清理pytest缓存
rm -rf scripts/data_collector/tests/tushare/.pytest_cache/

# 清理测试数据
python scripts/data_collector/tests/tushare/test_runner.py --cleanup 7

# 重新验证
python scripts/data_collector/tests/tushare/validate_tests.py
```

## 🎉 下一步

1. **阅读完整文档**: `README.md`
2. **查看测试总结**: `TEST_SUMMARY.md`
3. **检查执行报告**: `TEST_EXECUTION_REPORT.md`
4. **开始自定义测试**: 根据项目需求添加测试用例

---

**🎯 现在就开始使用这个强大的测试体系吧！**

如有问题，请查看 `README.md` 中的详细故障排除指南。