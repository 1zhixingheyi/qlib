- [下载Qlib数据](#下载qlib数据)
  - [下载中国A股数据](#下载中国a股数据)
  - [下载美股数据](#下载美股数据)
  - [下载中国A股简化数据](#下载中国a股简化数据)
  - [帮助信息](#帮助信息)
- [在Qlib中使用](#在qlib中使用)
  - [美股数据](#美股数据)
  - [中国A股数据](#中国a股数据)

## 下载Qlib数据

### 下载中国A股数据

```bash
# 日频数据
python get_data.py qlib_data --target_dir E:/Database/.qlib/qlib_data/cn_data --region cn

# 分钟频数据（运行非高频策略时可选）
python get_data.py qlib_data --target_dir E:/Database/.qlib/qlib_data/cn_data_1min --region cn --interval 1min
```

### 下载美股数据

```bash
python get_data.py qlib_data --target_dir E:/Database/.qlib/qlib_data/us_data --region us
```

### 下载中国A股简化数据

```bash
python get_data.py qlib_data --name qlib_data_simple --target_dir E:/Database/.qlib/qlib_data/cn_data --region cn
```

### 帮助信息

```bash
python get_data.py qlib_data --help
```

## 在Qlib中使用
> 更多信息：https://qlib.readthedocs.io/en/latest/start/initialization.html

### 美股数据

> 需要先下载数据：[下载美股数据](#下载美股数据)

```python
import qlib
from qlib.config import REG_US
provider_uri = "E:/Database/.qlib/qlib_data/us_data"  # target_dir
qlib.init(provider_uri=provider_uri, region=REG_US)
```

### 中国A股数据

> 需要先下载数据：[下载中国A股数据](#下载中国a股数据)

```python
import qlib
from qlib.constant import REG_CN

provider_uri = "E:/Database/.qlib/qlib_data/cn_data"  # target_dir
qlib.init(provider_uri=provider_uri, region=REG_CN)
```

## 使用众包数据
还有一个[众包版本的qlib数据](data_collector/crowd_source/README.md)：https://github.com/chenditc/investment_data/releases
```bash
wget https://github.com/chenditc/investment_data/releases/latest/download/qlib_bin.tar.gz
tar -zxvf qlib_bin.tar.gz -C E:/Database/.qlib/qlib_data/cn_data --strip-components=2
```