# 纳斯达克100/标普500/标普400/道琼斯历史成分股收集

## 依赖要求

```bash
pip install -r requirements.txt
```

## 数据收集

```bash
# 解析工具列表，用于qlib/instruments
python collector.py --index_name SP500 --qlib_dir E:/Database/.qlib/qlib_data/us_data --method parse_instruments

# 解析新增公司
python collector.py --index_name SP500 --qlib_dir E:/Database/.qlib/qlib_data/us_data --method save_new_companies

# index_name支持：SP500, NASDAQ100, DJIA, SP400
# 帮助信息
python collector.py --help
```