# 融合气象信息的江浙沪 PM2.5 短期时空预测

本项目针对江浙沪 25 个城市、212 个空气质量监测站，根据过去 48 小时的污染物观测和起报时刻可获得的天气信息，逐小时预测未来 24 小时的 PM2.5 浓度。数据来自课程提供的 2015—2018 年江浙沪空气质量与气象数据集，按时间顺序划分为 2015—2016 年训练、2017 年验证、2018 年测试。验证和测试的跨年窗口允许读取起报前已发生的上一年历史，未来 24 步标签必须全部落在同一分区内。

## 2018 年测试集主要结论

在 25 个城市、212 个站点上，所有模型共有 24,330,653 个共同有效评价目标：

- **整体误差**：跨 1—24 小时，完整模型 A2（STGCN + 历史气象 + 已发布预报）MAE 为 15.616，比持久性基线（16.946）低 7.8%，但 25 个城市中湖州因 262002 站 2017—2018 年数值长期卡在 151.0，成为唯一持久性优于学习模型的城市。
- **分步变化**：第 1 小时持久性基线最准（MAE 5.075，A2 为 5.558）；从第 4—6 小时起学习模型拉开优势，到第 24 小时 A2 降至 18.686，低于持久性与日周期基线的 20.770。
- **消融表现**：在 STGCN 上加入历史气象（M2→A1）后，三个随机种子的 MAE 全部下降（降幅 0.051—0.146，均值从 15.728 降至 15.625），RMSE 全部下降（降幅 0.408—0.937，均值从 25.528 降至 24.927）。继续加入已发布天气预报（A1→A2）后，整体 MAE 仅下降 0.008 且 RMSE 略升，幅度小于随机种子波动；空间图消融（A3→A2）及 M1 与 M2 对比同样未显示稳定提升。
- **高污染短板**：当测试真值达到训练期第 90 百分位（原始值 100.0）时，A2 的 MAE 为 50.755，落后于持久性基线的 40.699（其中也包含湖州卡值站的影响）；在阈值以下，A2（12.728）优于持久性（14.994）。

详细结果见 [按场景统计](E/results/scenarios.csv)、[消融曲线](E/results/ablation.png) 和 [完整指标](E/results/summary.csv)。

## 目录导航

| 内容 | 位置 |
|---|---|
| 各模块分工与验收记录 | [总体流程进展](总体流程进展.md)；各模块目录下另有各自进度表 |
| 原始数据、课程要求与分工清单 | [完整数据](JZH_Air_2014_2018/)、[课程摘录](选题与课程要求.md)、[五人组任务清单](五人组任务清单.md) |
| 污染物清洗、时间轴与缺失审计 | [A · 空气质量](A/README.md)、[数据质量报告](A/数据质量报告.md) |
| 历史气象与已发布预报对齐 | [B · 气象对齐](B/README.md)、[气象数据审计](B/气象数据审计.md) |
| 简单基线与 TCN | [C · 基线和 TCN](C/README.md) |
| 地理近邻图与 STGCN | [D · 站点图和 STGCN](D/README.md) |
| 统一训练、评价与复核 | [E · 统一评价](E/README.md)、[复核说明](E/复核说明.md)、[上海站点样例](E/results/shanghai_predictions.csv) |
| 实验报告与答辩幻灯片 | [交付材料](E/交付材料/) |

## 复现步骤

以下命令均在仓库根目录执行。冻结权重是在 Python 3.10.20、PyTorch 2.7.1（CUDA 12.8）、RTX 5080 环境下训练得到的；安装与本机匹配的 PyTorch 后，运行 `python -m pip install -r requirements.txt` 补齐其余依赖。首次从头构建特征与逐样本预测缓存大约需要预留 10 GB 以上磁盘空间。

```powershell
python A/prepare_airquality.py
python A/make_example.py
python A/plot_data_quality.py
python A/validate_airquality.py
python B/build_weather_features.py --data-root JZH_Air_2014_2018 --stations cache/A/stations.csv --output cache/B
python B/test_weather_features.py
python -m C.test_models
python -m E.experiment train
python -m D.visualize_graph
python -m E.pilot
python -m E.experiment test
python -m E.evaluate
python -m E.sample
python -m E.scenarios
python -m E.verify_release
powershell -ExecutionPolicy Bypass -File E/交付材料/generate_all.ps1
```

仓库已保留正式实验的轻量权重（`C/runs/`、`D/runs/`）、冻结配置和日志。如果只想复现测试指标与图表，生成 A、B 缓存后可以直接从 `python -m E.experiment test` 开始；如果要从头重训，可先将 `C/runs` 与 `D/runs` 改名备份。逐起报时刻的完整预测保存在本地 `cache/predictions`（不随仓库提交），仓库内提供了展开后的 [上海站点样例](E/results/shanghai_predictions.csv) 供直接核对。

## 数据来源与说明

课程数据包截取自 `AirMeteorology.7z` 的江浙沪子集，原始压缩包指纹、数据文件 SHA-256 与摘要均保存在 `JZH_Air_2014_2018/`。原数据未标明时区，也缺少完整的天气与风向编码字典，本文档和报告均沿用原始时间戳与浓度数值，未做猜测性换算。TCN 与 STGCN 的原始论文、官方代码库及本项目的结构改动见 [C/README.md](C/README.md) 和 [D/README.md](D/README.md)。A—E 对应五人组内的五个模块分工，提交前请由五位成员核实各自姓名、实际贡献并完成线下演练。
