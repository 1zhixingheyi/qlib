# 沪深300/中证100/中证500历史成分股收集

## 依赖要求

```bash
pip install -r requirements.txt
```

## 数据收集

```bash
# 解析工具列表，用于qlib/instruments
python collector.py --index_name CSI300 --qlib_dir E:/Database/.qlib/qlib_data/cn_data --method parse_instruments

# 解析新增公司
python collector.py --index_name CSI300 --qlib_dir E:/Database/.qlib/qlib_data/cn_data --method save_new_companies

# index_name支持：CSI300, CSI100, CSI500
# 帮助信息
python collector.py --help
```