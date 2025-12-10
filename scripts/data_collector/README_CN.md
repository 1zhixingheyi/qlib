# 数据收集器 (Data Collector)

## 简介

用于数据收集的脚本集合

- **yahoo**: 从 *Yahoo Finance* 获取 *美国/中国* 股票数据
- **fund**: 从 *http://fund.eastmoney.com* 获取基金数据
- **cn_index**: 从 *http://www.csindex.com.cn* 获取 *中国指数* 数据，如 *沪深300/中证100*
- **us_index**: 从 *https://en.wikipedia.org/wiki* 获取 *美国指数* 数据，如 *标普500/纳斯达克100/道琼斯/标普400*
- **contrib**: 一些辅助功能的脚本

## 自定义数据收集

> 具体实现参考：https://github.com/microsoft/qlib/tree/main/scripts/data_collector/yahoo

1. 在当前目录下创建数据集代码目录
2. 添加 `collector.py`
   - 添加收集器类：
     ```python
     CUR_DIR = Path(__file__).resolve().parent
     sys.path.append(str(CUR_DIR.parent.parent))
     from data_collector.base import BaseCollector, BaseNormalize, BaseRun
     class UserCollector(BaseCollector):
         ...
     ```
   - 添加标准化类：
     ```python
     class UserNormalize(BaseNormalize):
         ...
     ```
   - 添加 `CLI` 类：
     ```python
     class Run(BaseRun):
         ...
     ```
3. 添加 `README.md`
4. 添加 `requirements.txt`

## 数据集描述

|             | 基础数据                                                                                                       |
|------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------|
| **特征**    | **价格/成交量**: <br>&nbsp;&nbsp; - $close/$open/$low/$high/$volume/$change/$factor                             |
| **日历**    | **\<频率>.txt**: <br>&nbsp;&nbsp; - day.txt<br>&nbsp;&nbsp;  - 1min.txt                                          |
| **工具**    | **\<市场>.txt**: <br>&nbsp;&nbsp; - 必需：**all.txt**； <br>&nbsp;&nbsp;  - csi300.txt/csi500.txt/sp500.txt |

- **特征**: 数据，**数字格式**
  - 如果未**复权**，**factor=1**

### 数据依赖组件

> 为确保组件正常运行，需要相应的依赖数据

| 组件          | 必需数据                                     |
|---------------|---------------------------------------------|
| 数据检索      | 特征、日历、工具                            |
| 回测          | **特征[价格/成交量]**、日历、工具           |