# 测试报告目录结构说明

## 最终组织结构

`✶ Insight ─────────────────────────────────────`
报告目录结构优化要点：
- **模块化组织**：每个数据源模块有独立的reports目录
- **分类管理**：按测试类型分类存储报告（coverage、performance、unit、integration）
- **自动生成**：测试运行器自动生成时间戳命名的报告文件
- **便捷查看**：每个模块提供独立的报告查看工具
`─────────────────────────────────────────────────`

## 完整目录结构

```
scripts/data_collector/tests/
├── akshare/                              # AKShare测试模块
│   ├── tests/                             # 测试文件
│   │   ├── test_collector_unit.py
│   │   ├── test_collector_comprehensive.py
│   │   ├── test_integration_real.py
│   │   └── test_performance_benchmark.py
│   ├── reports/                           # 📊 AKShare报告目录 ✨
│   │   ├── coverage/                     # 覆盖率报告
│   │   │   ├── html_20250110_210000.html
│   │   │   ├── coverage_20250110_210000.xml
│   │   │   └── junit_20250110_210000.xml
│   │   ├── performance/                  # 性能报告
│   │   │   ├── benchmark_20250110_210000.json
│   │   │   └── benchmark_20250110_210000.html
│   │   ├── unit/                          # 单元测试报告
│   │   │   ├── unit_test_results_20250110_210000.xml
│   │   │   └── unit_test_report_20250110_210000.html
│   │   └── integration/                  # 集成测试报告
│   │       ├── integration_test_results_20250110_210000.xml
│   │       └── integration_test_report_20250110_210000.html
│   ├── run_akshare_tests.py            # 测试运行器
│   ├── view_reports.py                  # 报告查看工具
│   └── AKSHARE_TEST_GUIDE.md           # 测试指南
│
├── qmt/                                 # QMT测试模块
│   ├── tests/                             # 测试文件
│   ├── reports/                           # 📊 QMT报告目录 ✨
│   │   ├── coverage/
│   │   ├── performance/
│   │   ├── unit/
│   │   └── integration/
│   ├── run_qmt_tests.py                 # 测试运行器
│   ├── view_reports.py                  # 报告查看工具
│   ├── QMT_TEST_REPORT.md               # 测试报告
│   └── README_QMT_TESTS.md              # 测试指南
│
├── tushare/                             # Tushare测试模块
│   ├── tests/                             # 测试文件
│   ├── reports/                           # 📊 Tushare报告目录 ✨
│   │   ├── coverage/
│   │   ├── performance/
│   │   ├── unit/
│   │   └── integration/
│   ├── run_comprehensive_tests.py       # 测试运行器
│   ├── view_reports.py                  # 报告查看工具
│   └── [其他测试文件...]
│
├── logs/                                # 统一日志目录
│   └── pytest/                           # pytest日志
│
├── pytest.ini                          # pytest全局配置
└── README.md                           # 测试总体说明
```

## 报告文件命名规范

### 时间戳格式
```bash
# 格式: YYYYMMDD_HHMMSS
20250110_210000  # 2025年1月10日 21:00:00
```

### 报告类型命名
```bash
# 覆盖率报告
coverage_YYYYMMDD_HHMMSS.xml
html_YYYYMMDD_HHMMSS.html
junit_YYYYMMDD_HHMMSS.xml

# 性能报告
benchmark_YYYYMMDD_HHMMSS.json
benchmark_YYYYMMDD_HHMMSS.html

# 单元测试报告
unit_test_results_YYYYMMDD_HHMMSS.xml
unit_test_report_YYYYMMDD_HHMMSS.html

# 集成测试报告
integration_test_results_YYYYMMDD_HHMMSS.xml
integration_test_report_YYYYMMDD_HHMMSS.html
```

## 使用方式

### 1. 运行测试并生成报告

**AKShare模块**：
```bash
cd scripts/data_collector/tests/akshare
python run_akshare_tests.py --unit        # 生成单元测试报告
python run_akshare_tests.py --coverage     # 生成覆盖率报告
python run_akshare_tests.py --performance  # 生成性能报告
python run_akshare_tests.py --integration # 生成集成测试报告
python run_akshare_tests.py --all           # 生成所有报告
```

**QMT模块**：
```bash
cd scripts/data_collector/tests/qmt
python run_qmt_tests.py --unit
python run_qmt_tests.py --coverage
```

**Tushare模块**：
```bash
cd scripts/data_collector/tests/tushare
python run_comprehensive_tests.py --unit
python run_comprehensive_tests.py --coverage
```

### 2. 查看报告

**查看最新报告**：
```bash
# AKShare模块
cd scripts/data_collector/tests/akshare
python view_reports.py --view --type coverage
python view_reports.py --view --type performance

# QMT模块
cd scripts/data_collector/tests/qmt
python view_reports.py --view --type coverage

# Tushare模块
cd scripts/data_collector/tests/tushare
python view_reports.py --view --type coverage
```

**列出所有报告**：
```bash
# AKShare模块
python view_reports.py --list
python view_reports.py --list --type performance

# QMT模块
cd scripts/data_collector/tests/qmt
python view_reports.py --list

# Tushare模块
cd scripts/data_collector/tests/tushare
python view_reports.py --list
```

### 3. 手动查看报告

**HTML报告**：
```bash
# 在浏览器中打开
open reports/coverage/html_latest.html
# 或
python view_reports.py --open reports/coverage/html_latest.html
```

**XML/JSON报告**：
```bash
# 查看内容
cat reports/coverage/coverage_latest.xml
python -m json.tool reports/performance/benchmark_latest.json
```

## 报告内容说明

### 1. 覆盖率报告 (coverage/)
- **HTML报告**：可视化覆盖率详情，支持浏览器查看
- **XML报告**：机器可读格式，便于CI/CD集成
- **JUnit XML**：测试结果摘要，兼容Jenkins等工具

### 2. 性能报告 (performance/)
- **JSON报告**：性能基准数据，包含响应时间、吞吐量等
- **HTML报告**：可视化性能对比和趋势分析

### 3. 单元测试报告 (unit/)
- **XML报告**：JUnit格式的测试结果
- **HTML报告**：详细的测试执行报告

### 4. 集成测试报告 (integration/)
- **XML报告**：集成测试结果摘要
- **HTML报告**：集成测试详细报告

## 自动化集成

### GitHub Actions配置示例

```yaml
# .github/workflows/test-akshare.yml
- name: Generate Test Reports
  run: |
    cd scripts/data_collector/tests/akshare
    python run_akshare_tests.py --all

- name: Upload Coverage Reports
  uses: actions/upload-artifact@v3
  with:
    name: akshare-reports
    path: scripts/data_collector/tests/akshare/reports/

- name: Upload to Codecov
  uses: codecov/codecov-action@v3
  with:
    file: scripts/data_collector/tests/akshare/reports/coverage/coverage_*.xml
```

### 定期清理

创建自动化清理脚本：

```bash
#!/bin/bash
# cleanup_old_reports.sh - 清理30天前的报告

DAYS_TO_KEEP=30
REPORTS_DIR="scripts/data_collector/tests"

for module in akshare qmt tushare; do
    MODULE_DIR="$REPORTS_DIR/$module/reports"
    if [ -d "$MODULE_DIR" ]; then
        find "$MODULE_DIR" -type f -mtime +${DAYS_TO_KEEP} -delete
        echo "Cleaned old reports in $module"
    fi
done
```

## 报告分析建议

### 覆盖率目标
- **整体覆盖率**：≥ 70%
- **核心模块覆盖率**：≥ 85%
- **新功能覆盖率**：≥ 90%

### 性能基准
- **API响应时间**：< 10秒
- **数据处理速度**：> 100行/秒
- **内存使用**：< 100MB
- **CPU使用率**：< 80%

### 报告优化
1. **定期审查**：每周检查报告质量
2. **趋势分析**：关注覆盖率变化趋势
3. **问题跟踪**：及时处理报告中发现的问题
4. **基准更新**：根据实际情况更新性能基准

## 故障排除

### 常见问题

1. **报告目录不存在**：
   ```bash
   # 自动创建报告目录
   mkdir -p reports/{coverage,performance,unit,integration}
   ```

2. **报告生成失败**：
   - 检查pytest-cov是否安装：`pip install pytest-cov`
   - 检查pytest-benchmark是否安装：`pip install pytest-benchmark`
   - 检查pytest-html是否安装：`pip install pytest-html`

3. **报告无法打开**：
   - HTML报告：确保浏览器支持
   - XML/JSON报告：使用专用工具或文本编辑器

## 相关链接

- **pytest官方文档**：https://docs.pytest.org/
- **pytest-cov文档**：https://pytest-cov.readthedocs.io/
- **pytest-benchmark文档**：https://pytest-benchmark.readthedocs.io/

---

**维护者**：Claude Code Assistant
**最后更新**：2025-01-10
**版本**：v1.0.0