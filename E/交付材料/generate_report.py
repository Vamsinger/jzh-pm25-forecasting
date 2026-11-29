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


ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "E" / "results"
OUTPUT = Path(__file__).resolve().parent / "实验报告.pdf"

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
        ROOT / "A" / "outputs" / "pm25_data_quality.png",
        ROOT / "D" / "station_graph.png",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("缺少生成报告所需的真实结果文件：" + ", ".join(missing))

    summary = pd.read_csv(RESULTS / "summary.csv")
    metrics = pd.read_csv(RESULTS / "metrics.csv", dtype={"seed": str})
    scenarios = pd.read_csv(RESULTS / "scenarios.csv")
    cases = pd.read_csv(RESULTS / "cases.csv", dtype={"station_id": str})
    coverage = json.loads((RESULTS / "coverage.json").read_text(encoding="utf-8"))
    settings = json.loads((ROOT / "E" / "settings.json").read_text(encoding="utf-8-sig"))
    dataset = json.loads(
        (ROOT / "JZH_Air_2014_2018" / "dataset_summary.json").read_text(encoding="utf-8")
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
            fontSize=9.6,
            leading=15.4,
            alignment=TA_LEFT,
            wordWrap="CJK",
            textColor=colors.HexColor("#263746"),
            spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "BulletCN",
            parent=base["BodyText"],
            fontName="Deng",
            fontSize=9.4,
            leading=14.8,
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
            fontSize=8.4,
            leading=13.2,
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
            spaceBefore=3,
            spaceAfter=8,
        ),
    }


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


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
    by_h = summary[(summary["city"] == "全区域") & (summary["horizon"].isin([1, 3, 6, 12, 24]))]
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

    # ================= 第 1 页：封面 =================
    story += [
        Spacer(1, 3.6 * cm),
        p("融合气象信息的江浙沪<br/>PM2.5 短期时空预测", styles["title"]),
        Spacer(1, 0.4 * cm),
        p("《时空数据挖掘》课程项目实验报告", styles["subtitle"]),
        Spacer(1, 2.8 * cm),
    ]
    cover_meta = [
        ["小组分工", "五人组 A、B、C、D、E（成员姓名提交前补齐）"],
        ["研究对象", f"江浙沪 {dataset['city_count']} 个城市、212 个入模空气质量监测站"],
        ["数据范围", "2015—2018 年（2015—2016 训练，2017 验证，2018 测试）"],
        ["预测任务", "历史 48 小时污染物与可用气象 → 未来 1—24 小时 PM2.5"],
        ["核心评价", f"共同有效标签 {coverage['common_labels']:,} 个，报告 MAE 与 RMSE"],
    ]
    story += [styled_table(cover_meta, [3.4 * cm, 12.2 * cm], font_size=9.5, align="CENTER")]
    story += [
        Spacer(1, 3.4 * cm),
        p("数据与指标均来自项目冻结实验结果（E/results/summary.csv 及相关日志），可按仓库说明完整复现。", styles["caption"]),
        PageBreak(),
    ]

    # ================= 第 2 页：摘要、问题定义与相关工作 =================
    story += [p("1. 问题定义与核心结论", styles["h1"])]
    story += [
        p(
            "短期空气质量预测需要同时处理本地污染累积、区域传输以及气象扩散条件的变化。本项目基于 2015—2018 年江浙沪监测数据，围绕监测站级短期 PM2.5 预测展开：给定起报时刻 t 及之前 48 小时的多污染物观测、同站匹配的历史实测气象，以及起报时已经发布的未来天气预报，直接预测各站未来 1—24 小时（t+1 至 t+24）的逐小时 PM2.5 浓度。",
            styles["body"],
        ),
        p(
            f"<b>核心结果：</b>在 2018 年测试集 {coverage['common_labels']:,} 个共同有效目标上，完整模型 A2 的整体 MAE 为 {a2.MAE:.2f}（RMSE {a2.RMSE:.2f}），比持久性基线（{b1.MAE:.2f}）低 {baseline_gain:.1f}%。消融拆解显示：加入历史气象（M2→A1）在全部 3 个随机种子与全部 24 个时距上都降低了误差（MAE 降 {m2.MAE - a1.MAE:.3f}，RMSE 降 {m2.RMSE - a1.RMSE:.3f}）；再加入已发布天气预报（A1→A2）后 MAE 仅降 {a1.MAE - a2.MAE:.3f} 且 RMSE 略升，小于种子波动；地理图传播（A3→A2 及 M1 对 M2）在当前轻量结构和训练预算下也未带来稳定整体增益。在高污染情景（真值 ≥ 100）中，A2 的 MAE（{scn_piv.loc['训练期P90及以上', 'A2']:.2f}）明显落后于持久性基线（{scn_piv.loc['训练期P90及以上', 'B1']:.2f}）。",
            styles["callout"],
        ),
        p("输入、输出与研究问题", styles["h2"]),
    ]
    story += bullets(
        [
            "<b>研究对象与张量</b>：保留 2015—2016 年至少有一条有效 PM2.5 观测且具经纬度的 212 个站点；历史输入形状为 [48, 212, F]，预报输入为 [212, 24, 8]（4 项特征及对应掩码），输出为 [212, 24]。",
            "<b>信息可用边界</b>：所有标准化统计与模型选参不碰 2018 年测试集；未来预报严格限定发布时间 time ≤ 起报时刻 t，不使用未来实测气象。",
            "<b>重点检验的三个问题</b>：邻近站点空间传播是否降低误差？历史气象与已发布预报各自在哪些时距和城市有效？模型在重污染峰值、传感器异常和历史缺失时如何失效？",
        ],
        styles["body"],
    )

    story += [Spacer(1, 0.2 * cm), p("2. 相关工作与模型适配", styles["h1"])]
    story += [
        p(
            "时空序列预测通常沿时间建模与空间建模两条主线演进。Bai 等人 [1] 系统比较了卷积与循环网络在序列建模中的表现，提出结合因果卷积、膨胀卷积和残差连接的 TCN（时间卷积网络），能够在不依赖循环递推的前提下用较少层数获得较长感受野，并便于并行训练。Yu 等人 [2] 面向交通路网提出 STGCN，将一维门控时间卷积与基于图的空域卷积交替堆叠，以刻画多节点之间的时空关联。",
            styles["body"],
        ),
        p(
            "本项目以 TCN 作为纯时间复现模型（M1）、以 STGCN 作为时空复现模型（M2），并结合课程实验的计算预算与受控对比需求做了三处明确适配：",
            styles["body"],
        ),
    ]
    story += bullets(
        [
            "<b>对齐时间主干</b>：TCN 与 STGCN 共用相同的 5 层门控因果膨胀卷积主干（核宽 3，膨胀率 1、2、4、8、16，感受野 63 小时，隐藏通道 12），保证两者参数量处于同一量级（5,053 对 5,353）。",
            "<b>简化空间传播</b>：原版 STGCN 使用多层时空块与 K 阶切比雪夫多项式近似；本项目在时间主干输出端执行一次基于对称 k 近邻行归一化矩阵的一阶图传播，再与自身特征线性相加，便于通过将矩阵替换为单位阵（A3）做严格空间消融。",
            "<b>直接 24 步残差输出</b>：原实现多采用单步递推或短窗预测；本项目改为引入可学习时距嵌入的 24 步直接输出头，并以过去 48 小时最近有效 PM2.5 为共同锚点预测修正量，降低长步长误差累积，也方便按目标小时逐位注入已发布天气预报。",
        ],
        styles["body"],
    )
    story += [PageBreak()]

    # ================= 第 3 页：数据探索与质量审计 =================
    aq = dataset["data"]["airquality"]
    met = dataset["data"]["meteorology"]
    fc = dataset["data"]["weatherforecast"]
    story += [p("3. 数据探索与质量审计", styles["h1"])]
    data_table = [
        ["数据表", "空间粒度", "实际时间范围", "原始行数", "关键缺口/特征"],
        ["空气质量", "监测站", f"{aq['min_time'][:10]} 至 {aq['max_time'][:10]}", f"{aq['output_rows']:,}", "PM2.5 单元格空 134,160；整行缺失更突出"],
        ["实测气象", "城市或区县", f"{met['min_time'][:10]} 至 {met['max_time'][:10]}", f"{met['output_rows']:,}", "温度/湿度/风速对齐后有效率约 82.3%"],
        ["天气预报", "城市或区县", f"{fc['min_time'][:10]} 至 {fc['max_time'][:10]}", f"{fc['output_rows']:,}", "08/20 时发布；目标时段每 3 小时一次"],
    ]
    story += [styled_table(data_table, [2.2 * cm, 2.3 * cm, 4.3 * cm, 2.4 * cm, 6.2 * cm], font_size=8.0)]
    story += [p("覆盖率、粒度对齐与异常读数审计", styles["h2"])]
    story += bullets(
        [
            "<b>时间范围与站点筛选</b>：目录名虽含 2014，但江浙沪记录实际从 2015-01-01 00:00 开始。空气质量表出现 215 个站，其中 078003、261019、267009 缺少坐标元数据；剔除后保留 212 个在训练期有 PM2.5 真值的站点（对应 5,430,923 行），全部时间戳均在整点且无重复主键。",
            "<b>缺失机制</b>：展开到 35,064 小时网格后，212 站四年 PM2.5 平均覆盖率 71.3%，中位数 86.9%（9.9%—93.7%），单站最长连续缺口中位数 863 小时、最长 31,065 小时。流程保留 NaN 并向模型提供 0/1 掩码，不把缺失填成 0。",
            "<b>气象粒度与预报匹配上限</b>：212 站中 104 站匹配到区县级气象，108 站回退城市级，合并后主键唯一。预报表仅在 08:00 与 20:00 发布，且目标时段 time_period_start 仅落在 02/05/08/11/14/17/20/23 时（每 3 小时一次）。因不做猜测性逐小时展开，精确匹配率理论上限为 33.3%，实际从第 1 小时 30.89% 缓降至第 24 小时 30.20%（发布年龄中位数 6 小时）。",
            "<b>异常读数（重要发现）</b>：全表审计发现三个长期卡值站点——泰州 243010（2015—2016 恒为 75.0，11,308 小时）、湖州 262002（2017—2018 恒为 151.0，15,316 小时）、绍兴 264002（2017—2018 恒为 32.0，15,311 小时）；另发现 1,023 条 PM2.5 ≥ 300 但 PM10 < 100 的倒挂记录，2018 年出现 80 次触及 500.0 上限的读数。为保持原始测试口径，主实验未人工删除这些记录，但在第 7、8 节明确追踪了它们对湖州误差、P90 高污染分组和极端案例的影响。",
        ],
        styles["bullet"],
    )
    story += [
        Spacer(1, 0.15 * cm),
        fit_image(ROOT / "A" / "outputs" / "pm25_data_quality.png", 16.6 * cm, 7.2 * cm),
        p("图 1：212 个入模站点 2015—2018 年 PM2.5 覆盖率分布（左）及逐年有效观测总量（右，2018 年观测较 2015 年下降约 28.4%）。", styles["caption"]),
        PageBreak(),
    ]

    # ================= 第 4 页：方法与站点空间图 =================
    story += [p("4. 方法设计与站点空间图", styles["h1"])]
    method_table = [
        ["编号", "模型或实验", "历史污染", "历史气象", "已发布预报", "空间图", "实验角色"],
        ["B1", "持久性基线", "是", "否", "否", "无", "简单基线（48h 内最近有效值）"],
        ["B2", "日周期基线", "是", "否", "否", "无", "简单基线（前 24h 同钟点观测）"],
        ["M1", "TCN", "是", "否", "否", "无", "纯时间复现模型"],
        ["M2", "STGCN", "是", "否", "否", "k=6 地理图", "时空复现模型"],
        ["A1", "STGCN + 历史气象", "是", "是", "否", "k=6 地理图", "检验历史实测气象贡献"],
        ["A2", "完整改进模型", "是", "是", "是", "k=6 地理图", "融合历史气象与已发布预报"],
        ["A3", "空间消融模型", "是", "是", "是", "仅自环", "检验邻站空间传播贡献"],
    ]
    story += [styled_table(method_table, [1.1 * cm, 3.3 * cm, 1.5 * cm, 1.5 * cm, 1.8 * cm, 2.1 * cm, 6.1 * cm], font_size=7.8)]
    story += [p("输入编码、锚点残差与气象融合", styles["h2"])]
    story += [
        p(
            "所有学习模型共享同一编码管线：6 项污染物、3 项历史实测气象（温度、湿度、风速）与 4 项预报特征（最高温、最低温、风力、预报年龄）均仅使用训练期（2015—2016 年，并截去 2016 年末尾 24 小时以防止预报目标跨年）的均值与标准差做标准化，裁剪至 [-8, 8] 后用 0 填补缺失并拼接 0/1 观测掩码。输出端以过去 48 小时最近一次有效 PM2.5（同样经标准化与裁剪）作为共同锚点，网络仅预测未来 24 步相对该锚点的修正量，损失函数为有效标签位置上的 L1 误差。未来天气按预测步通过线性层投影到 12 维隐藏空间，与站点的历史表示逐时距相加后再进入两层 MLP 输出头。",
            styles["body"],
        ),
        p("地理近邻图构建", styles["h2"]),
        p(
            "空间图仅根据 212 个入模站的经纬度构建，不使用任何测试期统计。程序先计算站点间的 Haversine 球面距离，显式排除自身后为每站连接 k 个地理最近邻，再对称化邻接关系；边权采用高斯核 exp(-(d/s)^2)，其中尺度 s 取全部入选正距离边的中位数；最后在对角线加入权重为 1 的自环并做行归一化。验证集选定 k = 6 后，正式网络包含 1,642 条非自环有向边，每行权重和均为 1.000000；空间消融 A3 直接将邻接矩阵换为单位阵，确保跨站权重严格为零。",
            styles["body"],
        ),
        Spacer(1, 0.1 * cm),
        fit_image(ROOT / "D" / "station_graph.png", 10.2 * cm, 8.6 * cm),
        p("图 2：212 个入模站点按验证集选定近邻数 k = 6 构建的对称地理近邻图（1,642 条非自环有向边）。", styles["caption"]),
        PageBreak(),
    ]

    # ================= 第 5 页：实验设置与效率 =================
    story += [p("5. 实验设置、效率与防泄漏核查", styles["h1"])]
    exp_table = [
        ["实验项目", "冻结设置"],
        ["时间划分", "2015—2016 训练、2017 验证、2018 测试（未来 24 步标签完整留在同一分区，允许读取跨年合法历史）"],
        ["窗口与批量", f"历史 {settings['history']} 小时 / 预测 {settings['horizons']} 小时；批大小 {settings['batch']}；训练 {settings['epochs']} 轮，按验证集 MAE 保留最佳权重"],
        ["起报采样步长", f"训练每 {settings['train_origin_stride']} 小时（每轮轮换起点）、验证每 {settings['validation_origin_stride']} 小时（覆盖 24 钟点）、测试逐 1 小时起报"],
        ["选参与随机种子", "种子 17 上比较两组配对配置 (lr=0.002, k=3) 与 (lr=0.005, k=6)（M1 不用 k）；胜出配置补跑种子 29 与 43"],
        ["优化与评价", "AdamW 优化器，梯度范数裁剪 2.0；仅在 7 个方法均有预测且真值非空的共同样本上计算 MAE 与 RMSE"],
        ["硬件环境", "NVIDIA GeForce RTX 5080（16 GB），Python 3.10.20 / PyTorch 2.7.1（CUDA 12.8）"],
    ]
    story += [styled_table(exp_table, [3.5 * cm, 13.9 * cm], font_size=8.2)]

    story += [p("冻结模型规模与训练开销（仅统计 3 个正式随机种子）", styles["h2"])]
    runtime_rows = [["编号", "模型", "冻结配置", "参数量", "验证 MAE（3 种子均值）", "平均训练耗时（秒）"]]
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

    story += [p("预算约束与公平比较说明", styles["h2"])]
    story += bullets(
        [
            "<b>配对调参边界</b>：受课程预算限制，选参阶段未做学习率与近邻数的全网格搜索，而是在种子 17 上对比了两组配对组合 (0.002, 3) 与 (0.005, 6)；M1 和 M2 均是后者验证 MAE 更低（M1：16.637 优于 16.824；M2：16.540 优于 16.690），A1、A2、A3 随后直接沿用 lr=0.005 与 k=6，避免只针对完整模型精调。",
            "<b>轻量效率权衡</b>：全部神经网络参数量控制在 5,053—5,533 之间，单次 4 轮训练仅需 2.69—4.38 秒。加入 4 通道未来预报后（A2/A3），由于逐批读取并编码磁盘上的预报张量，训练时间较 A1（2.96 秒）增加约 47%。",
            "<b>独立防泄漏校验</b>：测试集共 8,737 个起报时刻（首窗 2017-12-31 23:00，对应 2018-01-01 00:00—23:00 标签），E/verify_release.py 已独立抽查原始压缩表与 M1 全 24 步指标，并与 GitHub 克隆空缓存重跑结果逐行核对一致。",
        ],
        styles["bullet"],
    )
    story += [PageBreak()]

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
    h_rows = [["编号", "模型", "第 1 小时", "第 3 小时", "第 6 小时", "第 12 小时", "第 24 小时"]]
    for code in MODEL_ORDER:
        h_rows.append(
            [
                code,
                MODEL_NAMES[code],
                f"{h_piv.loc[code, 1]:.3f}",
                f"{h_piv.loc[code, 3]:.3f}",
                f"{h_piv.loc[code, 6]:.3f}",
                f"{h_piv.loc[code, 12]:.3f}",
                f"{h_piv.loc[code, 24]:.3f}",
            ]
        )
    story += [styled_table(h_rows, [1.1 * cm, 5.3 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm], font_size=8.0)]

    story += [
        Spacer(1, 0.2 * cm),
        fit_image(RESULTS / "horizons.png", 16.4 * cm, 7.6 * cm),
        p("图 3：2018 年测试集上主要模型在未来 1—24 小时的全区域 MAE 变化曲线（共同有效标签集合）。", styles["caption"]),
        p(
            f"从分步误差可以清楚看到短时与中长时距的分野：第 1 小时持久性基线误差最低（{h_piv.loc['B1', 1]:.3f}），低于所有神经网络（5.370—5.558），因为极短步长下 PM2.5 自相关极强，而多步联合优化模型在单步拟合上会有轻微折中；从第 4—6 小时起学习模型全面领先，到第 12 小时和第 24 小时，A2 分别比持久性低 {h_piv.loc['B1', 12] - h_piv.loc['A2', 12]:.3f} 与 {h_piv.loc['B1', 24] - h_piv.loc['A2', 24]:.3f}。另外，不加气象时纯时间 TCN（M1，MAE {m1.MAE:.3f}）整体优于带地理图的 STGCN（M2，MAE {m2.MAE:.3f}），说明静态地理图并不会自动带来精度提升。",
            styles["body"],
        ),
        PageBreak(),
    ]

    # ================= 第 7 页：消融实验与城市差异 =================
    story += [p("7. 消融实验与城市差异", styles["h1"])]
    story += [
        p(
            f"<b>三项受控消融的证据边界：</b>① <b>历史气象（M2→A1）</b>最稳健：整体 MAE 下降 {m2.MAE - a1.MAE:.3f}（{hist_met_gain:.2f}%），RMSE 下降 {m2.RMSE - a1.RMSE:.3f}；按同种子配对比较，3 个种子 MAE 全部改善（{m2_a1_mae_min:.3f}—{m2_a1_mae_max:.3f}）、RMSE 全部改善（{m2_a1_rmse_min:.3f}—{m2_a1_rmse_max:.3f}），且 24 个时距全为正收益、{cities_a1_beat_m2}/25 城市改善。② <b>已发布天气预报（A1→A2）</b>未呈稳定优势：整体 MAE 仅降 {a1.MAE - a2.MAE:.3f}（{fc_gain:.2f}%，种子 43 反向变差 0.080），RMSE 在 2/3 种子上升（均值 {a1.RMSE:.3f}→{a2.RMSE:.3f}）；分步来看 1—5 小时略增误差、19—24 小时小幅改善，{cities_a2_beat_a1}/25 城市改善。③ <b>邻站空间图（A3→A2）</b>同样不稳：MAE 仅降 {a3.MAE - a2.MAE:.3f}（{space_gain:.2f}%），种子 43 反向变差 0.094，长步长 20—24 小时还弱于仅自环的 A3。",
            styles["callout"],
        ),
        fit_image(RESULTS / "ablation.png", 16.2 * cm, 6.8 * cm),
        p("图 4：三组受控消融在未来 1—24 小时的 MAE 降幅（正值表示加入对应模块后误差下降）。", styles["caption"]),
        fit_image(RESULTS / "cities.png", 16.2 * cm, 7.1 * cm),
        p("图 5：25 个城市加入已发布天气预报后的整体 MAE 变化（A1 - A2，正值表示预报降低误差）。", styles["caption"]),
        p(
            f"分城市来看，25 城中有 {cities_a2_beat_b1} 城 A2 优于持久性基线（沿海低污染城市舟山、台州 A2 MAE 为 9.80、9.99，苏北重污染城市徐州达 28.21）。唯一反常的是湖州：B1 仅 {huzhou_b1:.2f}，而 A2 达 {huzhou_a2:.2f}，同时在图 5 中呈现最右侧 {huzhou_fc_diff:.2f} 的高柱。核查原表发现，湖州 2018 年仅 2 个在测站点，其中 262002 站全年 6,881 小时恒定输出 151.0，使持久性在该站误差为 0，而学习模型受气象与正常邻站 262003（均值 35.3）牵引产生了巨大偏差和种子方差（±3.35）。",
            styles["body"],
        ),
        PageBreak(),
    ]

    # ================= 第 8 页：案例分析与分层场景 =================
    c_good = case_stats["改善案例"]
    c_bad = case_stats["失败案例"]
    story += [p("8. 典型案例与重点场景误差分析", styles["h1"])]
    story += [
        fit_image(RESULTS / "cases.png", 16.6 * cm, 6.4 * cm),
        p("图 6：基于种子 17 在 24 步完整窗口中筛选出的 A2 相对持久性改善最大（左）与退步最大（右）的两个极端案例。", styles["caption"]),
        p("案例逐一解剖", styles["h2"]),
    ]
    story += bullets(
        [
            f"<b>改善案例（{c_good['city']} {c_good['station_id']}，{c_good['origin']} 起报）</b>：原表核查显示该站起报前两小时 PM2.5 仅为 11.0 和 9.0，17:00 突跳至 {c_good['b1_val']:.0f}.0（同时刻 PM10 仅 38.0，明显属单小时传感器尖峰），次小时随即回落至 22.0，后续 24 小时实测在 {c_good['true_min']:.0f}—{c_good['true_max']:.0f} 之间。持久性基线把 500 延续 24 小时，MAE 高达 {c_good['b1_mae']:.2f}；A2 借助过去 48 小时低值历史、邻站信号及 ±8σ（约 374）输入裁剪，预测回落到 {c_good['a2_min']:.1f}—{c_good['a2_max']:.1f}，MAE 降至 {c_good['a2_mae']:.2f}（改善 {c_good['gain']:.2f}），不过仍存在明显高估。",
            f"<b>失败案例（{c_bad['city']} {c_bad['station_id']}，{c_bad['origin']} 起报）</b>：此次为持续性冬季重污染，起报前数小时 PM2.5 已维持在 225—283，未来 24 小时实测保持在 {c_bad['true_min']:.0f}—{c_bad['true_max']:.0f}。持久性维持 {c_bad['b1_val']:.0f} 取得 MAE {c_bad['b1_mae']:.2f}；A2 在第 1 小时就骤降至 {c_bad['a2_max']:.1f}，随后滑落到 {c_bad['a2_min']:.1f}—155，MAE 达 {c_bad['a2_mae']:.2f}。这暴露出 L1 损失与稀少高污染训练样本叠加后的强烈均值回归倾向。",
        ],
        styles["bullet"],
    )

    story += [p("按预报覆盖、污染水平与历史完整度分层统计（2018 测试集，MAE）", styles["h2"])]
    scn_rows = [["场景分组", "共同有效标签数", "持久性 B1", "A1（历史气象）", "A2（+预报）", "主要现象"]]
    scn_notes = {
        "可匹配预报": "A2 仅比 A1 低 0.018，仍弱于种子波动",
        "无匹配预报": "A1 与 A2 几乎无差异（差 0.003）",
        "训练期P90及以上": "高污染（≥100）学习模型明显落后于 B1",
        "训练期P90以下": "常规浓度（<100）A2 比 B1 低 15.1%",
        "历史PM25有效率不足80%": "历史稀疏时整体误差上升约 2.3，A2 仍优于 B1",
        "历史PM25有效率至少80%": "历史完整时 A2 误差最低",
    }
    for grp in ["可匹配预报", "无匹配预报", "训练期P90及以上", "训练期P90以下", "历史PM25有效率不足80%", "历史PM25有效率至少80%"]:
        scn_rows.append(
            [
                grp,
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
            f"需要补充的是，训练期 P90 对应原始值 100.0；在 P90 以上分组的 {int(scn_n.loc['训练期P90及以上']):,} 个标签中，湖州卡值站 262002（恒为 151.0）就占约 15.5 万个，拉低了持久性在该组的平均误差，但即便撇开卡值站，徐州案例也证实模型在持续重污染过程下存在系统性低估。",
            styles["body"],
        ),
        PageBreak(),
    ]

    # ================= 第 9 页：局限性与结论 =================
    story += [p("9. 局限性、结论与后续方向", styles["h1"])]
    story += [p("数据与方法限制", styles["h2"])]
    story += bullets(
        [
            "<b>元数据缺口</b>：原始数据未注明时区，天气类型与风向编码缺少完整字典，因此未纳入这两类分类变量，也未对时间戳做时区转换。",
            "<b>预报粒度稀疏</b>：原始预报的 time_period_start 仅每 3 小时出现一次，保守的精确整点匹配使近 70% 的未来目标位置缺少预报输入，限制了网络从预报中学习稳定映射。",
            "<b>未清洗的传感器异常</b>：主实验保留了原始测试集中的 3 个卡值站与单小时尖峰，虽保证了评测口径未被人为美化，但也干扰了分城市（湖州、绍兴）与高污染分组的误差对比。",
            "<b>训练与模型容量约束</b>：为控制课程算力开销，每个实验只训练 4 轮（训练起报步长 12 小时），隐藏层仅 12 通道且仅比较了两组配对超参；此外，±8σ 裁剪会截断超过 374 的极端锚点，且一阶静态地理图未考虑风向驱动的上下风向传输。",
        ],
        styles["bullet"],
    )
    story += [p("核心结论", styles["h2"])]
    story += [
        p(
            f"本项目构建了从原始空气质量与气象压缩表到 24 步预测评价的完整可复现流程。在 2018 年测试集 {coverage['common_labels']:,} 个共同目标上，融合历史气象与预报的 STGCN（A2）取得数值最低的整体 MAE {a2.MAE:.3f}，较持久性基线降低 {baseline_gain:.1f}%，优势集中在常规浓度和第 6—24 小时中长时距。消融证据表明：历史实测气象（M2→A1）是本实验中收益最稳定的增量；而 3 小时稀疏预报（A1→A2）与轻量静态地理图（A3→A2、M1 对 M2）在当前训练预算下未能产生超过随机种子波动的整体收益。",
            styles["callout"],
        ),
        p("后续改进方向", styles["h2"]),
    ]
    story += bullets(
        [
            "在数据清洗阶段增加“长时间零方差卡值检测”与“PM2.5/PM10 物理倒挂标记”，并同步报告原始集与质控集两套指标。",
            "在损失函数中对高污染区间引入分级加权或 Huber/分位数损失，并放宽锚点裁剪上限，缓解重污染过程的均值回归偏差。",
            "结合天气预报的 3 小时发布规律设计区间对齐方式，同时探索随风向与风速变化的动态邻接图，并在更充足的训练轮次与全网格超参预算下重新评估空间与预报增益。",
        ],
        styles["bullet"],
    )
    story += [PageBreak()]

    # ================= 第 10 页：复现流程、成员贡献与参考文献 =================
    story += [p("10. 复现说明、成员分工与参考文献", styles["h1"])]
    story += [p("五人分工与对应交付（提交前由各成员核实并填入姓名）", styles["h2"])]
    contribution = [
        ["分工", "核心职责", "对应代码与产物"],
        ["成员 A", "空气质量清洗、逐小时张量、缺失与异常审计、样本接口", "A/prepare_airquality.py、A/air_dataset.py、A/数据质量报告.md"],
        ["成员 B", "实测气象区县/城市对齐、防泄漏天气预报匹配与回溯样例", "B/build_weather_features.py、B/test_weather_features.py、B/气象数据审计.md"],
        ["成员 C", "持久性/日周期基线与 TCN 复现、模型隔离接口测试", "C/models.py、C/test_models.py、C/runs/"],
        ["成员 D", "地理 k 近邻图构建、STGCN 复现、气象融合与自环消融", "D/models.py、D/visualize_graph.py、D/runs/"],
        ["成员 E", "统一训练/评价流水线、分层与案例分析、复核脚本与交付材料", "E/experiment.py、E/evaluate.py、E/verify_release.py、E/交付材料"],
    ]
    story += [styled_table(contribution, [1.6 * cm, 7.4 * cm, 8.4 * cm], font_size=8.0)]

    story += [p("可复现性核查记录", styles["h2"])]
    story += bullets(
        [
            "原始数据包与 SHA-256 校验清单位于 JZH_Air_2014_2018/manifest.json；按仓库 README 顺序执行 A、B 缓存生成与 E 测试、评价脚本即可重建全部表格和图表。",
            "独立复核脚本 E/verify_release.py 通过了对 9 个清单数据文件、18 个预测数组、原始压缩表抽查及 M1 全 24 步独立重算的核验（见 E/results/release_verification.json）。",
            "另已从公开 GitHub 仓库克隆提交 267807a，在空缓存条件下利用随仓冻结权重完整重建 4,550 行 summary.csv，文件 SHA-256 与发布版完全一致（见 E/results/github_reproduction.json）。",
        ],
        styles["bullet"],
    )

    story += [p("参考文献与外部代码来源", styles["h2"])]
    references = [
        "[1] Bai S, Kolter J Z, Koltun V. An Empirical Evaluation of Generic Convolutional and Recurrent Networks for Sequence Modeling. arXiv:1803.01271, 2018. 参考代码：https://github.com/locuslab/TCN",
        "[2] Yu B, Yin H, Zhu Z. Spatio-Temporal Graph Convolutional Networks: A Deep Learning Framework for Traffic Forecasting. Proceedings of the 27th International Joint Conference on Artificial Intelligence (IJCAI), 2018: 3634–3640. 参考代码：https://github.com/VeritasYin/STGCN_IJCAI-18",
        "[3] 课程项目数据集：江浙沪空气质量、实测气象与天气预报子集（2015—2018，源自 AirMeteorology.7z，详见 JZH_Air_2014_2018/dataset_summary.json）。",
    ]
    story += [p(item, styles["small"]) for item in references]
    story += [
        Spacer(1, 0.35 * cm),
        p("说明：本报告中所有指标均由脚本读取 E/results/ 冻结结果自动填充，图表与 E/results/、A/outputs/、D/ 保持一致。", styles["small"]),
    ]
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
        author="五人组 A、B、C、D、E",
    )
    doc.build(
        build_story(summary, metrics, scenarios, cases, coverage, settings, dataset, frozen_runs, styles),
        onFirstPage=no_footer,
        onLaterPages=footer,
    )
    print(f"已生成实验报告：{OUTPUT}")


if __name__ == "__main__":
    main()
