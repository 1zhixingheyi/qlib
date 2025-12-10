# 点在时（Point-in-Time）数据收集

> *请**注意**，数据是从[baostock](http://baostock.com)收集的，数据可能不完美。如果用户有高质量数据集，建议准备自己的数据。更多信息，请参考[相关文档](https://qlib.readthedocs.io/en/latest/component/data.html#converting-csv-format-into-qlib-format)*

## 依赖要求

```bash
pip install -r requirements.txt
```

## 数据收集

### 下载季度频率的中国数据

```bash
cd qlib/scripts/data_collector/pit/
# 从baostock.com下载
python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/pit --start 2000-01-01 --end 2020-01-01 --interval quarterly
```

从股票下载所有数据非常耗时。如果您只想对少数几只股票进行快速测试，可以运行以下命令：
```bash
python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/pit --start 2000-01-01 --end 2020-01-01 --interval quarterly --symbol_regex "^(600519|000725).*"
```

### 标准化数据
```bash
python collector.py normalize_data --interval quarterly --source_dir E:/Database/.qlib/stock_data/source/pit --normalize_dir E:/Database/.qlib/stock_data/source/pit_normalized
```

### 将数据转储为PIT格式

```bash
cd qlib/scripts
python dump_pit.py dump --data_path E:/Database/.qlib/stock_data/source/pit_normalized --qlib_dir E:/Database/.qlib/qlib_data/cn_data --interval quarterly
```