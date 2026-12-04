# 江浙沪 PM2.5 短期预测

利用过去 48 小时的污染物观测与起报时已知的气象信息，预测江浙沪 25 城、212 个站点未来 24 小时的 PM2.5。本目录包含完整源码、原始数据、模型权重和实验结果，可以单独复制后运行。

## 先看实验结果

在 2018 年测试集的 24,330,653 个共同有效位置上，持久性基线 B1 的整体平均绝对误差（MAE）为 16.946，完整模型 A2 为 15.616，下降约 7.8%。第 1 小时沿用最近一次有效读数更准，从第 4 小时到第 24 小时 A2 的误差均低于 B1。历史气象的改善在三次训练中方向一致。在实测浓度达到或超过 100 的分组中，B1 的误差低于 A2。

| 要查的内容 | 位置 |
|---|---|
| 各模型、城市及预测时距的 MAE 和 RMSE | [汇总表](results/summary.csv)（`horizon=0` 表示合并 24 个时距） |
| 预报、污染水平及历史完整度分组 | [分组结果](results/scenarios.csv) |
| 苏州和徐州两个典型预测窗口 | [逐小时案例](results/cases.csv) |
| 输入数据、提取范围及校验值 | [数据摘要](data/dataset_summary.json)、[SHA-256 清单](data/manifest.json) |
| 空气质量和气象对齐 | [预处理源码](preprocessing/)、[空气质量审计](results/air_quality/)、[气象审计](results/weather/) |
| 持久性、日周期、TCN 与图模型 | [模型源码](models/)、[训练配置](config/settings.json)、[冻结权重与训练日志](checkpoints/) |
| 训练、评价、分组与复核 | [实验程序](experiments/)、[复核结果](results/release_verification.json) |

## 用随附权重复现测试结果

以下命令均在本目录运行。原实验使用 Python 3.10.20、PyTorch 2.7.1、CUDA 12.8 和 RTX 5080。先在 Python 环境中安装适合本机的 PyTorch，再安装其余依赖。程序自动选择可用的 CUDA 或 CPU。首次运行预留至少 10 GB 空间，用于逐小时特征和逐样本预测。

```powershell
python -m pip install -r requirements.txt
python -m preprocessing.test_weather_features
python -m models.test_models
python -m preprocessing.prepare_airquality
python -m preprocessing.build_weather_features
python -m experiments.experiment test
python -m experiments.evaluate
python -m experiments.scenarios
python -m experiments.sample
python -m experiments.verify_release
```

前两个预处理命令分别生成 `cache/air/` 和 `cache/weather/`。测试命令加载 `checkpoints/temporal/` 与 `checkpoints/spatial/` 中的权重，按小时预测并写入 `cache/predictions/`。评价程序用七种方法都有预测且有实测值的共同位置计算指标，将结果写入 `results/`。复核程序校验原始数据清单，抽查首个测试窗口，并独立重算 TCN 在 24 个时距的误差。

## 从头训练与重建图表

数据按目标时间划分，2015—2016 年用于训练，2017 年用于选择配置，2018 年用于最终测试。要从头训练，在独立项目副本中完成上述预处理后，将 `checkpoints/` 改名留存，再运行 `python -m experiments.experiment train`。随后从 `python -m experiments.experiment test` 开始执行测试与评价流程。训练程序会复用已经成对存在的权重和日志。

以下命令重建数据样例、覆盖率图及站点图。空间图沿用验证集选定的 6 个近邻。

```powershell
python -m preprocessing.make_example
python -m preprocessing.plot_data_quality
python -m preprocessing.validate_airquality
python -m models.visualize_graph
```

原始数据来自课程提供的 AirMeteorology 江浙沪子集，保留原始时间戳和浓度数值。时间卷积模型参考 [TCN](https://github.com/locuslab/TCN)，空间模型参考 [STGCN](https://github.com/VeritasYin/STGCN_IJCAI-18)。项目的正式报告、实际答辩 PPT 和团队贡献说明见 [GitHub 仓库](https://github.com/Vamsinger/jzh-pm25-forecasting)。
