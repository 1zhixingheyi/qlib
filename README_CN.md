[![Python Versions](https://img.shields.io/pypi/pyversions/pyqlib.svg?logo=python&logoColor=white)](https://pypi.org/project/pyqlib/#files)
[![Platform](https://img.shields.io/badge/platform-linux%20%7C%20windows%20%7C%20macos-lightgrey)](https://pypi.org/project/pyqlib/#files)
[![PypI Versions](https://img.shields.io/pypi/v/pyqlib)](https://pypi.org/project/pyqlib/#history)
[![Upload Python Package](https://github.com/microsoft/qlib/workflows/Upload%20Python%20Package/badge.svg)](https://pypi.org/project/pyqlib/)
[![Github Actions Test Status](https://github.com/microsoft/qlib/workflows/Test/badge.svg?branch=main)](https://github.com/microsoft/qlib/actions)
[![Documentation Status](https://readthedocs.org/projects/qlib/badge/?version=latest)](https://qlib.readthedocs.io/en/latest/?badge=latest)
[![License](https://img.shields.io/pypi/l/pyqlib)](LICENSE)
[![Join the chat at https://gitter.im/Microsoft/qlib](https://badges.gitter.im/Microsoft/qlib.svg)](https://gitter.im/Microsoft/qlib?utm_source=badge&utm_medium=badge&utm_campaign=pr-badge&utm_content=badge)

## :newspaper: **最新功能发布** &nbsp;   :sparkling_heart:

近期发布的功能特性

### 推出 <a href="https://github.com/microsoft/RD-Agent"><img src="docs/_static/img/rdagent_logo.png" alt="RD_Agent" style="height: 2em"></a>: 基于LLM的自主进化工业数据驱动研发代理

我们荣幸地宣布发布 **RD-Agent**📢，这是一个强大的工具，支持量化投资研发中的自动化因子挖掘和模型优化。

RD-Agent现已在[GitHub](https://github.com/microsoft/RD-Agent)上发布，欢迎为我们加星🌟！

了解更多信息，请访问我们的[♾️演示页面](https://rdagent.azurewebsites.net/)。在这里，您可以找到英文和中文的演示视频，帮助您更好地理解RD-Agent的场景和用法。

我们为您准备了多个演示视频：
| 场景 | 英文演示视频 | 中文演示视频 |
| --                      | ------    | ------    |
| 量化因子挖掘 | [链接](https://rdagent.azurewebsites.net/factor_loop?lang=en) | [链接](https://rdagent.azurewebsites.net/factor_loop?lang=zh) |
| 从研报中进行量化因子挖掘 | [链接](https://rdagent.azurewebsites.net/report_factor?lang=en) | [链接](https://rdagent.azurewebsites.net/report_factor?lang=zh) |
| 量化模型优化 | [链接](https://rdagent.azurewebsites.net/model_loop?lang=en) | [链接](https://rdagent.azurewebsites.net/model_loop?lang=zh) |

- 📃**论文**: [R&D-Agent-Quant: A Multi-Agent Framework for Data-Centric Factors and Model Joint Optimization](https://arxiv.org/abs/2505.15155)
- 👾**代码**: https://github.com/microsoft/RD-Agent/
```BibTeX
@misc{li2025rdagentquant,
    title={R\&D-Agent-Quant: A Multi-Agent Framework for Data-Centric Factors and Model Joint Optimization},
    author={Yuante Li and Xu Yang and Xiao Yang and Minrui Xu and Xisen Wang and Weiqing Liu and Jiang Bian},
    year={2025},
    eprint={2505.15155},
    archivePrefix={arXiv},
    primaryClass={cs.AI}
}
```
![image](https://github.com/user-attachments/assets/3198bc10-47ba-4ee0-8a8e-46d5ce44f45d)

***

| 功能特性 | 状态 |
| --                      | ------    |
| [R&D-Agent-Quant](https://arxiv.org/abs/2505.15155) 已发布 | 将R&D-Agent应用于Qlib进行量化交易 |
| BPQP端到端学习 | 📈即将推出！([正在审核](https://github.com/microsoft/qlib/pull/1863)) |
| 🔥LLM驱动的自动量化工厂🔥 | 🚀 2024年8月8日在[♾️RD-Agent](https://github.com/microsoft/RD-Agent)中发布 |
| KRNN和Sandwich模型 | :chart_with_upwards_trend: 2023年5月26日[发布](https://github.com/microsoft/qlib/pull/1414/) |
| 发布Qlib v0.9.0 | :octocat: 2022年12月9日[发布](https://github.com/microsoft/qlib/releases/tag/v0.9.0) |
| 强化学习框架 | :hammer: :chart_with_upwards_trend: 2022年11月10日发布。[#1332](https://github.com/microsoft/qlib/pull/1332), [#1322](https://github.com/microsoft/qlib/pull/1322), [#1316](https://github.com/microsoft/qlib/pull/1316),[#1299](https://github.com/microsoft/qlib/pull/1299),[#1263](https://github.com/microsoft/qlib/pull/1263), [#1244](https://github.com/microsoft/qlib/pull/1244), [#1169](https://github.com/microsoft/qlib/pull/1169), [#1125](https://github.com/microsoft/qlib/pull/1125), [#1076](https://github.com/microsoft/qlib/pull/1076)|
| HIST和IGMTF模型 | :chart_with_upwards_trend: 2022年4月10日[发布](https://github.com/microsoft/qlib/pull/1040) |
| Qlib [notebook教程](https://github.com/microsoft/qlib/tree/main/examples/tutorial) | 📖 2022年4月7日[发布](https://github.com/microsoft/qlib/pull/1037) |
| Ibovespa指数数据 | :rice: 2022年4月6日[发布](https://github.com/microsoft/qlib/pull/990) |
| 时点数据库 | :hammer: 2022年3月10日[发布](https://github.com/microsoft/qlib/pull/343) |
| Arctic Provider后端和订单簿数据示例 | :hammer: 2022年1月17日[发布](https://github.com/microsoft/qlib/pull/744) |
| 基于元学习的框架和DDG-DA  | :chart_with_upwards_trend:  :hammer: 2022年1月10日[发布](https://github.com/microsoft/qlib/pull/743) |
| 基于规划的组合优化 | :hammer: 2021年12月28日[发布](https://github.com/microsoft/qlib/pull/754) |
| 发布Qlib v0.8.0 | :octocat: 2021年12月8日[发布](https://github.com/microsoft/qlib/releases/tag/v0.8.0) |
| ADD模型 | :chart_with_upwards_trend: 2021年11月22日[发布](https://github.com/microsoft/qlib/pull/704) |
| ADARNN模型 | :chart_with_upwards_trend: 2021年11月14日[发布](https://github.com/microsoft/qlib/pull/689) |
| TCN模型 | :chart_with_upwards_trend: 2021年11月4日[发布](https://github.com/microsoft/qlib/pull/668) |
| 嵌套决策框架 | :hammer: 2021年10月1日[发布](https://github.com/microsoft/qlib/pull/438)。[示例](https://github.com/microsoft/qlib/blob/main/examples/nested_decision_execution/workflow.py)和[文档](https://qlib.readthedocs.io/en/latest/component/highfreq.html) |
| 时间路径适配器(TRA) | :chart_with_upwards_trend: 2021年7月30日[发布](https://github.com/microsoft/qlib/pull/531) |
| Transformer和Localformer | :chart_with_upwards_trend: 2021年7月22日[发布](https://github.com/microsoft/qlib/pull/508) |
| 发布Qlib v0.7.0 | :octocat: 2021年7月12日[发布](https://github.com/microsoft/qlib/releases/tag/v0.7.0) |
| TCTS模型 | :chart_with_upwards_trend: 2021年7月1日[发布](https://github.com/microsoft/qlib/pull/491) |
| 在线服务和自动模型滚动 | :hammer:  2021年5月17日[发布](https://github.com/microsoft/qlib/pull/290) |
| DoubleEnsemble模型 | :chart_with_upwards_trend: 2021年3月2日[发布](https://github.com/microsoft/qlib/pull/286) |
| 高频数据处理示例 | :hammer: 2021年2月5日[发布](https://github.com/microsoft/qlib/pull/257)  |
| 高频交易示例 | :chart_with_upwards_trend: 2021年1月28日[部分代码发布](https://github.com/microsoft/qlib/pull/227)  |
| 高频数据(1分钟) | :rice: 2021年1月27日[发布](https://github.com/microsoft/qlib/pull/221) |
| Tabnet模型 | :chart_with_upwards_trend: 2021年1月22日[发布](https://github.com/microsoft/qlib/pull/205) |

2021年之前发布的功能未在此列出。

<p align="center">
  <img src="docs/_static/img/logo/1.png" />
</p>

Qlib是一个开源的面向AI的量化投资平台，旨在通过AI技术在量化投资中实现潜力、赋能研究和创造价值，从探索想法到实施生产的全流程。Qlib支持多样化的机器学习建模范式，包括监督学习、市场动态建模和强化学习。

越来越多的多样化范式下的SOTA量化研究工作/论文在Qlib中发布，以协作解决量化投资中的关键挑战。例如，1)使用监督学习从丰富异构的金融数据中挖掘市场的复杂非线性模式，2)使用自适应概念漂移技术建模金融市场的动态特性，3)使用强化学习建模连续投资决策并帮助投资者优化交易策略。

它包含了完整的数据处理、模型训练、回测的机器学习流水线；并覆盖了量化投资的整个链条：Alpha挖掘、风险建模、组合优化和订单执行。
更多详情，请参考我们的论文["Qlib: An AI-oriented Quantitative Investment Platform"](https://arxiv.org/abs/2009.11189)。

<table>
  <tbody>
    <tr>
      <th>框架、教程、数据和DevOps</th>
      <th>量化研究中的主要挑战和解决方案</th>
    </tr>
    <tr>
      <td>
        <li><a href="#plans"><strong>规划</strong></a></li>
        <li><a href="#framework-of-qlib">Qlib框架</a></li>
        <li><a href="#quick-start">快速开始</a></li>
          <ul dir="auto">
            <li type="circle"><a href="#installation">安装</a> </li>
            <li type="circle"><a href="#data-preparation">数据准备</a></li>
            <li type="circle"><a href="#auto-quant-research-workflow">自动量化研究工作流</a></li>
            <li type="circle"><a href="#building-customized-quant-research-workflow-by-code">通过代码构建自定义量化研究工作流</a></li></ul>
        <li><a href="#quant-dataset-zoo"><strong>量化数据集库</strong></a></li>
        <li><a href="#learning-framework">学习框架</a></li>
        <li><a href="#more-about-qlib">更多关于Qlib</a></li>
        <li><a href="#offline-mode-and-online-mode">离线模式和在线模式</a>
        <ul>
          <li type="circle"><a href="#performance-of-qlib-data-server">Qlib数据服务器的性能</a></li></ul>
        <li><a href="#related-reports">相关报告</a></li>
        <li><a href="#contact-us">联系我们</a></li>
        <li><a href="#contributing">贡献</a></li>
      </td>
      <td valign="baseline">
        <li><a href="#main-challenges--solutions-in-quant-research">量化研究中的主要挑战与解决方案</a>
          <ul>
            <li type="circle"><a href="#forecasting-finding-valuable-signalspatterns">预测：发现有价值的信号/模式</a>
              <ul>
                <li type="disc"><a href="#quant-model-paper-zoo"><strong>量化模型（论文）库</strong></a>
                  <ul>
                    <li type="circle"><a href="#run-a-single-model">运行单个模型</a></li>
                    <li type="circle"><a href="#run-multiple-models">运行多个模型</a></li>
                  </ul>
                </li>
              </ul>
            </li>
          <li type="circle"><a href="#adapting-to-market-dynamics">适应市场动态</a></li>
          <li type="circle"><a href="#reinforcement-learning-modeling-continuous-decisions">强化学习：建模连续决策</a></li>
          </ul>
        </li>
      </td>
    </tr>
  </tbody>
</table>

# 规划
正在开发的新功能（按预计发布时间排序）。
您对这些功能的反馈非常重要。

# Qlib框架

<div style="align: center">
<img src="docs/_static/img/framework-abstract.jpg" />
</div>

Qlib的高层框架如上所示（用户在深入细节时可以找到Qlib设计的[详细框架](https://qlib.readthedocs.io/en/latest/introduction/introduction.html#framework)）。
组件被设计为松耦合模块，每个组件都可以独立使用。

Qlib提供了强大的基础设施来支持量化研究。[数据](https://qlib.readthedocs.io/en/latest/component/data.html)始终是重要的部分。
设计了强大的学习框架来支持多样化的学习范式（例如[强化学习](https://qlib.readthedocs.io/en/latest/component/rl.html)、[监督学习](https://qlib.readthedocs.io/en/latest/component/workflow.html#model-section)）和不同级别的模式（例如[市场动态建模](https://qlib.readthedocs.io/en/latest/component/meta.html)）。
通过建模市场，[交易策略](https://qlib.readthedocs.io/en/latest/component/strategy.html)将生成将被执行的交易决策。多个不同级别或粒度的交易策略和执行器可以[嵌套在一起进行优化和运行](https://qlib.readthedocs.io/en/latest/component/highfreq.html)。
最后，将提供全面的[分析](https://qlib.readthedocs.io/en/latest/component/report.html)，模型可以低成本地[在线服务](https://qlib.readthedocs.io/en/latest/component/online.html)。

# 快速开始

本快速开始指南试图演示：
1. 使用_Qlib_构建完整的量化研究工作流并尝试您的想法非常容易。
2. 虽然使用*公共数据*和*简单模型*，但机器学习技术在实际量化投资中**效果很好**。

这是一个快速的[演示](https://terminalizer.com/view/3f24561a4470)，展示了如何安装``Qlib``并使用``qrun``运行LightGBM。**但是**，请确保您已按照[说明](#data-preparation)准备了数据。

## 安装

此表展示了``Qlib``支持的Python版本：
|               | 使用pip安装      | 从源码安装  |        绘图        |
| ------------- |:---------------------:|:--------------------:|:------------------:|
| Python 3.8    | :heavy_check_mark:    | :heavy_check_mark:   | :heavy_check_mark: |
| Python 3.9    | :heavy_check_mark:    | :heavy_check_mark:   | :heavy_check_mark: |
| Python 3.10   | :heavy_check_mark:    | :heavy_check_mark:   | :heavy_check_mark: |
| Python 3.11   | :heavy_check_mark:    | :heavy_check_mark:   | :heavy_check_mark: |
| Python 3.12   | :heavy_check_mark:    | :heavy_check_mark:   | :heavy_check_mark: |

**注意**:
1. **建议**使用Conda来管理Python环境。在某些情况下，在`conda`环境之外使用Python可能会导致缺少头文件，造成某些软件包安装失败。
2. 请注意，在Python 3.6中安装cython会在从源码安装``Qlib``时引发一些错误。如果用户在他们的机器上使用Python 3.6，建议将Python*升级*到3.8或更高版本，或使用`conda`的Python从源码安装``Qlib``。

### 使用pip安装
用户可以按照以下命令轻松地通过pip安装``Qlib``。

```bash
  pip install pyqlib
```

**注意**: pip将安装最新的稳定版qlib。但是，qlib的主分支正在积极开发中。如果您想测试主分支中的最新脚本或功能。请使用以下方法安装qlib。

### 从源码安装
此外，用户可以按照以下步骤通过源代码安装最新的开发版``Qlib``：

* 在从源码安装``Qlib``之前，用户需要安装一些依赖项：

  ```bash
  pip install numpy
  pip install --upgrade cython
  ```

* 克隆仓库并按如下方式安装``Qlib``。
    ```bash
    git clone https://github.com/microsoft/qlib.git && cd qlib
    pip install .  # 开发建议使用`pip install -e .[dev]`。查看docs/developer/code_standard_and_dev_guide.rst中的详细信息
    ```

**技巧**: 如果您在环境中安装`Qlib`或运行示例失败，将您的步骤与[CI工作流](.github/workflows/test_qlib_from_source.yml)进行比较可能会帮助您找到问题。

**Mac技巧**: 如果您使用带有M1的Mac，在为LightGBM构建wheel时可能会遇到问题，这是由于缺少OpenMP的依赖项。要解决此问题，首先用``brew install libomp``安装openmp，然后运行``pip install .``来成功构建它。

## 数据准备
❗ 由于更严格的数据安全政策，官方数据集暂时被禁用。您可以尝试社区贡献的[此数据源](https://github.com/chenditc/investment_data/releases)。
以下是下载最新数据的示例。
```bash
wget https://github.com/chenditc/investment_data/releases/latest/download/qlib_bin.tar.gz
mkdir -p E:/Database/.qlib/qlib_data/cn_data
tar -zxvf qlib_bin.tar.gz -C E:/Database/.qlib/qlib_data/cn_data --strip-components=1
rm -f qlib_bin.tar.gz
```

下面的官方数据集将在不久的将来恢复。

----

通过运行以下代码加载和准备数据：

### 使用模块获取
  ```bash
  # 获取1日数据
  python -m qlib.cli.data qlib_data --target_dir E:/Database/.qlib/qlib_data/cn_data --region cn

  # 获取1分钟数据
  python -m qlib.cli.data qlib_data --target_dir E:/Database/.qlib/qlib_data/cn_data_1min --region cn --interval 1min

  ```

### 从源码获取

  ```bash
  # 获取1日数据
  python scripts/get_data.py qlib_data --target_dir E:/Database/.qlib/qlib_data/cn_data --region cn

  # 获取1分钟数据
  python scripts/get_data.py qlib_data --target_dir E:/Database/.qlib/qlib_data/cn_data_1min --region cn --interval 1min

  ```

此数据集由[爬虫脚本](scripts/data_collector/)收集的公共数据创建，已在同一仓库中发布。
用户可以使用它创建相同的数据集。[数据集描述](https://github.com/microsoft/qlib/tree/main/scripts/data_collector#description-of-dataset)

*请**注意**，数据是从[Yahoo Finance](https://finance.yahoo.com/lookup)收集的，数据可能不完美。
如果您有高质量的数据集，我们建议用户准备自己的数据。更多信息，用户可以参考[相关文档](https://qlib.readthedocs.io/en/latest/component/data.html#converting-csv-format-into-qlib-format)*。

### 日频率数据的自动更新（来自yahoo finance）
  > 如果用户只想在历史数据上尝试他们的模型和策略，此步骤是*可选的*。
  >
  > 建议用户手动更新一次数据（--trading_date 2021-05-25），然后将其设置为自动更新。
  >
  > **注意**: 用户不能基于Qlib提供的离线数据增量更新数据（某些字段被删除以减少数据大小）。用户应该[yahoo collector](https://github.com/microsoft/qlib/tree/main/scripts/data_collector/yahoo#automatic-update-of-daily-frequency-datafrom-yahoo-finance)从头开始下载Yahoo数据，然后增量更新它。
  >
  > 更多信息，请参考：[yahoo collector](https://github.com/microsoft/qlib/tree/main/scripts/data_collector/yahoo#automatic-update-of-daily-frequency-datafrom-yahoo-finance)

  * 每个交易日自动将数据更新到"qlib"目录(Linux)
      * 使用*crontab*: `crontab -e`
      * 设置定时任务：

        ```
        * * * * 1-5 python <script path> update_data_to_bin --qlib_data_1d_dir <user data dir>
        ```
        * **script path**: *scripts/data_collector/yahoo/collector.py*

  * 手动更新数据
      ```
      python scripts/data_collector/yahoo/collector.py update_data_to_bin --qlib_data_1d_dir <user data dir> --trading_date <start date> --end_date <end date>
      ```
      * *trading_date*: 交易日开始时间
      * *end_date*: 交易日结束时间（不包括）

### 检查数据的健康状况
  * 我们提供了一个脚本来检查数据的健康状况，您可以运行以下命令来检查数据是否健康。
    ```
    python scripts/check_data_health.py check_data --qlib_dir E:/Database/.qlib/qlib_data/cn_data
    ```
  * 当然，您也可以添加一些参数来调整测试结果，例如这样。
    ```
    python scripts/check_data_health.py check_data --qlib_dir E:/Database/.qlib/qlib_data/cn_data --missing_data_num 30055 --large_step_threshold_volume 94485 --large_step_threshold_price 20
    ```
  * 如果您想更多了解`check_data_health`，请参考[文档](https://qlib.readthedocs.io/en/latest/component/data.html#checking-the-health-of-the-data)。

## Docker镜像
1. 从docker hub仓库拉取docker镜像
    ```bash
    docker pull pyqlib/qlib_image_stable:stable
    ```
2. 启动新的Docker容器
    ```bash
    docker run -it --name <container name> -v <Mounted local directory>:/app pyqlib/qlib_image_stable:stable
    ```
3. 此时您在docker环境中，可以运行qlib脚本。示例：
    ```bash
    >>> python scripts/get_data.py qlib_data --name qlib_data_simple --target_dir E:/Database/.qlib/qlib_data/cn_data --interval 1d --region cn
    >>> python qlib/cli/run.py examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml
    ```
4. 退出容器
    ```bash
    >>> exit
    ```
5. 重启容器
    ```bash
    docker start -i -a <container name>
    ```
6. 停止容器
    ```bash
    docker stop <container name>
    ```
7. 删除容器
    ```bash
    docker rm <container name>
    ```
8. 如果您想了解更多信息，请参考[文档](https://qlib.readthedocs.io/en/latest/developer/how_to_build_image.html)。

## 自动量化研究工作流
Qlib提供了一个名为`qrun`的工具来自动运行整个工作流（包括构建数据集、训练模型、回测和评估）。您可以按照以下步骤启动自动量化研究工作流并进行图形化报告分析：

1. 量化研究工作流：使用lightgbm工作流配置运行`qrun`([workflow_config_lightgbm_Alpha158.yaml](examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml))如下。
    ```bash
      cd examples  # 避免在包含`qlib`的目录下运行程序
      qrun benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml
    ```
    如果用户想在调试模式下使用`qrun`，请使用以下命令：
    ```bash
    python -m pdb qlib/cli/run.py examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml
    ```
    `qrun`的结果如下，有关结果的更多解释，请参考[文档](https://qlib.readthedocs.io/en/latest/component/strategy.html#result)。

    ```bash

    '以下是无成本超额收益的分析结果。'
                           risk
    mean               0.000708
    std                0.005626
    annualized_return  0.178316
    information_ratio  1.996555
    max_drawdown      -0.081806
    '以下是含成本的超额收益分析结果。'
                           risk
    mean               0.000512
    std                0.005626
    annualized_return  0.128982
    information_ratio  1.444287
    max_drawdown      -0.091078
    ```
    以下是`qrun`和[工作流](https://qlib.readthedocs.io/en/latest/component/workflow.html)的详细文档。

2. 图形化报告分析：首先，运行`python -m pip install .[analysis]`以安装所需的依赖项。然后使用`jupyter notebook`运行`examples/workflow_by_code.ipynb`以获取图形化报告。
    - 预测信号（模型预测）分析
      - 分组的累计收益
      ![Cumulative Return](https://github.com/microsoft/qlib/blob/main/docs/_static/img/analysis/analysis_model_cumulative_return.png)
      - 收益分布
      ![long_short](https://github.com/microsoft/qlib/blob/main/docs/_static/img/analysis/analysis_model_long_short.png)
      - 信息系数(IC)
      ![Information Coefficient](https://github.com/microsoft/qlib/blob/main/docs/_static/img/analysis/analysis_model_IC.png)
      ![Monthly IC](https://github.com/microsoft/qlib/blob/main/docs/_static/img/analysis/analysis_model_monthly_IC.png)
      ![IC](https://github.com/microsoft/qlib/blob/main/docs/_static/img/analysis/analysis_model_NDQ.png)
      - 预测信号（模型预测）的自相关
      ![Auto Correlation](https://github.com/microsoft/qlib/blob/main/docs/_static/img/analysis/analysis_model_auto_correlation.png)

    - 组合分析
      - 回测收益
      ![Report](https://github.com/microsoft/qlib/blob/main/docs/_static/img/analysis/report.png)
   - 上述结果的[解释](https://qlib.readthedocs.io/en/latest/component/report.html)

## 通过代码构建自定义量化研究工作流
自动工作流可能不适合所有量化研究人员的研究工作流。为了支持灵活的量化研究工作流，Qlib还提供了模块化接口，允许研究人员通过代码构建自己的工作流。[这里](examples/workflow_by_code.ipynb)是通过代码构建自定义量化研究工作流的演示。

# 量化研究中的主要挑战与解决方案
量化投资是一个非常独特的场景，有许多关键挑战需要解决。
目前，Qlib为其中一些挑战提供了一些解决方案。

## 预测：发现有价值的信号/模式
准确预测股票价格趋势是构建盈利投资组合的重要部分。
然而，金融市场中存在大量不同格式的数据，这使得构建预测模型具有挑战性。

越来越多的专注于构建预测模型以挖掘复杂金融数据中有价值信号/模式的SOTA量化研究工作/论文在`Qlib`中发布

### [量化模型（论文）库](examples/benchmarks)

这里是在`Qlib`上构建的模型列表：
- [基于XGBoost的GBDT (Tianqi Chen, et al. KDD 2016)](examples/benchmarks/XGBoost/)
- [基于LightGBM的GBDT (Guolin Ke, et al. NIPS 2017)](examples/benchmarks/LightGBM/)
- [基于Catboost的GBDT (Liudmila Prokhorenkova, et al. NIPS 2018)](examples/benchmarks/CatBoost/)
- [基于pytorch的MLP](examples/benchmarks/MLP/)
- [基于pytorch的LSTM (Sepp Hochreiter, et al. Neural computation 1997)](examples/benchmarks/LSTM/)
- [基于pytorch的GRU (Kyunghyun Cho, et al. 2014)](examples/benchmarks/GRU/)
- [基于pytorch的ALSTM (Yao Qin, et al. IJCAI 2017)](examples/benchmarks/ALSTM)
- [基于pytorch的GATs (Petar Velickovic, et al. 2017)](examples/benchmarks/GATs/)
- [基于pytorch的SFM (Liheng Zhang, et al. KDD 2017)](examples/benchmarks/SFM/)
- [基于tensorflow的TFT (Bryan Lim, et al. International Journal of Forecasting 2019)](examples/benchmarks/TFT/)
- [基于pytorch的TabNet (Sercan O. Arik, et al. AAAI 2019)](examples/benchmarks/TabNet/)
- [基于LightGBM的DoubleEnsemble (Chuheng Zhang, et al. ICDM 2020)](examples/benchmarks/DoubleEnsemble/)
- [基于pytorch的TCTS (Xueqing Wu, et al. ICML 2021)](examples/benchmarks/TCTS/)
- [基于pytorch的Transformer (Ashish Vaswani, et al. NeurIPS 2017)](examples/benchmarks/Transformer/)
- [基于pytorch的Localformer (Juyong Jiang, et al.)](examples/benchmarks/Localformer/)
- [基于pytorch的TRA (Hengxu, Dong, et al. KDD 2021)](examples/benchmarks/TRA/)
- [基于pytorch的TCN (Shaojie Bai, et al. 2018)](examples/benchmarks/TCN/)
- [基于pytorch的ADARNN (YunTao Du, et al. 2021)](examples/benchmarks/ADARNN/)
- [基于pytorch的ADD (Hongshun Tang, et al.2020)](examples/benchmarks/ADD/)
- [基于pytorch的IGMTF (Wentao Xu, et al.2021)](examples/benchmarks/IGMTF/)
- [基于pytorch的HIST (Wentao Xu, et al.2021)](examples/benchmarks/HIST/)
- [基于pytorch的KRNN](examples/benchmarks/KRNN/)
- [基于pytorch的Sandwich](examples/benchmarks/Sandwich/)

我们高度欢迎新的量化模型的PR。

每个模型在`Alpha158`和`Alpha360`数据集上的性能可以在[这里](examples/benchmarks/README.md)找到。

### 运行单个模型
上面列出的所有模型都可以使用``Qlib``运行。用户可以通过[benchmarks](examples/benchmarks)文件夹找到我们提供的配置文件和模型的一些详细信息。更多信息可以在上面列出的模型文件中检索。

`Qlib`提供了三种不同的方式来运行单个模型，用户可以选择最适合他们情况的方式：
- 用户可以使用上面提到的工具`qrun`从配置文件运行模型的工作流。
- 用户可以基于`examples`文件夹中列出的[一个](examples/workflow_by_code.py)创建`workflow_by_code` python脚本。

- 用户可以使用`examples`文件夹中列出的脚本[`run_all_model.py`](examples/run_all_model.py)来运行模型。以下是使用的具体shell命令示例：`python run_all_model.py run --models=lightgbm`，其中`--models`参数可以采用上面列出的任意数量的模型（可用模型可以在[benchmarks](examples/benchmarks/)中找到）。更多用例，请参考文件的[文档字符串](examples/run_all_model.py)。
    - **注意**: 每个基线有不同的环境依赖，请确保您的Python版本与要求一致（例如，由于`tensorflow==1.15.0`的限制，TFT只支持Python 3.6~3.7）

### 运行多个模型
`Qlib`还提供了一个脚本[`run_all_model.py`](examples/run_all_model.py)，可以为多个迭代运行多个模型。（**注意**: 该脚本目前只支持*Linux*。其他操作系统将在未来得到支持。此外，它也不支持多次并行运行同一模型，这也将在未来的开发中修复。）

该脚本将为每个模型创建一个独特的虚拟环境，并在训练后删除环境。因此，只会生成和存储`IC`和`backtest`等实验结果。

以下是运行所有模型10个迭代的示例：
```python
python run_all_model.py run 10
```

它还提供了立即运行特定模型的API。更多用例，请参考文件的[文档字符串](examples/run_all_model.py)。

### 破坏性变更
在`pandas`中，`group_key`是`groupby`方法的参数之一。从`pandas`的1.5版到2.0版，`group_key`的默认值已从`no default`更改为`True`，这将导致qlib在操作过程中报告错误。所以我们设置`group_key=False`，但不保证某些程序会正确运行，包括：
* qlib\examples\rl_order_execution\scripts\gen_training_orders.py
* qlib\examples\benchmarks\TRA\src\dataset.MTSDatasetH.py
* qlib\examples\benchmarks\TFT\tft.py

## [适应市场动态](examples/benchmarks_dynamic)

由于金融市场的非平稳环境特性，数据分布在不同时期可能会发生变化，这使得基于训练数据构建的模型在未来测试数据上的性能下降。
因此，使预测模型/策略适应市场动态对模型/策略的性能非常重要。

这里是在`Qlib`上构建的解决方案列表：
- [滚动重新训练](examples/benchmarks_dynamic/baseline/)
- [基于pytorch的DDG-DA (Wendi, et al. AAAI 2022)](examples/benchmarks_dynamic/DDG-DA/)

## 强化学习：建模连续决策
Qlib现在支持强化学习，这是一个旨在建模连续投资决策的功能。此功能通过从与环境交互中学习来最大化某种累积奖励概念，帮助投资者优化交易策略。

这里是在`Qlib`上构建的按场景分类的解决方案列表。

### [订单执行的强化学习](examples/rl_order_execution)
[这里](https://qlib.readthedocs.io/en/latest/component/rl/overall.html#order-execistration)是此场景的介绍。下面的所有方法都在[这里](examples/rl_order_execution)进行比较。
- [TWAP](examples/rl_order_execution/exp_configs/backtest_twap.yml)
- [PPO: "An End-to-End Optimal Trade Execution Framework based on Proximal Policy Optimization", IJCAL 2020](examples/rl_order_execution/exp_configs/backtest_ppo.yml)
- [OPDS: "Universal Trading for Order Execution with Oracle Policy Distillation", AAAI 2021](examples/rl_order_execution/exp_configs/backtest_opds.yml)

# 量化数据集库
数据集在量化中扮演着非常重要的角色。这里是在`Qlib`上构建的数据集列表：

| 数据集                                    | 美国市场 | 中国市场 |
| --                                         | --        | --           |
| [Alpha360](./qlib/contrib/data/handler.py) |  √        |  √           |
| [Alpha158](./qlib/contrib/data/handler.py) |  √        |  √           |

[这里](https://qlib.readthedocs.io/en/latest/advanced/alpha.html)是使用`Qlib`构建数据集的教程。
我们高度欢迎您为构建新的量化数据集做出PR贡献。

# 学习框架
Qlib高度可定制，其许多组件都是可学习的。
可学习组件是`预测模型`和`交易代理`的实例。它们基于`学习框架`层进行学习，然后应用于`工作流`层中的多个场景。
学习框架也利用`工作流`层（例如，共享`信息提取器`，基于`执行环境`创建环境）。

根据学习范式，它们可以分为强化学习和监督学习。
- 对于监督学习，详细文档可以在[这里](https://qlib.readthedocs.io/en/latest/component/model.html)找到。
- 对于强化学习，详细文档可以在[这里](https://qlib.readthedocs.io/en/latest/component/rl.html)找到。Qlib的RL学习框架利用`工作流`层中的`执行环境`来创建环境。值得注意的是，也支持`嵌套执行器`。这使用户能够一起优化不同级别的策略/模型/代理（例如，为特定组合管理策略优化订单执行策略）。

# 更多关于Qlib
如果您想快速浏览qlib最常用的组件，可以尝试[这里](examples/tutorial/)的notebook。

详细文档组织在[docs](docs/)中。
需要[Sphinx](http://www.sphinx-doc.org)和readthedocs主题来构建html格式的文档。
```bash
cd docs/
conda install sphinx sphinx_rtd_theme -y
# 否则，您可以使用pip安装它们
# pip install sphinx sphinx_rtd_theme
make html
```
您也可以直接在线查看[最新文档](http://qlib.readthedocs.io/)。

Qlib正在积极和持续的开发中。我们的计划在路线图中，作为[github项目](https://github.com/microsoft/qlib/projects/1)进行管理。

# 离线模式和在线模式
Qlib的数据服务器可以部署为`离线`模式或`在线`模式。默认模式是离线模式。

在`离线`模式下，数据将在本地部署。

在`在线`模式下，数据将部署为共享数据服务。数据及其缓存将由所有客户端共享。由于更高的缓存命中率，数据检索性能预期将得到改善。它也将消耗更少的磁盘空间。在线模式的文档可以在[Qlib-Server](https://qlib-server.readthedocs.io/)中找到。在线模式可以使用[基于Azure CLI的脚本](https://qlib-server.readthedocs.io/en/latest/build.html#one-click-deployment-in-azure)自动部署。在线数据服务器的源代码可以在[Qlib-Server仓库](https://github.com/microsoft/qlib-server)中找到。

## Qlib数据服务器的性能
数据处理性能对像AI技术这样的数据驱动方法很重要。作为面向AI的平台，Qlib提供了数据存储和数据处理的解决方案。为了展示Qlib数据服务器的性能，我们将其与其他几种数据存储解决方案进行了比较。

我们通过完成相同的任务来评估几种存储解决方案的性能，
该任务从股票市场的基本OHLCV日数据（每天800只股票，从2007年到2020年）创建数据集（14个特征/因子）。任务涉及数据查询和处理。

|                         | HDF5      | MySQL     | MongoDB   | InfluxDB  | Qlib -E -D  | Qlib +E -D   | Qlib +E +D  |
| --                      | ------    | ------    | --------  | --------- | ----------- | ------------ | ----------- |
| Total (1CPU) (seconds)  | 184.4±3.7 | 365.3±7.5 | 253.6±6.7 | 368.2±3.6 | 147.0±8.8   | 47.6±1.0     | **7.4±0.3** |
| Total (64CPU) (seconds) |           |           |           |           | 8.8±0.6     | **4.2±0.2**  |             |
* `+(-)E` 表示有(无) `ExpressionCache`
* `+(-)D` 表示有(无) `DatasetCache`

大多数通用数据库花费太多时间加载数据。在查看了底层实现后，我们发现数据在通用数据库解决方案中经历了太多层接口和不必要的格式转换。
这样的开销大大减慢了数据加载过程。
Qlib数据以紧凑格式存储，高效地组合成用于科学计算的数组。

# 相关报告
- [Guide To Qlib: Microsoft's AI Investment Platform](https://analyticsindiamag.com/qlib/)
- [微软也搞AI量化平台？还是开源的！](https://mp.weixin.qq.com/s/47bP5YwxfTp2uTHjUBzJQQ)
- [微矿Qlib：业内首个AI量化投资开源平台](https://mp.weixin.qq.com/s/vsJv7lsgjEi-ALYUz4CvtQ)

# 联系我们
- 如果您有任何问题，请[在此处](https://github.com/microsoft/qlib/issues/new/choose)创建issue或在[gitter](https://gitter.im/Microsoft/qlib)中发送消息。
- 如果您想为`Qlib`做出贡献，请[创建pull requests](https://github.com/microsoft/qlib/compare)。
- 出于其他原因，欢迎您通过电子邮件([qlib@microsoft.com](mailto:qlib@microsoft.com))联系我们。
  - 我们正在招聘新成员（正式员工和实习生），欢迎您的简历！

加入IM讨论组：
|[Gitter](https://gitter.im/Microsoft/qlib)|
|----|
|![image](https://github.com/microsoft/qlib/blob/main/docs/_static/img/qrcode/gitter_qr.png)|

# 贡献
我们感谢所有贡献并感谢所有贡献者！
<a href="https://github.com/microsoft/qlib/graphs/contributors"><img src="https://contrib.rocks/image?repo=microsoft/qlib" /></a>

在2020年9月我们在Github上将Qlib作为开源项目发布之前，Qlib是我们组内的一个内部项目。不幸的是，内部提交历史没有被保留。我们组的许多成员也为Qlib贡献了很多，其中包括Ruihua Wang、Yinda Zhang、Haisu Yu、Shuyu Wang、Bochen Pang和[Dong Zhou](https://github.com/evanzd/evanzd)。特别感谢[Dong Zhou](https://github.com/evanzd/evanzd)，因为他提供了Qlib的初始版本。

## 指导

本项目欢迎贡献和建议。
**这里有一些提交pull request的[代码标准和开发指导](docs/developer/code_standard_and_dev_guide.rst)。**

做出贡献并不难。解决一个问题（也许只是回答[issues列表](https://github.com/microsoft/qlib/issues)或[gitter](https://gitter.im/Microsoft/qlib)中提出的问题），修复/发布错误，改进文档，甚至修复拼写错误都是对Qlib的重要贡献。

例如，如果您想为Qlib的文档/代码做出贡献，可以按照下图中的步骤操作。
<p align="center">
  <img src="https://github.com/demon143/qlib/blob/main/docs/_static/img/change%20doc.gif" />
</p>

如果您不知道如何开始贡献，可以参考以下示例。
| 类型 | 示例 |
| -- | -- |
| 解决问题 | [回答问题](https://github.com/microsoft/qlib/issues/749)；[发布](https://github.com/microsoft/qlib/issues/765)或[修复](https://github.com/microsoft/qlib/pull/792)错误 |
| 文档 | [改进文档质量](https://github.com/microsoft/qlib/pull/797/files)；[修复拼写错误](https://github.com/microsoft/qlib/pull/774) |
| 功能 |  实现一个[请求的功能](https://github.com/microsoft/qlib/projects)像[这样](https://github.com/microsoft/qlib/pull/754)；[重构接口](https://github.com/microsoft/qlib/pull/539/files) |
| 数据集 | [添加数据集](https://github.com/microsoft/qlib/pull/733) |
| 模型 |  实现一个[新模型](https://github.com/microsoft/qlib/pull/689)，[一些贡献模型的说明](https://github.com/microsoft/qlib/tree/main/examples/benchmarks#contributing) |

[Good first issues](https://github.com/microsoft/qlib/labels/good%20first%20issue)被标记以表明它们易于开始您的贡献。

您可以通过`rg 'TODO|FIXME' qlib`在Qlib中找到一些不完美的实现。

如果您想成为Qlib的维护者之一以做出更多贡献（例如帮助合并PR，分类问题），请通过电子邮件([qlib@microsoft.com](mailto:qlib@microsoft.com))联系我们。我们很乐意帮助升级您的权限。

## 许可证
大多数贡献要求您同意
贡献者许可协议（CLA），声明您有权并且确实授予我们
使用您贡献的权利。详情请访问https://cla.opensource.microsoft.com。

当您提交拉取请求时，CLA机器人将自动确定您是否需要提供
CLA并适当装饰PR（例如，状态检查，评论）。只需遵循机器人
提供的说明。您只需在使用我们CLA的所有仓库中执行一次此操作。

本项目已采用[Microsoft开源行为准则](https://opensource.microsoft.com/codeofconduct/)。
更多信息请参见[行为准则FAQ](https://opensource.microsoft.com/codeofconduct/faq/)或
联系[opencode@microsoft.com](mailto:opencode@microsoft.com)获取任何额外问题或意见。