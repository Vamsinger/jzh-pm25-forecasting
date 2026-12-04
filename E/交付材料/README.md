# 交付材料说明

本目录保留两份正式课程成果。

- `实验报告.pdf`：10 页中文实验报告，已按实际答辩内容修订并写明五位成员分工。
- `江浙沪PM2.5预测答辩.pptx`：实际使用的 10 页答辩幻灯片。本次结项核验的 SHA-256 为 `5B5313FC821CAE1D4D67B126FA4C2DDCC05C0545C06880D5DDDADCCC4DE137A5`。

同名正式文件也会发布到仓库根目录，便于直接下载和提交。旧报告备份、中间修订稿及旧版自动生成幻灯片不属于正式交付物。

## 数据来源与生成入口

报告生成脚本只读取独立项目目录 `JZH-Air-Forecasting/` 中的冻结结果：

- 数据说明：`JZH-Air-Forecasting/data/dataset_summary.json`
- 实验设置：`JZH-Air-Forecasting/config/settings.json`
- 指标、案例、图表和冻结运行记录：`JZH-Air-Forecasting/results/`
- 数据质量图：`JZH-Air-Forecasting/results/air_quality/pm25_data_quality.png`
- 站点空间图：`JZH-Air-Forecasting/results/station_graph.png`

在仓库根目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File E/交付材料/generate_all.ps1
```

该入口会重新生成报告，确认实际答辩幻灯片是结构完整的 PPTX，并将正式 PDF/PPTX 复制到仓库根目录。它不会调用旧版幻灯片生成逻辑，也不会限制后续正常更新答辩稿。

可通过环境变量 `$env:PYTHON` 指定 Python。环境需包含 `reportlab`、`pandas` 和 `Pillow`。

## 关键结论核对

- 在 24,330,653 个共同有效目标上，A2 整体 MAE 为 15.616，较持久性基线 16.946 下降 7.8%。第 1 小时持久性基线更准，A2 从第 4 小时起持续低于该基线，到第 24 小时低 2.084。
- 加入历史气象后，三次训练及全部 24 个预测时距的 MAE 均下降。已发布预报和静态邻站图的整体改进较小，未超过随机种子波动。
- 当实测 PM2.5 达到训练期第 90 百分位 100.0 时，A2 的 MAE 为 50.755，高于持久性基线的 40.699。苏州单小时尖峰仅凭现有读数难以确认成因，徐州持续高值案例中 A2 全部 24 步偏低。

项目仓库为 <https://github.com/Vamsinger/jzh-pm25-forecasting>。
