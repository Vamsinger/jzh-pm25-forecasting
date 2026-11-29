"""从真实实验结果生成 10 页 16:9 中文可编辑答辩幻灯片 PPTX（基于 python-pptx）。"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "E" / "results"
OUTPUT = Path(__file__).resolve().parent / "答辩幻灯片.pptx"

FONT_NAME = "Microsoft YaHei"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

NAVY = RGBColor(0x17, 0x32, 0x4D)
TEAL = RGBColor(0x17, 0x6B, 0x87)
RUST = RGBColor(0xA8, 0x4A, 0x32)
INK = RGBColor(0x26, 0x37, 0x46)
GRAY = RGBColor(0x55, 0x66, 0x75)
PALE = RGBColor(0xF2, 0xF6, 0xF8)
WARM = RGBColor(0xFF, 0xF4, 0xEF)
BORDER = RGBColor(0xD2, 0xDC, 0xE4)
WARM_BORDER = RGBColor(0xE6, 0xBE, 0xAF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

MODEL_ORDER = ["B1", "B2", "M1", "M2", "A1", "A2", "A3"]
LEARNED_ORDER = ["M1", "M2", "A1", "A2", "A3"]
MODEL_NAMES = {
    "B1": "持久性基线",
    "B2": "日周期基线",
    "M1": "TCN",
    "M2": "STGCN",
    "A1": "STGCN + 历史气象",
    "A2": "STGCN + 历史气象 + 预报",
    "A3": "完整模型（仅自环）",
}


def load_inputs():
    required = [
        RESULTS / "summary.csv",
        RESULTS / "metrics.csv",
        RESULTS / "scenarios.csv",
        RESULTS / "cases.csv",
        RESULTS / "coverage.json",
        RESULTS / "horizons.png",
        RESULTS / "ablation.png",
        RESULTS / "cases.png",
        ROOT / "A" / "outputs" / "pm25_data_quality.png",
        ROOT / "D" / "station_graph.png",
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError("缺少生成幻灯片所需的真实结果文件：" + ", ".join(missing))

    summary = pd.read_csv(RESULTS / "summary.csv")
    metrics = pd.read_csv(RESULTS / "metrics.csv", dtype={"seed": str})
    scenarios = pd.read_csv(RESULTS / "scenarios.csv")
    cases = pd.read_csv(RESULTS / "cases.csv", dtype={"station_id": str})
    coverage = json.loads((RESULTS / "coverage.json").read_text(encoding="utf-8"))
    settings = json.loads((ROOT / "E" / "settings.json").read_text(encoding="utf-8-sig"))
    dataset = json.loads((ROOT / "JZH_Air_2014_2018" / "dataset_summary.json").read_text(encoding="utf-8"))

    frozen_runs = []
    for exp in LEARNED_ORDER:
        frozen_runs.extend(json.loads((RESULTS / f"frozen_{exp}.json").read_text(encoding="utf-8")))
    return summary, metrics, scenarios, cases, coverage, settings, dataset, pd.DataFrame(frozen_runs)


def new_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = WHITE
    return slide


def set_run_font(run, size_pt: float, color: RGBColor = INK, bold: bool = False):
    run.font.name = FONT_NAME
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color


def add_textbox(
    slide,
    text: str,
    left: float,
    top: float,
    width: float,
    height: float,
    size_pt: float = 14,
    color: RGBColor = INK,
    bold: bool = False,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        run = p.add_run()
        run.text = line
        set_run_font(run, size_pt, color, bold)
    return box


def add_bullets(
    slide,
    items: list[str],
    left: float,
    top: float,
    width: float,
    height: float,
    size_pt: float = 13.5,
    color: RGBColor = INK,
    space_after: float = 6,
):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = f"•  {item}"
        set_run_font(run, size_pt, color, False)
    return box


def add_card(
    slide,
    title: str,
    lines: list[str],
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor = PALE,
    border_color: RGBColor = BORDER,
    title_color: RGBColor = TEAL,
    body_size: float = 12.5,
):
    rect = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    rect.adjustments[0] = 0.04
    rect.shadow.inherit = False
    rect.fill.solid()
    rect.fill.fore_color.rgb = fill_color
    rect.line.color.rgb = border_color
    rect.line.width = Pt(1)
    tf = rect.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.20)
    tf.margin_right = Inches(0.18)
    tf.margin_top = Inches(0.16)
    tf.margin_bottom = Inches(0.12)

    p0 = tf.paragraphs[0]
    p0.alignment = PP_ALIGN.LEFT
    p0.space_after = Pt(7)
    r0 = p0.add_run()
    r0.text = title
    set_run_font(r0, 14.5, title_color, True)

    for line in lines:
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(5)
        r = p.add_run()
        r.text = f"•  {line}" if len(lines) > 1 else line
        set_run_font(r, body_size, INK, False)
    return rect


def add_banner(
    slide,
    text: str,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor = WARM,
    border_color: RGBColor = WARM_BORDER,
    text_color: RGBColor = RUST,
    size_pt: float = 13.5,
    bold: bool = True,
):
    rect = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    rect.adjustments[0] = 0.08
    rect.shadow.inherit = False
    rect.fill.solid()
    rect.fill.fore_color.rgb = fill_color
    rect.line.color.rgb = border_color
    rect.line.width = Pt(1)
    tf = rect.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.20)
    tf.margin_right = Inches(0.20)
    tf.margin_top = Inches(0.06)
    tf.margin_bottom = Inches(0.06)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = text
    set_run_font(r, size_pt, text_color, bold)
    return rect


def add_header(slide, title: str, page: int, subtitle: str = ""):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.09))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    add_textbox(slide, title, 0.65, 0.28, 10.8, 0.55, size_pt=24, color=NAVY, bold=True)
    add_textbox(slide, f"{page:02d} / 10", 11.75, 0.36, 0.95, 0.4, size_pt=12, color=TEAL, bold=True, align=PP_ALIGN.RIGHT)
    if subtitle:
        add_textbox(slide, subtitle, 0.65, 0.82, 11.8, 0.34, size_pt=12, color=GRAY, bold=False)

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.16 if subtitle else 0.92), Inches(12.03), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()


def add_picture_fit(slide, image_path: Path, left: float, top: float, max_w: float, max_h: float):
    """按原始像素比例居中放入指定矩形，绝不拉伸变形。"""
    with PILImage.open(image_path) as img:
        w_px, h_px = img.size
    ratio = min(max_w / w_px, max_h / h_px)
    draw_w = w_px * ratio
    draw_h = h_px * ratio
    x = left + (max_w - draw_w) / 2.0
    y = top + (max_h - draw_h) / 2.0
    return slide.shapes.add_picture(str(image_path), Inches(x), Inches(y), width=Inches(draw_w), height=Inches(draw_h))


def add_table(slide, rows: list[list[str]], left: float, top: float, width: float, height: float, col_widths: list[float], font_size: float = 11.5):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(left), Inches(top), Inches(width), Inches(height))
    table = shape.table
    for idx, cw in enumerate(col_widths):
        table.columns[idx].width = Inches(cw)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
            elif r_idx % 2 == 0:
                cell.fill.fore_color.rgb = PALE
            else:
                cell.fill.fore_color.rgb = WHITE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx <= 1 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(val)
            set_run_font(run, font_size, WHITE if r_idx == 0 else INK, bold=(r_idx == 0))
    return table


def main():
    summary, metrics, scenarios, cases, coverage, settings, dataset, frozen_runs = load_inputs()
    overall = summary[(summary["city"] == "全区域") & (summary["horizon"] == 0)].set_index("model")
    h_piv = summary[(summary["city"] == "全区域") & (summary["horizon"].isin([1, 3, 6, 12, 24]))].pivot(
        index="model", columns="horizon", values="MAE"
    )
    city_piv = summary[(summary["city"] != "全区域") & (summary["horizon"] == 0)].pivot(
        index="city", columns="model", values="MAE"
    )
    scn = scenarios.copy()
    scn["model"] = scn["model_seed"].str.split("_").str[0]
    scn_piv = scn.groupby(["group", "model"], as_index=False)["MAE"].mean().pivot(index="group", columns="model", values="MAE")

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

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    # ================= Slide 1: 封面 =================
    s1 = new_slide(prs)
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), SLIDE_H)
    accent.fill.solid()
    accent.fill.fore_color.rgb = NAVY
    accent.line.fill.background()

    add_textbox(s1, "融合气象信息的江浙沪\nPM2.5 短期时空预测", 0.85, 1.35, 5.8, 2.0, size_pt=34, color=NAVY, bold=True)
    add_textbox(s1, "未来 1—24 小时监测站级多步预测", 0.85, 3.35, 5.5, 0.55, size_pt=19, color=TEAL, bold=True)
    rule = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(4.08), Inches(2.4), Inches(0.04))
    rule.fill.solid()
    rule.fill.fore_color.rgb = RUST
    rule.line.fill.background()
    add_textbox(
        s1,
        f"《时空数据挖掘》课程项目汇报\n五人组 A、B、C、D、E（答辩前补齐姓名）\n数据范围：2015—2018 年 · {dataset['city_count']} 城市 · 212 个监测站",
        0.85,
        4.45,
        5.8,
        1.5,
        size_pt=14,
        color=GRAY,
    )
    add_picture_fit(s1, ROOT / "D" / "station_graph.png", 6.85, 0.45, 6.1, 6.6)

    # ================= Slide 2: 问题—方法—证据—结论一页概览 =================
    s2 = new_slide(prs)
    add_header(s2, "研究问题、数据范围与核心结论", 2, "一页概览：问题 → 方法 → 证据 → 结论")
    add_banner(
        s2,
        f"核心结论：2018 年测试集 {coverage['common_labels']:,} 个共同目标上，完整模型 A2 整体 MAE {a2.MAE:.2f}（较持久性 {b1.MAE:.2f} 降 {baseline_gain:.1f}%）；历史气象（M2→A1）跨 3 种子稳定改善，3 小时稀疏预报与轻量静态图未超过种子波动。",
        0.65,
        1.32,
        12.03,
        0.78,
        size_pt=13,
    )
    add_card(
        s2,
        "任务定义与输入输出",
        [
            "输入：过去 48h 六种污染物、匹配实测气象及缺失掩码，外加起报前已发布预报",
            "输出：212 站未来连续 24h PM2.5，重点汇报第 1、3、6、12、24 小时",
            "路线：对比 2 个基线、TCN、STGCN 及历史气象/预报/自环三组消融",
        ],
        0.65,
        2.32,
        5.25,
        2.35,
        body_size=12.5,
    )
    add_card(
        s2,
        "原始数据规模",
        [
            f"覆盖江浙沪 {dataset['city_count']} 市；目录含 2014 但实际仅 2015—2018 年",
            f"空气质量 {dataset['data']['airquality']['output_rows']:,} 行；实测气象 {dataset['data']['meteorology']['output_rows']:,} 行",
            f"天气预报 {dataset['data']['weatherforecast']['output_rows']:,} 行；212 站四年 PM2.5 覆盖率中位数 86.9%",
        ],
        0.65,
        4.85,
        5.25,
        2.15,
        body_size=12.5,
    )
    add_picture_fit(s2, ROOT / "A" / "outputs" / "pm25_data_quality.png", 6.12, 2.30, 6.56, 4.30)
    add_textbox(s2, "212 个入模站点覆盖率分布与逐年有效观测总量（万站小时）", 6.12, 6.68, 6.56, 0.35, size_pt=11, color=GRAY, align=PP_ALIGN.CENTER)

    # ================= Slide 3: 数据对齐、防泄漏与异常审计 =================
    s3 = new_slide(prs)
    add_header(s3, "数据对齐、防泄漏边界与异常读数审计", 3)
    add_table(
        s3,
        [
            ["数据表", "空间粒度", "可用时间边界", "覆盖与对齐特征"],
            ["空气质量", "监测站（215→212 站）", "起报时刻 t 及以前 48h", "剔除 3 个无坐标站；缺失保留 NaN + 0/1 掩码"],
            ["实测气象", "区县优先，城市回退", "起报时刻 t 及以前 48h", "104 站用区县、108 站用城市；温/湿/风有效率约 82.3%"],
            ["天气预报", "区县优先，城市回退", "发布时间 time ≤ t", "仅 08/20 时发布，目标时段每 3h 一次；匹配率 30.89%→30.20%"],
            ["PM2.5 标签", "监测站", "未来 t+1 至 t+24", "全部落在同一分区；缺失位置不计损失与测试指标"],
        ],
        0.65,
        1.12,
        12.03,
        2.95,
        [1.75, 2.35, 2.65, 5.28],
        font_size=11.5,
    )
    add_card(
        s3,
        "时间划分与防泄漏规则",
        [
            "2015—2016 训练、2017 验证、2018 测试，不打乱时间顺序",
            "标准化均值与标准差仅在训练期拟合，不碰验证与测试集",
            "精确匹配 time_period_start，不做无依据的 3 小时逐点插值",
        ],
        0.65,
        4.32,
        5.82,
        2.65,
        body_size=12.5,
    )
    add_card(
        s3,
        "数据异常审计（直接影响后文误差解读）",
        [
            "3 个长期零方差卡值站：湖州 262002（2017—2018 恒 151.0）、绍兴 264002（恒 32.0）、泰州 243010（2015—2016 恒 75.0）",
            "单小时极端尖峰：1,023 条 PM2.5 ≥ 300 而 PM10 < 100；2018 年 80 次触及 500.0 上限",
            "主实验保持原始测试口径不人工删样，后续逐一追踪异常站影响",
        ],
        6.82,
        4.32,
        5.86,
        2.65,
        fill_color=WARM,
        border_color=WARM_BORDER,
        title_color=RUST,
        body_size=12.0,
    )

    # ================= Slide 4: 模型适配与实验矩阵 =================
    s4 = new_slide(prs)
    add_header(s4, "模型结构、文献适配与受控消融矩阵", 4)
    add_table(
        s4,
        [
            ["编号", "模型或实验", "历史气象", "已发布预报", "空间图", "实验目的"],
            ["B1", "持久性基线", "否", "否", "无", "48h 内最近有效值延续 24 步"],
            ["B2", "日周期基线", "否", "否", "无", "前 24h 同钟点观测平移"],
            ["M1", "TCN [Bai 2018]", "否", "否", "无", "纯时间复现，逐站共享参数互不串扰"],
            ["M2", "STGCN [Yu 2018]", "否", "否", "k=6 地理图", "时空复现，检验静态邻站图作用"],
            ["A1", "STGCN + 历史气象", "是", "否", "k=6 地理图", "检验历史温/湿/风实测的增量（M2→A1）"],
            ["A2", "完整模型", "是", "是", "k=6 地理图", "再加入未来已发布预报与新鲜度（A1→A2）"],
            ["A3", "空间消融（仅自环）", "是", "是", "单位阵", "剥离跨站传播，单独检验空间图（A3→A2）"],
        ],
        0.65,
        1.10,
        12.03,
        4.10,
        [0.95, 2.55, 1.25, 1.35, 1.55, 4.38],
        font_size=11.5,
    )
    add_banner(
        s4,
        "与原论文的受控适配：TCN 与 STGCN 共用 5 层门控因果膨胀卷积（膨胀率 1–16，感受野 63h，隐藏 12 通道），统一以过去 48h 最近有效 PM2.5 为锚点预测 24 步修正量；STGCN 采用对称 k=6 高斯核行归一化一阶传播（1,642 非自环边）。",
        0.65,
        5.48,
        12.03,
        1.42,
        fill_color=PALE,
        border_color=BORDER,
        text_color=NAVY,
        size_pt=13,
        bold=False,
    )

    # ================= Slide 5: 实验设置与效率 =================
    s5 = new_slide(prs)
    add_header(s5, "统一实验协议、模型规模与训练开销", 5)
    add_table(
        s5,
        [
            ["配置项", "冻结取值"],
            ["历史 / 预测", f"{settings['history']} 小时 / {settings['horizons']} 小时"],
            ["随机种子", "17、29、43（3 种子均值 ± 标准差）"],
            ["轮数 / 批大小", f"{settings['epochs']} 轮 / {settings['batch']}，L1 损失，AdamW"],
            ["起报采样步长", "训练 12h / 验证 23h / 测试逐 1h"],
            ["验证选参方式", "种子 17 对比配对 (lr=0.002, k=3) 与 (0.005, 6)"],
            ["运行环境", "RTX 5080 (16 GB)，PyTorch 2.7.1"],
        ],
        0.65,
        1.15,
        5.85,
        4.35,
        [2.05, 3.80],
        font_size=11.5,
    )
    run_rows = [["编号", "参数量", "冻结配置", "验证 MAE", "耗时(秒)"]]
    for exp in LEARNED_ORDER:
        sub = frozen_runs[frozen_runs["experiment"] == exp]
        k_txt = "—" if exp == "M1" else ("自环" if exp == "A3" else f"k={int(sub['k'].iloc[0])}")
        run_rows.append(
            [
                exp,
                f"{int(sub['parameters'].iloc[0]):,}",
                f"lr={sub['lr'].iloc[0]}, {k_txt}",
                f"{sub['validation_mae'].mean():.3f}",
                f"{sub['seconds'].mean():.2f}",
            ]
        )
    add_textbox(s5, "冻结模型规模与 3 种子平均训练耗时", 6.80, 1.12, 5.88, 0.38, size_pt=13.5, color=TEAL, bold=True)
    add_table(s5, run_rows, 6.80, 1.55, 5.88, 3.35, [0.85, 1.05, 1.68, 1.20, 1.10], font_size=11.5)
    add_card(
        s5,
        "公平性与预算边界",
        [
            "仅用验证集选出 (lr=0.005, k=6)，消融模型沿用 M2 配置，测试集零调参",
            "参数量仅 5.0K—5.5K，单次训练 2.69—4.38 秒；加入预报磁盘读取使耗时增约 47%",
            "受课程算力预算限制，未做全网格调参和长轮次训练，结论限定在当前配置内",
        ],
        0.65,
        5.68,
        12.03,
        1.42,
        fill_color=WARM,
        border_color=WARM_BORDER,
        title_color=RUST,
        body_size=11.5,
    )

    # ================= Slide 6: 整体与分时距主结果 =================
    s6 = new_slide(prs)
    add_header(s6, "2018 测试集主结果与关键预测时距 MAE", 6, f"全区域 25 城 212 站 · 共同有效标签 {coverage['common_labels']:,} 个（原始浓度数值，越低越好）")
    res_rows = [["编号", "模型", "整体 MAE", "整体 RMSE", "1h", "6h", "12h", "24h"]]
    for code in MODEL_ORDER:
        row = overall.loc[code]
        mae_s = f"{row.MAE:.2f}" if pd.isna(row.MAE_sd) else f"{row.MAE:.2f}±{row.MAE_sd:.2f}"
        rmse_s = f"{row.RMSE:.2f}" if pd.isna(row.RMSE_sd) else f"{row.RMSE:.2f}±{row.RMSE_sd:.2f}"
        res_rows.append(
            [
                code,
                MODEL_NAMES[code],
                mae_s,
                rmse_s,
                f"{h_piv.loc[code, 1]:.2f}",
                f"{h_piv.loc[code, 6]:.2f}",
                f"{h_piv.loc[code, 12]:.2f}",
                f"{h_piv.loc[code, 24]:.2f}",
            ]
        )
    add_table(s6, res_rows, 0.65, 1.32, 12.03, 4.15, [0.80, 3.05, 1.75, 1.83, 1.15, 1.15, 1.15, 1.15], font_size=11.5)
    add_banner(
        s6,
        f"整体：A2 MAE {a2.MAE:.2f} 较持久性 {b1.MAE:.2f} 降 {baseline_gain:.1f}%；纯时间 M1 ({m1.MAE:.2f}) 略优于无气象 STGCN M2 ({m2.MAE:.2f})。",
        0.65,
        5.72,
        5.85,
        1.15,
        size_pt=12.5,
    )
    add_banner(
        s6,
        f"分时距：第 1h 持久性最准（{h_piv.loc['B1', 1]:.2f} 对 A2 {h_piv.loc['A2', 1]:.2f}）；第 6—24h 学习模型持续领先，24h 降幅达 {h_piv.loc['B1', 24] - h_piv.loc['A2', 24]:.2f}。",
        6.83,
        5.72,
        5.85,
        1.15,
        fill_color=PALE,
        border_color=BORDER,
        text_color=NAVY,
        size_pt=12.5,
    )

    # ================= Slide 7: 逐时距误差曲线 =================
    s7 = new_slide(prs)
    add_header(s7, "未来 1—24 小时逐时距误差曲线", 7)
    add_picture_fit(s7, RESULTS / "horizons.png", 0.75, 1.12, 11.83, 5.25)
    add_textbox(
        s7,
        "所有曲线均在完全相同的 24,330,653 个共同有效标签上统计：1—3 小时极短步长贴近持久性，4 小时后神经网络显著拉开差距。",
        0.75,
        6.55,
        11.83,
        0.48,
        size_pt=13,
        color=GRAY,
        align=PP_ALIGN.CENTER,
    )

    # ================= Slide 8: 消融与高污染/城市情景 =================
    s8 = new_slide(prs)
    add_header(s8, "受控消融结论、城市异常与高污染短板", 8)
    add_picture_fit(s8, RESULTS / "ablation.png", 0.55, 1.18, 7.35, 5.55)
    add_textbox(s8, "三组受控消融逐时距 MAE 降幅（正值表示改善）", 0.55, 6.72, 7.35, 0.35, size_pt=11.5, color=GRAY, align=PP_ALIGN.CENTER)

    add_card(
        s8,
        "三组消融的严谨区分",
        [
            f"历史气象 (M2→A1) 最稳：MAE 降 {hist_met_gain:.2f}%，RMSE 降 0.601，3 种子与 24 步全部正向改善",
            f"已发布预报 (A1→A2)：MAE 仅降 {fc_gain:.2f}%（0.008），RMSE 在 2/3 种子上升，小于种子波动",
            f"邻站图 (A3→A2)：MAE 仅降 {space_gain:.2f}%，长步长反而弱于仅自环",
        ],
        8.12,
        1.18,
        4.58,
        3.12,
        body_size=12.0,
    )
    add_card(
        s8,
        "高污染短板与湖州卡值站",
        [
            f"训练期 P90（≥100）高污染组：持久性 {scn_piv.loc['训练期P90及以上', 'B1']:.2f} 明显优于 A2 {scn_piv.loc['训练期P90及以上', 'A2']:.2f}",
            f"P90 以下常规浓度：A2 {scn_piv.loc['训练期P90以下', 'A2']:.2f} 比持久性 {scn_piv.loc['训练期P90以下', 'B1']:.2f} 低 15.1%",
            f"24/25 城 A2 胜出，唯独湖州 B1 {city_piv.loc['湖州', 'B1']:.2f} vs A2 {city_piv.loc['湖州', 'A2']:.2f}——源于 262002 站全年恒定 151.0",
        ],
        8.12,
        4.48,
        4.58,
        2.55,
        fill_color=WARM,
        border_color=WARM_BORDER,
        title_color=RUST,
        body_size=11.8,
    )

    # ================= Slide 9: 极端案例剖析与局限 =================
    s9 = new_slide(prs)
    add_header(s9, "典型极端案例剖析与项目局限", 9)
    add_picture_fit(s9, RESULTS / "cases.png", 0.65, 1.08, 12.03, 3.65)
    add_card(
        s9,
        "改善案例 · 苏州 073022",
        [
            "2018-06-12 17:00 单小时突跳至 500（同时 PM10 仅 38，前后为 9 与 22）",
            "B1 延续 500 致 MAE 447.9；A2 借历史与 ±8σ 裁剪回落至 132—189（MAE 95.4）",
        ],
        0.65,
        4.92,
        3.85,
        2.15,
        body_size=11.5,
    )
    add_card(
        s9,
        "失败案例 · 徐州 239005",
        [
            "2018-01-20 20:00 冬季持续重污染，未来 24h 实测维持在 264—339",
            "B1 保持 283（MAE 13.5）；A2 因 L1 均值回归骤降至 145—201（MAE 127.7）",
        ],
        4.74,
        4.92,
        3.85,
        2.15,
        fill_color=WARM,
        border_color=WARM_BORDER,
        title_color=RUST,
        body_size=11.5,
    )
    add_card(
        s9,
        "主要限制",
        [
            "原始数据未标明时区，缺少天气/风向编码字典",
            "3 小时预报仅做精确匹配，近 70% 目标位为空",
            "4 轮轻量训练、未清洗卡值站且锚点受 ±8σ 裁剪",
        ],
        8.83,
        4.92,
        3.85,
        2.15,
        body_size=11.5,
    )

    # ================= Slide 10: 结论、后续与成员分工 =================
    s10 = new_slide(prs)
    add_header(s10, "结论、改进方向与五人分工", 10)
    add_banner(
        s10,
        f"总结：融合模型 A2 在常规情景和中长时距（6—24h）稳定优于简单基线（整体 MAE {a2.MAE:.2f}，降 {baseline_gain:.1f}%）；历史气象是当前最可靠的增益来源，而 3 小时稀疏预报与轻量静态图在有限预算下未显现稳定优势。",
        0.65,
        1.14,
        12.03,
        0.88,
        size_pt=13,
    )
    add_card(
        s10,
        "后续改进方向",
        [
            "在清洗阶段加入零方差卡值检测与 PM2.5/PM10 倒挂标记，并行汇报原始集与质控集指标",
            "采用高污染分级加权或分位数损失并放宽锚点裁剪，缓解重污染过程低估",
            "结合 3 小时预报发布规律设计区间对齐，并探索风向驱动的动态邻接图与充分训练轮次",
        ],
        0.65,
        2.25,
        5.55,
        4.25,
        body_size=12.8,
    )
    add_textbox(s10, "五人分工与对应交付（答辩前补齐姓名）", 6.50, 2.22, 6.18, 0.38, size_pt=14, color=TEAL, bold=True)
    add_table(
        s10,
        [
            ["分工", "主要工作与交付产物"],
            ["成员 A", "空气质量清洗、逐小时张量、缺失与异常审计（A/）"],
            ["成员 B", "区县/城市气象对齐、防泄漏预报匹配与抽查（B/）"],
            ["成员 C", "持久性/日周期基线、TCN 复现与隔离测试（C/）"],
            ["成员 D", "k=6 地理近邻图、STGCN、气象融合与自环消融（D/）"],
            ["成员 E", "统一训练评价、分层/案例分析、复核与交付（E/）"],
        ],
        6.50,
        2.68,
        6.18,
        3.82,
        [1.15, 5.03],
        font_size=11.5,
    )
    add_textbox(
        s10,
        "仓库已通过空缓存克隆复现（4,550 行 summary.csv 逐行一致）；所有代码、权重与复核脚本均可直接复查。",
        0.65,
        6.72,
        12.03,
        0.38,
        size_pt=12,
        color=GRAY,
        align=PP_ALIGN.CENTER,
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT))
    print(f"已生成答辩幻灯片：{OUTPUT}（共 {len(prs.slides)} 页）")


if __name__ == "__main__":
    main()
