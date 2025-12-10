# 基金数据收集

> *请**注意**，数据是从[天天基金网](https://fund.eastmoney.com/)收集的，数据可能不完美。如果用户有高质量数据集，建议准备自己的数据。更多信息，请参考[相关文档](https://qlib.readthedocs.io/en/latest/component/data.html#converting-csv-format-into-qlib-format)*

## 依赖要求

```bash
pip install -r requirements.txt
```

## 数据收集

### 中国数据

#### 从东方财富获取日频数据

```bash

# 从eastmoney.com下载
python collector.py download_data --source_dir E:/Database/.qlib/fund_data/source/cn_data --region CN --start 2020-11-01 --end 2020-11-10 --delay 0.1 --interval 1d

# 标准化
python collector.py normalize_data --source_dir E:/Database/.qlib/fund_data/source/cn_data --normalize_dir E:/Database/.qlib/fund_data/source/cn_1d_nor --region CN --interval 1d --date_field_name FSRQ

# 转储数据
cd qlib/scripts
python dump_bin.py dump_all --data_path E:/Database/.qlib/fund_data/source/cn_1d_nor --qlib_dir E:/Database/.qlib/qlib_data/cn_fund_data --freq day --date_field_name FSRQ --include_fields DWJZ,LJJZ

```

### 使用数据

```python
import qlib
from qlib.data import D

qlib.init(provider_uri="E:/Database/.qlib/qlib_data/cn_fund_data")
df = D.features(D.instruments(market="all"), ["$DWJZ", "$LJJZ"], freq="day")
```

### 帮助信息
```bash
python collector.py collector_data --help
```

## 参数说明

- interval: 1d
- region: CN

## 免责声明

本项目仅供学习研究使用，不作为任何行为的指导和建议，由此而引发任何争议和纠纷，与本项目无任何关系