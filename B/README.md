# B：气象观测与天气预报对齐

这一模块负责把两类气象表对齐到 A 组建立的 212 站逐小时时间轴上：一类是实测气象，另一类是起报时刻已经发布的未来天气预报。核心约束只有一条：模型在任意起报时刻都不能读到当时尚未产生或尚未发布的记录。

## 输入与输出

脚本读取原始气象表、天气预报表和 `cache/A/stations.csv`，默认输出到 `cache/B/`（仓库内 `B/` 目录另保留了正式跑出的 `weather_audit.json` 与 `trace_example.json` 副本供直接查阅）：

- `cache/B/met.npy`：形状 `[35064, 212, 3]`，依次为温度、湿度、风速。
- `cache/B/forecast.npy`：形状 `[35064, 212, 24, 4]`，依次为目标小时的最高温、最低温、风力，以及“预报发布后经过的小时数（预报年龄）”。
- `weather_audit.json`：实测覆盖率、24 个预测时距的预报匹配率和原表审计统计。
- `trace_example.json`：一条可对照原表复查的真实匹配样例。

数组中的缺失位置一律保留为 `NaN`，不会把空降雨或空预报填成 0。空间匹配遵循“区县优先、城市回退”：所属区县在该小时有值时优先采用区县记录，缺失时回退到所属城市记录。

## 运行与自检

在仓库根目录执行：

```powershell
python B/build_weather_features.py
python B/test_weather_features.py
```

对于天气预报，脚本要求 `time_period_start` 与目标小时完全相等，并在同一目标小时的多版预报中选取 `time <= 起报时刻` 的最新发布版本。由于原表只在每 3 小时给出一次 `time_period_start`，我们不做无依据的插值或区间猜测，宁可保留较低但可精确核对的匹配率。

## 下游读取方式

```python
import numpy as np

met = np.load("cache/B/met.npy", mmap_mode="r")
forecast = np.load("cache/B/forecast.npy", mmap_mode="r")
```

两个数组均支持 `mmap_mode="r"` 按需读取，不需要一次装入内存。站点轴顺序与 `cache/A/stations.csv` 完全一致。
