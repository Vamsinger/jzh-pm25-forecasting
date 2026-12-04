"""生成 PM2.5 站点覆盖率和逐年有效小时数图。"""

import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache" / "air"
OUTPUT = ROOT / "results" / "air_quality"


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cache_csv = CACHE / "station_coverage.csv"
    output_csv = OUTPUT / "station_coverage.csv"
    if cache_csv.exists():
        shutil.copyfile(cache_csv, output_csv)
        source_csv = cache_csv
    elif output_csv.exists():
        source_csv = output_csv
    else:
        raise FileNotFoundError(
            "未找到 station_coverage.csv，请先运行 python -m preprocessing.prepare_airquality"
        )

    plt.rcParams.update(
        {
            "font.family": ["Microsoft YaHei", "DejaVu Sans"],
            "axes.unicode_minus": False,
            "axes.spines.right": False,
            "axes.spines.top": False,
        }
    )
    coverage = pd.read_csv(source_csv, dtype={"station_id": str, "city_id": str})
    yearly_ten_thousands = [coverage[f"pm25_hours_{year}"].sum() / 1e4 for year in range(2015, 2019)]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), layout="constrained")
    axes[0].hist(coverage["pm25_coverage"] * 100, bins=12, color="#2878b5", edgecolor="white")
    axes[0].set(xlabel="2015—2018 年 PM2.5 覆盖率（%）", ylabel="站点数", title="212 个入模站点覆盖率分布")
    axes[0].grid(axis="y", alpha=0.2)

    bars = axes[1].bar([str(year) for year in range(2015, 2019)], yearly_ten_thousands, color="#3b9a72", width=0.58)
    axes[1].set(xlabel="年份", ylabel="有效观测（万站小时）", title="逐年有效 PM2.5 观测总量")
    axes[1].grid(axis="y", alpha=0.2)
    axes[1].set_ylim(0, max(yearly_ten_thousands) * 1.15)
    for bar, val in zip(bars, yearly_ten_thousands):
        axes[1].text(bar.get_x() + bar.get_width() / 2, val + 2.5, f"{val:.1f}", ha="center", va="bottom", fontsize=9)

    fig.savefig(OUTPUT / "pm25_data_quality.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
