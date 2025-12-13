- [数据收集](#数据收集)
  - [获取Qlib数据](#获取qlib数据二进制文件)
  - [从YahooFinance收集数据到qlib](#从yahoofinance收集数据到qlib)
  - [日频数据自动更新](#日频数据自动更新来自-yahoo-finance)
- [使用qlib数据](#使用qlib数据)

# 从Yahoo Finance收集数据

> *请**注意**，数据是从[Yahoo Finance](https://finance.yahoo.com/lookup)收集的，数据可能不完美。如果用户有高质量数据集，建议准备自己的数据。更多信息，请参考[相关文档](https://qlib.readthedocs.io/en/latest/component/data.html#converting-csv-format-into-qlib-format)*

**注意**：Yahoo! Finance已阻止来自中国的访问。如果您想使用Yahoo数据爬虫，请更改您的网络。

> **异常数据示例**

- [长春高新(SH000661)](https://finance.yahoo.com/quote/000661.SZ/history?period1=1558310400&period2=1590796800&interval=1d&filter=history&frequency=1d)
- [禾迈股份(SZ300144)](https://finance.yahoo.com/quote/300144.SZ/history?period1=1557446400&period2=1589932800&interval=1d&filter=history&frequency=1d)

我们已经考虑了**股价复权**，但一些价格序列似乎仍然非常异常。

## 依赖要求

```bash
pip install -r requirements.txt
```

## 数据收集

### 获取Qlib数据（二进制文件）
> 来自*YahooFinance*的`qlib-data`是已经转储的数据，可直接在`qlib`中使用。
> 这个现成的qlib数据不定期更新。如果用户需要最新数据，请按照[这些步骤](#从yahoofinance收集数据到qlib)下载最新数据。

- 获取数据：`python scripts/get_data.py qlib_data`
- 参数：
  - `target_dir`: 保存目录，默认为*E:/Database/.qlib/qlib_data/cn_data*
  - `version`: 数据集版本，可选值[`v1`, `v2`]，默认为`v1`
    - `v2`结束日期为*2021-06*，`v1`结束日期为*2020-09*
    - 如果用户想要增量更新数据，需要使用yahoo收集器[从头开始收集数据](#从yahoofinance收集数据到qlib)
    - **qlib的[基准测试](https://github.com/microsoft/qlib/tree/main/examples/benchmarks)使用`v1`**，*由于YahooFinance对历史数据的访问不稳定，`v2`和`v1`之间存在一些差异*
  - `interval`: `1d`或`1min`，默认为`1d`
  - `region`: `cn`或`us`或`in`，默认为`cn`
  - `delete_old`: 从`target_dir`删除现有数据（*特征、日历、工具、数据集缓存、特征缓存*），可选值[`True`, `False`]，默认为`True`
  - `exists_skip`: 目标目录数据已存在，跳过`get_data`，可选值[`True`, `False`]，默认为`False`
- 示例：
  ```bash
  # 中国A股日频数据
  python scripts/get_data.py qlib_data --target_dir E:/Database/.qlib/qlib_data/cn_data --region cn
  # 中国A股分钟频数据
  python scripts/get_data.py qlib_data --target_dir E:/Database/.qlib/qlib_data/cn_data_1min --region cn --interval 1min
  # 美股日频数据
  python scripts/get_data.py qlib_data --target_dir E:/Database/.qlib/qlib_data/us_data --region us --interval 1d
  ```

### 从YahooFinance收集数据到qlib
> 收集*YahooFinance*数据并*转储*为`qlib`格式。
> 如果上述现成数据无法满足用户需求，用户可以按照本部分爬取最新数据并转换为qlib数据。

1. 下载数据到csv：`python scripts/data_collector/yahoo/collector.py download_data`

   这将从yahoo下载原始数据，如最高价、最低价、开盘价、收盘价、复权收盘价到本地目录。每个符号一个文件。

   - 参数：
        - `source_dir`: 保存目录
        - `interval`: `1d`或`1min`，默认为`1d`
          > **由于*YahooFinance API*的限制，`1min`只提供最近一个月的数据**
        - `region`: `CN`或`US`或`IN`或`BR`，默认为`CN`
        - `delay`: `time.sleep(delay)`，默认为*0.5*
        - `start`: 开始日期时间，默认为*"2000-01-01"*；*闭区间（包括开始）*
        - `end`: 结束日期时间，默认为`pd.Timestamp(datetime.datetime.now() + pd.Timedelta(days=1))`；*开区间（不包括结束）*
        - `max_workers`: 获取并发符号的数量，建议不要更改此参数以保持符号数据的完整性，默认为*1*
        - `check_data_length`: 检查每个*符号*的行数，默认为`None`
          > 如果`len(symbol_df) < check_data_length`，将重新获取，重新获取次数来自`max_collector_count`参数
        - `max_collector_count`: *"失败"*符号重试次数，默认为2
   - 示例：
        ```bash
        # 中国A股日频数据
        python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/cn_data --start 2020-01-01 --end 2020-12-31 --delay 1 --interval 1d --region CN
        # 中国A股分钟频数据
        python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/cn_data_1min --delay 1 --interval 1min --region CN

        # 美股日频数据
        python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/us_data --start 2020-01-01 --end 2020-12-31 --delay 1 --interval 1d --region US
        # 美股分钟频数据
        python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/us_data_1min --delay 1 --interval 1min --region US

        # 印度股市日频数据
        python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/in_data --start 2020-01-01 --end 2020-12-31 --delay 1 --interval 1d --region IN
        # 印度股市分钟频数据
        python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/in_data_1min --delay 1 --interval 1min --region IN

        # 巴西股市日频数据
        python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/br_data --start 2003-01-03 --end 2022-03-01 --delay 1 --interval 1d --region BR
        # 巴西股市分钟频数据
        python collector.py download_data --source_dir E:/Database/.qlib/stock_data/source/br_data_1min --delay 1 --interval 1min --region BR
        ```

2. 标准化数据：`python scripts/data_collector/yahoo/collector.py normalize_data`

   这将：
   1. 使用复权收盘价标准化最高价、最低价、收盘价、开盘价。
   2. 标准化最高价、最低价、收盘价、开盘价，使第一个有效交易日的收盘价为1。

   - 参数：
        - `source_dir`: csv目录
        - `normalize_dir`: 结果目录
        - `max_workers`: 并发数，默认为*1*
        - `interval`: `1d`或`1min`，默认为`1d`
          > 如果**`interval == 1min`**，`qlib_data_1d_dir`不能为`None`
        - `region`: `CN`或`US`或`IN`，默认为`CN`
        - `date_field_name`: csv文件中标识时间的列*名称*，默认为`date`
        - `symbol_field_name`: csv文件中标识符号的列*名称*，默认为`symbol`
        - `end_date`: 如果不是`None`，标准化保存的最后日期（*包括end_date*）；如果是`None`，将忽略此参数；默认为`None`
        - `qlib_data_1d_dir`: qlib目录（日频数据）
          ```
          如果interval==1min，qlib_data_1d_dir不能为None，标准化1min需要使用1d数据；

              qlib_data_1d可以这样获取：
                  $ python scripts/get_data.py qlib_data --target_dir <qlib_data_1d_dir> --interval 1d
                  $ python scripts/data_collector/yahoo/collector.py update_data_to_bin --qlib_data_1d_dir <qlib_data_1d_dir> --end_date <end_date>
              或者：
                  从YahooFinance下载1d数据

          ```
     - 示例：
       ```bash
       # 标准化中国A股日频数据
       python collector.py normalize_data --source_dir E:/Database/.qlib/stock_data/source/cn_data --normalize_dir E:/Database/.qlib/stock_data/source/cn_1d_nor --region CN --interval 1d

       # 标准化中国A股分钟频数据
       python collector.py normalize_data --qlib_data_1d_dir E:/Database/.qlib/qlib_data/cn_data --source_dir E:/Database/.qlib/stock_data/source/cn_data_1min --normalize_dir E:/Database/.qlib/stock_data/source/cn_1min_nor --region CN --interval 1min

       # 标准化巴西股市日频数据
       python scripts/data_collector/yahoo/collector.py normalize_data --source_dir E:/Database/.qlib/stock_data/source/br_data --normalize_dir E:/Database/.qlib/stock_data/source/br_1d_nor --region BR --interval 1d

       # 标准化巴西股市分钟频数据
       python collector.py normalize_data --qlib_data_1d_dir E:/Database/.qlib/qlib_data/br_data --source_dir E:/Database/.qlib/stock_data/source/br_data_1min --normalize_dir E:/Database/.qlib/stock_data/source/br_1min_nor --region BR --interval 1min
       ```

3. 转储数据：`python scripts/dump_bin.py dump_all`

   这将`feature`目录中标准化的csv转换为numpy数组，并将标准化数据每列一个文件、每符号一个目录存储。

   - 参数：
     - `data_path`: 股票数据路径或目录，**标准化结果(normalize_dir)**
     - `qlib_dir`: qlib（转储）数据目录
     - `freq`: 交易频率，默认为`day`
       > `freq_map = {1d:day, 1min: 1min}`
     - `max_workers`: 线程数，默认为*16*
     - `include_fields`: 转储字段，默认为`""`
     - `exclude_fields`: 不转储的字段，默认为`""`
       > dump_fields = `include_fields if include_fields else set(symbol_df.columns) - set(exclude_fields)`
     - `symbol_field_name`: csv文件中标识符号的列*名称*，默认为`symbol`
     - `date_field_name`: csv文件中标识时间的列*名称*，默认为`date`
     - `file_suffix`: 股票数据文件格式，默认为".csv"
   - 示例：
     ```bash
     # 转储中国A股日频数据
     python dump_bin.py dump_all --data_path E:/Database/.qlib/stock_data/source/cn_1d_nor --qlib_dir E:/Database/.qlib/qlib_data/cn_data --freq day --exclude_fields date,symbol --file_suffix .csv
     # 转储中国A股分钟频数据
     python dump_bin.py dump_all --data_path E:/Database/.qlib/stock_data/source/cn_1min_nor --qlib_dir E:/Database/.qlib/qlib_data/cn_data_1min --freq 1min --exclude_fields date,symbol --file_suffix .csv
     ```

### 日频数据自动更新（来自yahoo finance）
> 建议用户先手动更新一次数据（--trading_date 2021-05-25），然后设置为自动更新。
>
> **注意**：用户不能基于Qlib提供的离线数据进行增量更新（某些字段被删除以减少数据大小）。用户应该使用[yahoo收集器](https://github.com/microsoft/qlib/tree/main/scripts/data_collector/yahoo#automatic-update-of-daily-frequency-datafrom-yahoo-finance)从头下载Yahoo数据，然后进行增量更新。
>

* 每个交易日自动将数据更新到"qlib"目录（Linux）
    * 使用*crontab*：`crontab -e`
    * 设置定时任务：

      ```
      * * * * 1-5 python <脚本路径> update_data_to_bin --qlib_data_1d_dir <用户数据目录>
      ```
      * **脚本路径**：*scripts/data_collector/yahoo/collector.py*

* 手动更新数据
    ```
    python scripts/data_collector/yahoo/collector.py update_data_to_bin --qlib_data_1d_dir <用户数据目录> --end_date <结束日期>
    ```
    * `end_date`: 交易日结束（不包括）
    * `check_data_length`: 检查每个*符号*的行数，默认为`None`
      > 如果`len(symbol_df) < check_data_length`，将重新获取，重新获取次数来自`max_collector_count`参数

* `scripts/data_collector/yahoo/collector.py update_data_to_bin` 参数：
    * `source_dir`: 保存从网络收集的原始数据的目录，默认"Path(__file__).parent/source"
    * `normalize_dir`: 标准化数据目录，默认"Path(__file__).parent/normalize"
    * `qlib_data_1d_dir`: 要为yahoo更新的qlib数据，通常来自：[下载qlib数据](https://github.com/microsoft/qlib/tree/main/scripts#下载中国a股数据)
    * `end_date`: 结束日期时间，默认`pd.Timestamp(trading_date + pd.Timedelta(days=1))`；开区间（不包括结束）
    * `region`: 区域，可选值["CN", "US"]，默认"CN"
    * `interval`: 间隔，默认"1d"（目前仅支持1d数据）
    * `exists_skip`: 存在时跳过，默认为False

## 使用qlib数据

```python
import qlib
from qlib.data import D

# 中国A股日频数据
# freq=day，freq默认day
qlib.init(provider_uri="E:/Database/.qlib/qlib_data/cn_data", region="cn")
df = D.features(D.instruments("all"), ["$close"], freq="day")

# 中国A股分钟频数据
# freq=1min
qlib.init(provider_uri="E:/Database/.qlib/qlib_data/cn_data_1min", region="cn")
inst = D.list_instruments(D.instruments("all"), freq="1min", as_list=True)
# 获取100个符号
df = D.features(inst[:100], ["$close"], freq="1min")
# 获取所有符号数据
# df = D.features(D.instruments("all"), ["$close"], freq="1min")

# 美股日频数据
qlib.init(provider_uri="E:/Database/.qlib/qlib_data/us_data", region="us")
df = D.features(D.instruments("all"), ["$close"], freq="day")

# 美股分钟频数据
qlib.init(provider_uri="E:/Database/.qlib/qlib_data/us_data_1min", region="cn")
inst = D.list_instruments(D.instruments("all"), freq="1min", as_list=True)
# 获取100个符号
df = D.features(inst[:100], ["$close"], freq="1min")
# 获取所有符号数据
# df = D.features(D.instruments("all"), ["$close"], freq="1min")
```