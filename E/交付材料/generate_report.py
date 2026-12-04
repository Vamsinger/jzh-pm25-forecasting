"""从真实实验结果生成 10 页中文课程实验报告 PDF。"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[2] / "JZH-Air-Forecasting"
RESULTS = ROOT / "results"
OUTPUT = Path(__file__).resolve().parent / "实验报告.pdf"
PROJECT_REPOSITORY = "https://github.com/Vamsinger/jzh-pm25-forecasting"
PROJECT_REPOSITORY_SUBDIR = "JZH-Air-Forecasting"

MODEL_ORDER = ["B1", "B2", "M1", "M2", "A1", "A2", "A3"]
LEARNED_ORDER = ["M1", "M2", "A1", "A2", "A3"]
MODEL_NAMES = {
    "B1": "持久性基线",
    "B2": "日周期基线",
    "M1": "TCN",
    "M2": "STGCN",
    "A1": "STGCN + 历史气象",
    "A2": "STGCN + 历史气象 + 已发布预报",
    "A3": "完整模型（仅自环）",
}


def load_inputs():
    required = [
        RESULTS / "summary.csv",
        RESULTS / "metrics.csv",
        RESULTS / "horizons.png",
        RESULTS / "cities.png",
        RESULTS / "cases.png",
        RESULTS / "ablation.png",
        RESULTS / "scenarios.csv",
        RESULTS / "cases.csv",
        RESULTS / "coverage.json",
        RESULTS / "air_quality" / "pm25_data_quality.png",
        RESULTS / "station_graph.png",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("缺少生成报告所需的真实结果文件：" + ", ".join(missing))

    summary = pd.read_csv(RESULTS / "summary.csv")
    metrics = pd.read_csv(RESULTS / "metrics.csv", dtype={"seed": str})
    scenarios = pd.read_csv(RESULTS / "scenarios.csv")
    cases = pd.read_csv(RESULTS / "cases.csv", dtype={"station_id": str})
    coverage = json.loads((RESULTS / "coverage.json").read_text(encoding="utf-8"))
    settings = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8-sig"))
    dataset = json.loads(
        (ROOT / "data" / "dataset_summary.json").read_text(encoding="utf-8")
    )

    frozen_runs = []
    for exp in LEARNED_ORDER:
        frozen_path = RESULTS / f"frozen_{exp}.json"
        if not frozen_path.exists():
            raise FileNotFoundError(f"缺少冻结运行记录：{frozen_path}")
        records = json.loads(frozen_path.read_text(encoding="utf-8"))
        frozen_runs.extend(records)

    return summary, metrics, scenarios, cases, coverage, settings, dataset, pd.DataFrame(frozen_runs)


def register_fonts():
    regular = Path("C:/Windows/Fonts/Deng.ttf")
    bold = Path("C:/Windows/Fonts/Dengb.ttf")
    if not regular.exists() or not bold.exists():
        raise FileNotFoundError("未找到 Windows 等线字体（Deng.ttf / Dengb.ttf），无法生成中文 PDF")
    pdfmetrics.registerFont(TTFont("Deng", str(regular)))
    pdfmetrics.registerFont(TTFont("DengBold", str(bold)))
    pdfmetrics.registerFontFamily("Deng", normal="Deng", bold="DengBold")


def make_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "TitleCN",
            parent=base["Title"],
            fontName="DengBold",
            fontSize=24,
            leading=34,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#17324D"),
            spaceAfter=14,
        ),
        "subtitle": ParagraphStyle(
            "SubtitleCN",
            parent=base["Normal"],
            fontName="Deng",
            fontSize=12.5,
            leading=20,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#4B5F71"),
            spaceAfter=6,
        ),
        "h1": ParagraphStyle(
            "H1CN",
            parent=base["Heading1"],
            fontName="DengBold",
            fontSize=16.5,
            leading=22,
            textColor=colors.HexColor("#17324D"),
            spaceBefore=2,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "H2CN",
            parent=base["Heading2"],
            fontName="DengBold",
            fontSize=11.5,
            leading=16.5,
            textColor=colors.HexColor("#176B87"),
            spaceBefore=8,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "BodyCN",
            parent=base["BodyText"],
            fontName="Deng",
            fontSize=10.4,
            leading=17.5,
            alignment=TA_LEFT,
            wordWrap="CJK",
            textColor=colors.HexColor("#263746"),
            spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "BulletCN",
            parent=base["BodyText"],
            fontName="Deng",
            fontSize=10.0,
            leading=16.5,
            leftIndent=10,
            firstLineIndent=-8,
            wordWrap="CJK",
            textColor=colors.HexColor("#263746"),
            spaceAfter=3.5,
        ),
        "caption": ParagraphStyle(
            "CaptionCN",
            parent=base["BodyText"],
            fontName="Deng",
            fontSize=8.3,
            leading=12.5,
            alignment=TA_CENTER,
            wordWrap="CJK",
            textColor=colors.HexColor("#526373"),
            spaceBefore=3,
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "SmallCN",
            parent=base["BodyText"],
            fontName="Deng",
            fontSize=8.8,
            leading=13.6,
            wordWrap="CJK",
            textColor=colors.HexColor("#4A5C6B"),
            spaceAfter=3,
        ),
        "callout": ParagraphStyle(
            "CalloutCN",
            parent=base["BodyText"],
            fontName="Deng",
            fontSize=9.5,
            leading=15.5,
            wordWrap="CJK",
            textColor=colors.HexColor("#7E3220"),
            borderColor=colors.HexColor("#E2B5A6"),
            borderWidth=0.8,
            borderPadding=8,
            backColor=colors.HexColor("#FFF6F2"),
            spaceBefore=10,
            spaceAfter=16,
        ),
    }


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def repo_link(path: str, label: str | None = None) -> str:
    """Return a visible repository path linked to its GitHub source."""
    text = label or f"{PROJECT_REPOSITORY_SUBDIR}/{path}"
    url = f"{PROJECT_REPOSITORY}/blob/main/{PROJECT_REPOSITORY_SUBDIR}/{path}"
    return f'<link href="{url}" color="#176B87"><u>{text}</u></link>'


def bullets(items: list[str], style: ParagraphStyle) -> list[Paragraph]:
    return [p("• " + item, style) for item in items]


def fit_image(path: Path, max_width: float, max_height: float, align: str = "CENTER") -> Image:
    """按原始像素比例缩放图片，避免任何纵横比失真。"""
    with PILImage.open(path) as img:
        w, h = img.size
    ratio = min(max_width / w, max_height / h)
    image = Image(str(path), width=w * ratio, height=h * ratio)
    image.hAlign = align
    return image


def styled_table(data, widths=None, font_size=8.3, align="LEFT"):
    header_style = ParagraphStyle(
        "TblHead",
        fontName="DengBold",
        fontSize=font_size,
        leading=font_size + 3.0,
        textColor=colors.white,
        wordWrap="CJK",
    )
    cell_style = ParagraphStyle(
        "TblCell",
        fontName="Deng",
        fontSize=font_size,
        leading=font_size + 3.0,
        textColor=colors.HexColor("#263746"),
        wordWrap="CJK",
    )
    wrapped = []
    for row_idx, row in enumerate(data):
        style = header_style if row_idx == 0 else cell_style
        wrapped.append([Paragraph(str(cell), style) for cell in row])
    table = Table(wrapped, colWidths=widths, repeatRows=1, hAlign=align)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324D")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#BCC8D2")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F7F9")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D4DCE2"))
    canvas.line(1.8 * cm, 1.4 * cm, A4[0] - 1.8 * cm, 1.4 * cm)
    canvas.setFont("Deng", 8)
    canvas.setFillColor(colors.HexColor("#607080"))
    canvas.drawString(1.8 * cm, 1.0 * cm, "融合气象信息的江浙沪 PM2.5 短期时空预测")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.0 * cm, f"{doc.page}")
    canvas.restoreState()


def no_footer(canvas, doc):
    return


def build_story(summary, metrics, scenarios, cases, coverage, settings, dataset, frozen_runs, styles):
    overall = summary[(summary["city"] == "全区域") & (summary["horizon"] == 0)].set_index("model")
    by_h = summary[(summary["city"] == "全区域") & (summary["horizon"].isin([1, 3, 4, 6, 12, 24]))]
    h_piv = by_h.pivot(index="model", columns="horizon", values="MAE")

    b1 = overall.loc["B1"]
    m1 = overall.loc["M1"]
    m2 = overall.loc["M2"]
    a1 = overall.loc["A1"]
    a2 = overall.loc["A2"]
    a3 = overall.loc["A3"]

    baseline_gain = (b1.MAE - a2.MAE) / b1.MAE * 100
    hist_met_gain = (m2.MAE - a1.MAE) / m2.MAE * 100
    fc_gain = (a1.MAE - a2.MAE) / a1.MAE * 100
    space_gain = (a3.MAE - a2.MAE) / a3.MAE * 100

    # 按配对种子检查消融方向，避免误把一致变化当成噪声
    seed_ov = metrics[(metrics["city"] == "全区域") & (metrics["horizon"] == 0) & (metrics["seed"] != "固定")]
    seed_mae = seed_ov.pivot(index="seed", columns="model", values="MAE")
    seed_rmse = seed_ov.pivot(index="seed", columns="model", values="RMSE")
    m2_a1_mae_min = float((seed_mae["M2"] - seed_mae["A1"]).min())
    m2_a1_mae_max = float((seed_mae["M2"] - seed_mae["A1"]).max())
    m2_a1_rmse_min = float((seed_rmse["M2"] - seed_rmse["A1"]).min())
    m2_a1_rmse_max = float((seed_rmse["M2"] - seed_rmse["A1"]).max())

    # 城市对比
    city_piv = summary[(summary["city"] != "全区域") & (summary["horizon"] == 0)].pivot(
        index="city", columns="model", values="MAE"
    )
    cities_a2_beat_b1 = int((city_piv["A2"] < city_piv["B1"]).sum())
    cities_a1_beat_m2 = int((city_piv["A1"] < city_piv["M2"]).sum())
    cities_a2_beat_a1 = int((city_piv["A2"] < city_piv["A1"]).sum())
    huzhou_b1 = float(city_piv.loc["湖州", "B1"])
    huzhou_a2 = float(city_piv.loc["湖州", "A2"])
    huzhou_fc_diff = float(city_piv.loc["湖州", "A1"] - city_piv.loc["湖州", "A2"])

    # 分层场景统计
    scn = scenarios.copy()
    scn["model"] = scn["model_seed"].str.split("_").str[0]
    scn_agg = scn.groupby(["group", "model"], as_index=False).agg(n=("n", "first"), MAE=("MAE", "mean"))
    scn_piv = scn_agg.pivot(index="group", columns="model", values="MAE")
    scn_n = scn_agg.groupby("group")["n"].first()

    # 案例统计
    case_stats = {}
    for cname in ["改善案例", "失败案例"]:
        sub = cases[cases["case"] == cname]
        piv = sub.pivot(index="horizon", columns="series", values="value")
        case_stats[cname] = {
            "station_id": str(sub["station_id"].iloc[0]),
            "city": str(sub["city"].iloc[0]),
            "origin": str(sub["forecast_origin"].iloc[0])[:16],
            "b1_val": float(piv["持久性"].iloc[0]),
            "b1_mae": float((piv["持久性"] - piv["实测"]).abs().mean()),
            "a2_mae": float((piv["气象融合"] - piv["实测"]).abs().mean()),
            "a2_min": float(piv["气象融合"].min()),
            "a2_max": float(piv["气象融合"].max()),
            "true_min": float(piv["实测"].min()),
            "true_max": float(piv["实测"].max()),
            "gain": float(sub["mae_gain"].iloc[0]),
        }

    story = []

    story += [
        Spacer(1, 4.0 * cm),
        p("《时空数据挖掘》课程项目实验报告", styles["subtitle"]),
        Spacer(1, 0.65 * cm),
        p("融合气象信息的江浙沪<br/>PM2.5 短期时空预测", styles["title"]),
        Spacer(1, 0.45 * cm),
        p("利用过去 48 小时的观测，逐小时预测未来一天的 PM2.5 浓度", styles["subtitle"]),
        Spacer(1, 3.1 * cm),
    ]
    cover_meta = [
        ["研究范围", "2015—2018 年，江浙沪 25 个城市、212 个监测站"],
        ["组长", "陈学欣（任务 D）"],
        ["组员", "董鑫（任务 A）、吴方博（任务 B）、陈欣源（任务 C）、汪凌志（任务 E）"],
        ["答辩汇报人", "吴方博"],
    ]
    story += [styled_table(cover_meta, [3.25 * cm, 12.55 * cm], font_size=10.0, align="CENTER"), PageBreak()]

    # REPLACE START: 从“第 2 页：摘要、问题定义与相关工作”注释开始
    # ================= 第 2 页：问题、结论与模型依据 =================
    story += [p("1. 问题定义与核心结论", styles["h1"])]
    story += [
        p(
            "如果一个站点最近一次测得的 PM2.5 浓度是 50，把未来每一小时都预测为 50，就是持久性基线（B1）。本研究以此为比较起点：加入过去 48 小时的污染物记录、气象观测和已发布的天气预报，能否更准确地预测未来一天？我们在江浙沪 25 个城市的 212 个站点上，分别评价未来第 1 至第 24 小时的预测。",
            styles["body"],
        ),
        p(
            f"在 2018 年测试集上，所有方法共同评价了 {coverage['common_labels']:,} 个有实测值的预测位置。用平均绝对误差（MAE）衡量预测值与实测值平均相差多少，B1 为 {b1.MAE:.2f}，完整模型 A2 为 {a2.MAE:.2f}，整体下降 {baseline_gain:.1f}%。第 1 小时 B1 更准，A2 的优势从第 4 小时开始。在实测值达到或超过 100 的样本中，B1 的平均误差更低。",
            styles["callout"],
        ),
        p("输入、输出与研究边界", styles["h2"]),
    ]
    story += bullets(
        [
            "<b>输入与输出</b>　历史输入包括过去 48 小时的 6 项污染物，以及模型配置所需的历史实测气象。天气预报只使用起报时已经发布的版本。模型输出 212 个站未来 24 小时的 PM2.5。",
            "<b>可用信息边界</b>　训练数据为 2015—2016 年，2017 年用于选模型，2018 年只用于最终测试。输入的缩放参数来自训练期，模型配置在验证集上选定。",
            "<b>重点比较</b>　在相同条件下，分别加入历史气象、已发布预报或邻站信息，比较误差的变化。再按预测时距、城市、污染水平和历史记录完整度查看结果。",
        ],
        styles["body"],
    )

    story += [Spacer(1, 0.2 * cm), p("2. 模型依据与调整", styles["h1"])]
    story += [
        p(
            "本项目采用两类常见结构作为学习模型。时间卷积网络 TCN [1] 用因果卷积读取历史序列，并通过逐层扩大的卷积间隔覆盖较长时间范围。时空图卷积网络 STGCN [2] 在时间建模之外，还让相邻站点交换信息。前者适合作为纯时间对照，后者用于检验地理邻站是否提供额外帮助。",
            styles["body"],
        ),
        p("两种网络共用同一种时间建模方法，空间信息的处理是两者的主要差别。", styles["body"]),
    ]
    story += bullets(
        [
            "<b>相同的时间主干</b>　TCN 与 STGCN 使用相同的 5 层因果膨胀卷积，隐藏通道均为 12，能够读取完整的 48 小时历史。两者参数量接近，分别为 5,053 和 5,353。",
            "<b>一次邻站传播</b>　STGCN 在时间特征提取后聚合一次地理近邻信息。A3 将邻接矩阵换成单位阵，在保持输入和参数量不变的情况下关闭站间传递。",
            "<b>直接预测 24 步</b>　学习模型以过去 48 小时内最近一次有效 PM2.5 为锚点，一次预测未来 24 个小时相对锚点的修正量，避免逐小时递推造成误差累积。",
        ],
        styles["body"],
    )
    story += [PageBreak()]

    # ================= 第 3 页：数据探索与质量审计 =================
    aq = dataset["data"]["airquality"]
    met = dataset["data"]["meteorology"]
    fc = dataset["data"]["weatherforecast"]
    story += [p("3. 数据来源与质量检查", styles["h1"])]
    data_table = [
        ["数据表", "空间粒度", "实际时间范围", "原始行数", "主要特点"],
        ["空气质量", "监测站", f"{aq['min_time'][:10]} 至 {aq['max_time'][:10]}", f"{aq['output_rows']:,}", "PM2.5 单元格缺失 134,160 个。还存在整行缺失"],
        ["实测气象", "城市或区县", f"{met['min_time'][:10]} 至 {met['max_time'][:10]}", f"{met['output_rows']:,}", "温度、湿度和风速对齐后的有效率约 82.3%"],
        ["天气预报", "城市或区县", f"{fc['min_time'][:10]} 至 {fc['max_time'][:10]}", f"{fc['output_rows']:,}", "每天 8 时和 20 时发布。预报目标每 3 小时一个时点"],
    ]
    story += [styled_table(data_table, [2.2 * cm, 2.3 * cm, 4.3 * cm, 2.4 * cm, 6.2 * cm], font_size=8.0)]
    story += [p("覆盖率、气象对齐与异常读数", styles["h2"])]
    story += bullets(
        [
            "<b>时间与站点</b>　目录名虽然含 2014，但江浙沪记录实际从 2015-01-01 00:00 开始。空气质量表中共有 215 个站，其中 3 个缺少坐标。最终保留 212 个在训练期有 PM2.5 观测且具备坐标的站点。时间戳均落在整点，未发现重复主键。",
            "<b>观测缺失</b>　四年共有 35,064 个小时。按站点分别计算有 PM2.5 记录的小时占比，中位数为 86.9%。数据整理时单独标记缺测位置，以便模型区分真实的零值和没有观测的时刻。",
            "<b>实测气象与预报</b>　先按区县匹配实测气象，缺失时取城市记录。104 站匹配到区县，108 站使用城市记录。天气预报须与目标小时精确匹配，且发布时间不晚于起报时刻。有多个版本时选最新一次。原始预报每天 8 时和 20 时发布，目标时刻相隔 3 小时，因此约三成逐小时目标能匹配到预报。",
            "<b>异常读数</b>　审计发现泰州 243010、湖州 262002 和绍兴 264002 存在长时间固定读数。另有 1,023 条 PM2.5 ≥ 300 且 PM10 < 100 的记录，以及 2018 年 80 条等于 500.0 的读数。主实验保留原始记录，并在城市、高浓度分组和案例分析中单独说明其影响。",
        ],
        styles["bullet"],
    )
    story += [
        Spacer(1, 0.15 * cm),
        fit_image(RESULTS / "air_quality" / "pm25_data_quality.png", 16.6 * cm, 7.2 * cm),
        p("图 1：212 个入模站点 2015—2018 年 PM2.5 覆盖率分布（左）和逐年有效观测总量（右）。2018 年的有效观测量比 2015 年约低 28.4%。", styles["caption"]),
        PageBreak(),
    ]

    # ================= 第 4 页：方法与站点空间图 =================
    story += [p("4. 七种预测方法与站点空间图", styles["h1"])]
    method_table = [
        ["编号", "方法", "历史污染", "历史气象", "已发布预报", "站间传播", "比较目的"],
        ["B1", "持久性基线", "是", "否", "否", "无", "沿用过去 48 小时内最近的有效读数"],
        ["B2", "日周期基线", "是", "否", "否", "无", "使用前一天同一小时的观测"],
        ["M1", "TCN", "是", "否", "否", "无", "纯时间模型对照"],
        ["M2", "STGCN", "是", "否", "否", "k=6 地理图", "与 M1 比较两种模型结构"],
        ["A1", "M2 + 历史气象", "是", "是", "否", "k=6 地理图", "与 M2 比较，检验历史气象"],
        ["A2", "完整模型", "是", "是", "是", "k=6 地理图", "与 A1 比较，检验已发布预报"],
        ["A3", "A2 仅保留自环", "是", "是", "是", "仅自环", "与 A2 比较，检验邻站信息"],
    ]
    story += [styled_table(method_table, [1.1 * cm, 3.3 * cm, 1.5 * cm, 1.5 * cm, 1.8 * cm, 2.1 * cm, 6.1 * cm], font_size=7.8)]
    story += [p("输入处理与气象融合", styles["h2"])]
    story += [
        p(
            "各模型按上表使用不同输入。污染物包括 6 个指标，历史实测气象包括温度、湿度和风速，天气预报包括最高温、最低温、风力和从预报发布到本次起报经过的小时数。所有均值和标准差只用 2015—2016 年训练数据计算。标准化后将极端值限制在 [-8, 8]，缺失位置填 0 并附上观测掩码。训练时，仅在有实测值的位置计算预测的绝对误差。A2 和 A3 将每个目标小时对应的预报信息加入 从历史观测提取的 12 项特征，再输出该小时的预测。",
            styles["body"],
        ),
        p("地理近邻图", styles["h2"]),
        p(
            "空间图只使用 212 个站点的经纬度，不读取测试期污染统计。程序计算站点间的球面距离，为每站连接 k 个最近邻，并把连接关系对称化。距离越近，边权越大。加入自环后，逐行归一化使每行权重和为 1。按验证集选定的配置，每站先连接最近的 6 个邻站。把双向连接分开计数，站点之间共有 1,642 条有向边。A3 将邻接矩阵替换为单位阵，从而关闭跨站传播。",
            styles["body"],
        ),
        Spacer(1, 0.1 * cm),
        fit_image(RESULTS / "station_graph.png", 10.2 * cm, 8.6 * cm),
        p("图 2：212 个站按验证集选定的 k = 6 构建地理近邻图，共 1,642 条非自环有向边。", styles["caption"]),
        PageBreak(),
    ]

    # ================= 第 5 页：实验设置与效率 =================
    story += [p("5. 训练设置与评价方法", styles["h1"])]
    exp_table = [
        ["实验项目", "设置"],
        ["时间划分", "2015—2016 训练、2017 验证、2018 测试。同一次预测的 24 个目标小时必须全部落在同一分区，历史输入允许跨年"],
        ["窗口与批量", f"读取过去 {settings['history']} 小时，预测未来 {settings['horizons']} 小时。批大小 {settings['batch']}。训练 {settings['epochs']} 轮并保留验证 MAE 最低的权重"],
        ["起报间隔", f"训练每 {settings['train_origin_stride']} 小时、验证每 {settings['validation_origin_stride']} 小时、测试每 1 小时。训练每轮轮换起点，验证覆盖 24 个钟点"],
        ["选参与重复实验", "先用种子 17 比较 (lr=0.002, k=3) 和 (lr=0.005, k=6)，再用胜出配置补跑种子 29、43。M1 不使用 k"],
        ["优化与评价", "使用 AdamW，梯度范数上限 2.0。只在 7 种方法均有预测且实测不缺失的位置计算 MAE 与 RMSE"],
        ["硬件环境", "NVIDIA GeForce RTX 5080（16 GB），Python 3.10.20，PyTorch 2.7.1（CUDA 12.8）"],
    ]
    story += [styled_table(exp_table, [3.5 * cm, 13.9 * cm], font_size=8.2)]

    story += [p("模型规模与四轮训练用时", styles["h2"])]
    runtime_rows = [["编号", "模型", "冻结配置", "参数量", "验证 MAE", "4 轮平均耗时（秒）"]]
    for exp in LEARNED_ORDER:
        sub = frozen_runs[frozen_runs["experiment"] == exp]
        lr_val = sub["lr"].iloc[0]
        k_val = "—" if exp == "M1" else ("仅自环" if exp == "A3" else f"k={int(sub['k'].iloc[0])}")
        runtime_rows.append(
            [
                exp,
                MODEL_NAMES[exp],
                f"lr={lr_val}, {k_val}",
                f"{int(sub['parameters'].iloc[0]):,}",
                f"{sub['validation_mae'].mean():.3f} ± {sub['validation_mae'].std():.3f}",
                f"{sub['seconds'].mean():.2f}",
            ]
        )
    story += [styled_table(runtime_rows, [1.2 * cm, 4.7 * cm, 2.9 * cm, 1.7 * cm, 3.6 * cm, 3.3 * cm], font_size=8.0)]

    story += [p("比较原则与结果核查", styles["h2"])]
    story += bullets(
        [
            "<b>统一预算</b>　用种子 17 选择配置后，固定学习率为 0.005。使用空间图的模型固定近邻数为 6。表中训练用时取三次运行的平均值，验证 MAE 列给出三次运行的均值和样本标准差。",
            "<b>测试集只用于最终评价</b>　训练、标准化和模型选择均不读取 2018 年测试误差。测试集共有 8,737 个起报时刻，首个起报点为 2017-12-31 23:00，其未来 24 小时标签均属于 2018 年。",
            "<b>评价指标</b>　平均绝对误差（MAE）给每个预测位置相同的权重。均方根误差（RMSE）对较大的偏差更敏感。两者均按原始浓度数值计算，数值越低表示误差越小。资料未注明污染物的物理单位。",
        ],
        styles["bullet"],
    )
    story += [PageBreak()]
    # REPLACE END: 到“第 6 页：主结果与分时距分析”注释之前



    # REPLACE START: 第 6 页：主结果与分时距分析
    # ================= 第 6 页：主结果与分时距分析 =================
    story += [p("6. 主结果与分时距误差分析", styles["h1"])]
    main_rows = [["编号", "模型", "整体 MAE", "整体 RMSE", "共同有效标签数"]]
    for code in MODEL_ORDER:
        row = overall.loc[code]
        mae_str = f"{row.MAE:.3f}" if pd.isna(row.MAE_sd) else f"{row.MAE:.3f} ± {row.MAE_sd:.3f}"
        rmse_str = f"{row.RMSE:.3f}" if pd.isna(row.RMSE_sd) else f"{row.RMSE:.3f} ± {row.RMSE_sd:.3f}"
        main_rows.append([code, MODEL_NAMES[code], mae_str, rmse_str, f"{int(row.n):,}"])
    story += [styled_table(main_rows, [1.2 * cm, 5.8 * cm, 3.6 * cm, 3.6 * cm, 3.2 * cm], font_size=8.0)]

    story += [p("关键预测时距 MAE 对比（全区域，原始浓度数值，越低越好）", styles["h2"])]
    h_rows = [["编号", "第 1 小时", "第 3 小时", "第 4 小时", "第 6 小时", "第 12 小时", "第 24 小时"]]
    for code in MODEL_ORDER:
        h_rows.append(
            [
                code,
                f"{h_piv.loc[code, 1]:.3f}",
                f"{h_piv.loc[code, 3]:.3f}",
                f"{h_piv.loc[code, 4]:.3f}",
                f"{h_piv.loc[code, 6]:.3f}",
                f"{h_piv.loc[code, 12]:.3f}",
                f"{h_piv.loc[code, 24]:.3f}",
            ]
        )
    story += [styled_table(h_rows, [2.4 * cm] * 7, font_size=8.6)]

    hourly = summary[(summary["city"] == "全区域") & (summary["horizon"].between(1, 24))].pivot(
        index="model", columns="horizon", values="MAE"
    )
    first_a2_win = next(h for h in range(1, 25) if hourly.loc["A2", h] < hourly.loc["B1", h])
    first_a2_gain = hourly.loc["B1", first_a2_win] - hourly.loc["A2", first_a2_win]
    story += [
        Spacer(1, 0.2 * cm),
        fit_image(RESULTS / "horizons.png", 16.4 * cm, 7.6 * cm),
        p("图 3：2018 年测试集上主要模型在未来 1—24 小时的全区域 MAE 变化曲线（共同有效标签集合）。", styles["caption"]),
        p(
            f"第 1 小时，持久性基线 B1 的 MAE 为 {h_piv.loc['B1', 1]:.3f}，低于完整模型 A2 的 {h_piv.loc['A2', 1]:.3f}。到第 {first_a2_win} 小时，A2 首次低于 B1，差值约为 {first_a2_gain:.2f}，此后每个时距的误差都低于 B1。第 24 小时，A2 的 MAE 为 {h_piv.loc['A2', 24]:.3f}，比 B1 低 {h_piv.loc['B1', 24] - h_piv.loc['A2', 24]:.3f}。合并 24 个预测时距后，A2 的整体 MAE 为 {a2.MAE:.3f}，较 B1 的 {b1.MAE:.3f} 下降 {baseline_gain:.1f}%。",
            styles["body"],
        ),
        PageBreak(),
    ]

    # ================= 第 7 页：消融实验与城市差异 =================
    story += [p("7. 消融实验与城市差异", styles["h1"])]
    story += [
        p("每次只改变一项输入或连接方式，观察模型在同一批测试样本上的误差变化。下表的差值按未取整的结果计算，正数表示加入该信息后 MAE 下降。", styles["body"]),
        styled_table([
            ["加入的信息", "模型对照", "整体 MAE 降幅", "三次训练和逐小时结果"],
            ["历史实测气象", "M2 → A1", f"{m2.MAE - a1.MAE:.3f}", f"三次训练均改善。逐时距取均值，24 个时距均改善。整体 RMSE 下降 {m2.RMSE - a1.RMSE:.3f}。"],
            ["已发布天气预报", "A1 → A2", f"{a1.MAE - a2.MAE:.3f}", f"改善幅度小于三次训练间的波动。整体 RMSE 从 {a1.RMSE:.3f} 微升至 {a2.RMSE:.3f}。"],
            ["邻站信息", "A3 → A2", f"{a3.MAE - a2.MAE:.3f}", "平均改善较小。其中一次训练误差上升，第 20 至 24 小时仅保留自环的 A3 更准。"],
        ], [2.8 * cm, 2.4 * cm, 3.0 * cm, 8.65 * cm], font_size=8.5),
        Spacer(1, 0.32 * cm),
        fit_image(RESULTS / "ablation.png", 16.2 * cm, 6.8 * cm),
        p("图 4：三组受控消融在未来 1—24 小时的 MAE 降幅（正值表示加入对应信息后误差下降）。", styles["caption"]),
        fit_image(RESULTS / "cities.png", 16.2 * cm, 7.1 * cm),
        p("图 5：25 个城市加入已发布天气预报后的整体 MAE 变化（A1 - A2，正值表示预报降低误差）。", styles["caption"]),
        p(
            f"按城市统计，25 个城市中有 {cities_a2_beat_b1} 个城市的 A2 整体 MAE 低于 B1。湖州是唯一例外，B1 的 MAE 为 {huzhou_b1:.2f}，A2 为 {huzhou_a2:.2f}。原始记录显示，湖州 2018 年有两个站点提供观测，其中 262002 站有记录的 6,881 个小时读数均为 151.0。这样的长期固定读数使持久性基线在该站占据明显优势，也会影响湖州和高浓度分组的总体结果。",
            styles["body"],
        ),
        PageBreak(),
    ]

    # ================= 第 8 页：案例分析与分层场景 =================
    c_good = case_stats["改善案例"]
    c_bad = case_stats["失败案例"]
    story += [p("8. 两次高值起报与分组误差", styles["h1"])]
    story += [
        fit_image(RESULTS / "cases.png", 16.6 * cm, 6.4 * cm),
        p("图 6：从种子 17 的未来 24 小时均有实测的窗口中，分别选取 A2 相对 B1 改善最大和退步最大的案例。", styles["caption"]),
        p("苏州与徐州的两种走势", styles["h2"]),
    ]
    story += bullets(
        [
            f"<b>苏州 {c_good['station_id']}，{c_good['origin']} 起报</b>　起报前两小时的 PM2.5 为 11.0 和 9.0，17:00 的记录突然升至 {c_good['b1_val']:.0f}.0，同一小时 PM10 为 38.0，随后一小时 PM2.5 回落至 22.0。原始观测显示了这次单小时尖峰，现有记录不足以判定其成因。B1 将起报值延续 24 小时，MAE 为 {c_good['b1_mae']:.1f}。A2 预测浓度回落，MAE 降至 {c_good['a2_mae']:.1f}，但每一小时的预测值仍高于实测值。",
            f"<b>徐州 {c_bad['station_id']}，{c_bad['origin']} 起报</b>　起报值为 {c_bad['b1_val']:.0f}，未来 24 小时实测持续在 {c_bad['true_min']:.0f}—{c_bad['true_max']:.0f}。B1 的 MAE 为 {c_bad['b1_mae']:.1f}。A2 在 24 个小时均低于实测，MAE 达到 {c_bad['a2_mae']:.1f}。在这次持续高值过程中，沿用起报时的读数更接近实测。",
        ],
        styles["bullet"],
    )

    story += [p("按预报覆盖、污染水平与历史完整度分层统计（2018 测试集，MAE）", styles["h2"])]
    scn_rows = [["场景分组", "共同有效标签数", "持久性 B1", "A1（历史气象）", "A2（+预报）", "主要现象"]]
    scn_notes = {
        "可匹配预报": "A2 比 A1 低 0.018，变化小于种子波动",
        "无匹配预报": "A1 与 A2 接近（相差 0.003）",
        "训练期P90及以上": "高浓度组中 A2 的误差高于 B1",
        "训练期P90以下": "常规浓度组中 A2 比 B1 低 15.1%",
        "历史PM25有效率不足80%": "历史稀疏时误差上升，A2 仍低于 B1",
        "历史PM25有效率至少80%": "历史较完整时 A2 的误差最低",
    }
    for grp in ["可匹配预报", "无匹配预报", "训练期P90及以上", "训练期P90以下", "历史PM25有效率不足80%", "历史PM25有效率至少80%"]:
        scn_rows.append(
            [
                {"训练期P90及以上": "实测浓度 ≥ 100", "训练期P90以下": "实测浓度 < 100", "历史PM25有效率不足80%": "历史观测覆盖 < 80%", "历史PM25有效率至少80%": "历史观测覆盖 ≥ 80%"}.get(grp, grp),
                f"{int(scn_n.loc[grp]):,}",
                f"{scn_piv.loc[grp, 'B1']:.3f}",
                f"{scn_piv.loc[grp, 'A1']:.3f}",
                f"{scn_piv.loc[grp, 'A2']:.3f}",
                scn_notes[grp],
            ]
        )
    story += [styled_table(scn_rows, [3.3 * cm, 2.3 * cm, 1.8 * cm, 2.2 * cm, 2.0 * cm, 5.8 * cm], font_size=7.8)]
    story += [
        Spacer(1, 0.15 * cm),
        p(
            f"训练期第 90 百分位对应原始浓度值 100.0。低于 100 的常规浓度组中，B1 和 A2 的 MAE 分别为 {scn_piv.loc['训练期P90以下', 'B1']:.2f} 和 {scn_piv.loc['训练期P90以下', 'A2']:.2f}。达到或超过 100 的高浓度组中，两者分别为 {scn_piv.loc['训练期P90及以上', 'B1']:.2f} 和 {scn_piv.loc['训练期P90及以上', 'A2']:.2f}。高浓度组既包含湖州的长期固定读数，也包含徐州这样连续一天的高浓度过程。在徐州这次起报中，A2 的 24 个预测值全部低于实测。",
            styles["body"],
        ),
        PageBreak(),
    ]
    # REPLACE END: 原脚本“第 6 页”注释起，至第 8 页末尾 PageBreak 后

    story += [p("9. 实验结论与适用范围", styles["h1"])]
    story += [
        p("什么时候值得使用完整模型？", styles["h2"]),
        p(f"在 2018 年测试集上，完整模型 A2 的整体平均绝对误差为 {a2.MAE:.2f}，较沿用最近一次有效读数的基线 B1 低 {baseline_gain:.1f}%。两种方法的优势出现在不同的预测时距。预测下一小时时，最近读数更准。从第 4 小时起，A2 的误差持续低于 B1，直到第 24 小时。", styles["body"]),
        p("三种新增信息中，历史气象的作用最稳定。在相同模型中加入过去的温度、湿度和风速后，三次训练的整体误差都下降。进一步加入天气预报或邻站信息，对应的整体平均绝对误差分别下降 0.008 和 0.011，且改善方向随训练而变。", styles["body"]),
        p("高浓度过程暴露了什么问题？", styles["h2"]),
        p(f"在实测 PM2.5 达到或超过 100 的样本中，B1 的平均绝对误差为 {scn_piv.loc['训练期P90及以上','B1']:.2f}，A2 为 {scn_piv.loc['训练期P90及以上','A2']:.2f}。苏州和徐州的案例说明，同样从高读数开始，接下来的走势可以完全不同。苏州读数很快回落，沿用高值造成较大误差。徐州连续一天维持高浓度，A2 却连续低估。这两次起报的区别在于高值持续了多久，起报时的浓度本身不足以解释两种方法的误差差异。", styles["body"]),
        p("哪些条件影响结果的解读？", styles["h2"]),
        p("预报的目标时刻相隔 3 小时，精确匹配后只有约三成逐小时目标能用上预报。本实验的空间图按地理距离固定连接，没有描述风向变化。模型只训练了 4 轮，输入缩放后还会限制极端值的范围。这些条件限制了对预报、邻站信息和高浓度表现的解释。", styles["body"]),
        PageBreak(),
    ]
    story += [
        p("10. 成员分工、复现记录与参考文献", styles["h1"]),
        p("成员分工", styles["h2"]),
    ]
    contribution = [
        ["成员与任务", "主要贡献", "对应产物"],
        ["陈学欣<br/>组长 · D", "依据站点经纬度构建近邻图，实现时空图卷积模型和气象融合，比较开启和关闭邻站信息传递时的预测误差。", "站点图、时空模型及对照实验记录"],
        ["董鑫<br/>组员 · A", "清洗六类污染物观测，核查站点覆盖率、缺失和异常读数，构建 48 小时历史窗口与未来 24 小时的预测标签。", "逐小时空气质量数据、样本读取接口、质量报告"],
        ["吴方博<br/>组员 · B", "按区县或城市匹配实测气象，按发布时间与目标时刻选择可用天气预报，核查匹配覆盖率。担任答辩汇报人。", "气象特征、预报匹配样例与核查记录"],
        ["陈欣源<br/>组员 · C", "实现持久性与日周期两种基线，搭建时间卷积网络（TCN），整理配置、训练记录与预测结果。", "基线、时间模型、训练日志与逐时预测"],
        ["汪凌志<br/>组员 · E", "统一训练和评价流程，汇总不同预测时距、城市及浓度下的误差，分析典型案例并复核实验结果。", "评价脚本、结果表、案例图与复现记录"],
    ]
    story += [styled_table(contribution, [2.8 * cm, 9.25 * cm, 4.7 * cm], font_size=9.0)]
    story += [
        p("复现记录", styles["h2"]),
        p(
            f'项目仓库：<link href="{PROJECT_REPOSITORY}" color="#176B87"><u>{PROJECT_REPOSITORY}</u></link>。'
            f"项目按 preprocessing、models、experiments 的顺序准备数据、载入模型并生成预测。整体及逐小时指标见 {repo_link('results/summary.csv')}，"
            f"分组指标与案例见 {repo_link('results/scenarios.csv')} 和 {repo_link('results/cases.csv')}。",
            styles["body"],
        ),
        p(
            f"独立核查记录见 {repo_link('results/release_verification.json')} 和 {repo_link('results/github_reproduction.json')}。前者核验数据清单、预测数组和 TCN 全部 24 个时距，"
            "后者记录从提交 267807a 的空缓存环境重建 4,550 行汇总表，重建文件与发布文件的 SHA-256 校验值一致。",
            styles["body"],
        ),
        p("参考文献、代码与数据", styles["h2"]),
    ]
    references = [
        '[1] Bai S, Kolter J Z, Koltun V. An Empirical Evaluation of Generic Convolutional and Recurrent Networks for Sequence Modeling. arXiv:1803.01271, 2018. 参考代码：<link href="https://github.com/locuslab/TCN" color="#176B87"><u>github.com/locuslab/TCN</u></link>',
        '[2] Yu B, Yin H, Zhu Z. Spatio-Temporal Graph Convolutional Networks: A Deep Learning Framework for Traffic Forecasting. IJCAI, 2018, 3634–3640. 参考代码：<link href="https://github.com/VeritasYin/STGCN_IJCAI-18" color="#176B87"><u>github.com/VeritasYin/STGCN_IJCAI-18</u></link>',
        f"[3] 课程项目数据集，江浙沪空气质量、实测气象与天气预报（2015—2018）。数据来源和提取范围见 {repo_link('data/dataset_summary.json')}，冻结实验配置见 {repo_link('config/settings.json')}。",
    ]
    story += [p(item, styles["small"]) for item in references]

    return story


def main():
    register_fonts()
    styles = make_styles()
    summary, metrics, scenarios, cases, coverage, settings, dataset, frozen_runs = load_inputs()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.55 * cm,
        bottomMargin=1.7 * cm,
        title="融合气象信息的江浙沪 PM2.5 短期时空预测",
        author="陈学欣（组长，D）、董鑫（A）、吴方博（B，答辩汇报人）、陈欣源（C）、汪凌志（E）",
    )
    doc.build(
        build_story(summary, metrics, scenarios, cases, coverage, settings, dataset, frozen_runs, styles),
        onFirstPage=no_footer,
        onLaterPages=footer,
    )
    print(f"已生成实验报告：{OUTPUT}")


if __name__ == "__main__":
    main()
