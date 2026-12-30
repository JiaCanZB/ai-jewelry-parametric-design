"""Produce a self-contained comparison of fixed synthetic studies."""
from pathlib import Path
import math

from contract import plan
from workflow import build, compare, read

BASE = Path(__file__).resolve().parent
COLORS = {"blue": "#2862bd", "green": "#008668", "clear": "#b6d1d7", "red": "#c43959"}
LABELS = dict(stone="主石", seat="镶口", gallery="底托", prongs="爪位", accents="配石布局",
              post_back="耳针与耳堵", assembly="装配", geometry_qa="几何复检", display_mesh="展示网格",
              engineering_candidate="工程候选", stone_shader="主石材质",
              accent_shader="配石材质", metal_shader="金属表面", look="外观合成")
TITLES = dict(drawing="结构线稿", setting="入座过程", macro="局部细节", hero="成品展示")
STUDIES = [
    ("换主石", "改用方形主石，保留颜色。检查镶口、底托和外围配石能否一起更新。",
     {"template": "square-four", "length": 6}, {}),
    ("圆形方案", "圆形按等轴校验。对照主石周围的轮廓、配石分布与四个固定点。",
     {"template": "round-four", "length": 6}, {}),
    ("调夹层", "只改夹层高度与侧面倾角。主石与镶口保持原样，复核支撑和爪位。",
     {"gap_mm": 2.5, "tilt_deg": -15}, {}),
    ("改排布", "将连续围镶改为间隔排布。重算配石与装配，复检间距和接触区域。",
     {"accent_pattern": "spaced"}, {}),
    ("换配石色", "只替换配石的模拟颜色。线稿、结构与工程检查可复用。",
     {"accent_color": "red"}, {}),
    ("成对展示", "同一模型在收尾镜头中展示两次。实际成对制作需要两份独立测量记录。",
     {"layout": "pair"}, {}),
    ("改微距机位", "将微距镜头从细节视角改到侧面。设计版本不变，分镜批次变化，需再审。",
     {}, {"macro": {"camera": "profile", "frames": 48}}),
]


def outline(d, margin=0):
    a, b = d["width"] * 7 + margin, d["length"] * 7 + margin
    if d["template"] in ("oval-four", "round-four"):
        return [(a * math.cos(i * math.pi / 12), b * math.sin(i * math.pi / 12))
                for i in range(24)]
    c = (0.32 if d["template"] == "step-four" else 0.06) * min(a, b)
    return [(-a+c, -b), (a-c, -b), (a, -b+c), (a, b-c),
            (a-c, b), (-a+c, b), (-a, b-c), (-a, -b+c)]


def poly(points, fill, stroke="#b1c9da"):
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}"/>'


def diagram(d):
    # Diagram coordinates only. No CAD dimensions, clearances or shop defaults.
    points = outline(d)
    lines = [poly(outline(d, m), "none", "#8da7b4") for m in (22, 7)]
    ring = outline(d, 14)
    for j, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if d["accent_pattern"] == "spaced" and j % 2:
            continue
        if math.dist(a, b) < 10:
            continue
        n = max(1, round(math.dist(a, b) / 15))
        if d["accent_pattern"] == "spaced":
            n = max(1, n // 2)
        for i in range(n):
            x, y = (u + (v-u)*(i+.5)/n for u, v in zip(a, b))
            lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.6" fill="{COLORS[d["accent_color"]]}" stroke="#c9dfe8"/>')
    lines.append(poly(points, COLORS[d["color"]]))
    for i, (a, b) in enumerate(zip(points, points[1:] + points[:1])):
        lines.append(poly([a, b, (0, 0)], "#ffffff31" if i % 2 else "#0b234946", "#d8fff666"))
    lines.append(poly([(x*.62, y*.63) for x, y in points], "#ffffff1d"))
    pin = 4.8 if d["template"] in ("oval-four", "round-four") else 6
    for x in (-1, 1):
        for y in (-1, 1):
            lines.append(f'<circle cx="{x*d["width"]*pin}" cy="{y*d["length"]*pin}" r="4.5" fill="#e7dfbf"/>')
    gem = "".join(lines)
    face = f'<g transform="translate(114 108)">{gem}</g>'
    if d["layout"] == "pair":
        face = "".join(f'<g transform="translate({x} 108) scale(.65)">{gem}</g>' for x in (61, 166))
    h = 20 + d["gap_mm"] * 13
    edge = 54 - math.tan(math.radians(d["tilt_deg"])) * h
    return f"""<svg viewBox="0 0 420 246" role="img" aria-label="正面和侧面示意">
    <path d="M15 108H405 M114 12V202 M320 12V202" stroke="#3c5462" stroke-dasharray="3 5"/>
    {face}<g transform="translate(320 84)" stroke="#c5d6dc" fill="none" stroke-width="2">
    <path d="M-54 0H54L{edge} {h}H{-edge}Z M-28 0L-24 {h} M28 0L24 {h} M0 {h}V112"/>
    <path d="M-43 0L-33 -16H33L43 0L0 25Z" fill="{COLORS[d['color']]}"/>
    <path d="M-16 96H16 M-9 101H9" stroke-width="4"/></g>
    <g fill="#c3d3d7" font-size="12" text-anchor="middle">
    <text x="114" y="230">正面 · {d['width']:g} × {d['length']:g} mm</text>
    <text x="320" y="230">夹层 {d['gap_mm']:g} mm · {d['tilt_deg']:g}°</text></g></svg>"""


def render():
    base = dict(read(BASE / "examples/stud.json"), layout="single")
    board = read(BASE / "examples/board.json")
    original = build(base, board)
    tabs, panels = [], []
    for i, (title, note, patch, camera) in enumerate(STUDIES):
        d = plan({**base, **patch})["input"]
        after = build(d, {**board, **camera})
        delta = compare(original, after)
        changed = " · ".join(LABELS[k] for k in delta["recompute"]) or "无部件或材质变化"
        shots = "".join(f'<li class="{"hot" if k in delta["rerender"] else ""}">'
                        f'<small>{s["start"]:03d}–{s["end"]:03d} f</small>{TITLES[k]}'
                        f'<small>{"重算" if k in delta["rerender"] else "可复用"}</small></li>'
                        for k, s in after["shots"].items())
        tabs.append(f'<button aria-pressed="{str(i==0).lower()}">{title}</button>')
        panels.append(f"""<section {'' if i==0 else 'hidden'}>
        <p>{note}</p><div class="pair"><article>原方案 · {original['revision'][:9]}{diagram(base)}</article>
        <article>改后 · {after['revision'][:9]}{diagram(d)}</article></div>
        <h2>需要重新计算</h2><div>{changed}</div>
        <h2>镜头计划 · 24 fps · 10 秒</h2><ol>{shots}</ol>
        <footer>批次 {after['run'][:10]}　｜　须重新审核分镜、材质、运动和静帧</footer></section>""")
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>耳钉改款对照 · 合成演练</title><style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1040px;padding:4vh 5%;font:16px/1.7 system-ui;
background:#f4f4ef;color:#17353b}h1{font:600 34px/1.3 serif;margin:4px 0 18px}
h2{font-size:14px;margin:20px 0 4px;color:#51666a}nav,.pair,ol{display:flex;gap:10px;flex-wrap:wrap}
button{font:inherit;background:transparent;padding:6px 12px;border:1px solid #aababa;border-radius:6px;
color:inherit;cursor:pointer}button[aria-pressed=true]{background:#126258;color:white}
article{background:#102532;padding:13px 16px;color:#c4d5dc;flex:1 1 300px;border-radius:10px;
font:13px monospace}svg{display:block;width:100%}ol{padding:0;margin:8px 0 20px}
li{list-style:none;flex:1 1 125px;border-top:3px solid #bccac8;padding:7px;background:#fff}
.hot{border-color:#b36124;background:#ffedda;color:#874214}small{display:block;font-size:12px}
footer,header{font-size:13px;color:#52696c}p{margin:16px 0}
</style><header>设计演练　/　合成数据　/　非等比例示意，不能用于制造</header>
<h1>耳钉改款对照</h1><nav>""" + "".join(tabs) + "</nav>" + "".join(panels) + """
<script>
const tabs=document.querySelectorAll('button'),panels=document.querySelectorAll('section');
tabs.forEach((tab,i)=>tab.onclick=()=>{tabs.forEach((t,j)=>t.setAttribute('aria-pressed',String(i===j)));
panels.forEach((p,j)=>p.hidden=i!==j)});
</script></html>"""


if __name__ == "__main__":
    print(render())
