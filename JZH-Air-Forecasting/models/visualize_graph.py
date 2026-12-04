"""生成站点地理近邻图预览和构图审计表。"""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .spatial import make_graph


def load_model_stations(root: Path) -> pd.DataFrame:
    station_path = root / "cache" / "air" / "stations.csv"
    if station_path.exists():
        return pd.read_csv(
            station_path,
            dtype={"station_id": "string", "city_id": "string", "district_id": "string"},
        )
    coverage_path = root / "results" / "air_quality" / "station_coverage.csv"
    metadata_path = root / "data" / "metadata" / "stations.csv"
    if coverage_path.exists() and metadata_path.exists():
        selected = pd.read_csv(coverage_path, dtype={"station_id": "string"})["station_id"]
        metadata = pd.read_csv(
            metadata_path,
            dtype={"station_id": "string", "city_id": "string", "district_id": "string"},
        )
        cols = ["station_id", "district_id", "city_id", "longitude", "latitude"]
        return metadata[metadata["station_id"].isin(selected)][cols].sort_values("station_id").reset_index(drop=True)
    raise FileNotFoundError(
        "未找到 cache/air/stations.csv 或 results/air_quality/station_coverage.csv"
    )


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--k",
        type=int,
        help="每个站点连接的最近邻数量；默认读取 results/frozen_M2.json",
    )
    parser.add_argument("--output", type=Path, default=root / "results" / "station_graph.png")
    parser.add_argument("--audit", type=Path, default=root / "results" / "graph_audit.csv")
    args = parser.parse_args()
    stations = load_model_stations(root)
    usable = stations.dropna(subset=["longitude", "latitude"]).reset_index(drop=True)
    k = args.k
    if k is None:
        frozen_path = root / "results" / "frozen_M2.json"
        if not frozen_path.exists():
            raise FileNotFoundError(
                "未找到 results/frozen_M2.json；请先冻结 M2 配置或显式传入 --k"
            )
        frozen_runs = json.loads(frozen_path.read_text(encoding="utf-8"))
        if not frozen_runs or "k" not in frozen_runs[0]:
            raise ValueError("results/frozen_M2.json 缺少冻结的近邻数 k")
        k = int(frozen_runs[0]["k"])
    graph = make_graph(usable, k=k)

    plt.rcParams.update(
        {
            "font.family": ["Microsoft YaHei", "DejaVu Sans"],
            "axes.unicode_minus": False,
            "axes.spines.right": False,
            "axes.spines.top": False,
        }
    )
    figure, axis = plt.subplots(figsize=(7.2, 6.2), dpi=160, layout="constrained")
    lon = usable["longitude"].to_numpy()
    lat = usable["latitude"].to_numpy()
    rows, columns = np.where((graph > 0) & ~np.eye(len(graph), dtype=bool))
    for row, column in zip(rows, columns):
        if row < column:
            axis.plot(
                [lon[row], lon[column]],
                [lat[row], lat[column]],
                color="#7c9aa9",
                linewidth=0.35,
                alpha=0.38,
                zorder=1,
            )
    axis.scatter(lon, lat, s=11, c="#c23b22", edgecolors="white", linewidths=0.25, alpha=0.9, zorder=2)
    axis.set(
        title=f"江浙沪 {len(usable)} 个入模站点地理近邻图（k = {k}）",
        xlabel="经度（°E）",
        ylabel="纬度（°N）",
    )
    axis.grid(alpha=0.18)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(args.output)
    plt.close(figure)

    audit = pd.DataFrame(
        {
            "metric": [
                "model_station_count",
                "usable_coordinate_count",
                "excluded_coordinate_count",
                "k",
                "directed_nonzero_off_diagonal",
                "row_sum_min",
                "row_sum_max",
            ],
            "value": [
                len(stations),
                len(usable),
                len(stations) - len(usable),
                k,
                int(((graph > 0) & ~np.eye(len(graph), dtype=bool)).sum()),
                float(graph.sum(axis=1).min()),
                float(graph.sum(axis=1).max()),
            ],
        }
    )
    args.audit.parent.mkdir(parents=True, exist_ok=True)
    audit.to_csv(args.audit, index=False, encoding="utf-8-sig")
    print(audit.to_string(index=False))


if __name__ == "__main__":
    main()
