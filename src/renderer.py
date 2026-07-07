"""HTML 渲染引擎 - 将结构化分析 JSON 渲染为专业排版 HTML

对标专业顾问用 AI 撰写的会议纪要质量：
- 13 个章节，中文序号（一～十三）
- 层级化方案设计（6.1-6.6）
- 正式表格（会议信息、业务板块、决策、数据归集、路线图、TODO、风险）
- 数据结构草案（JSON 代码块）
"""

import json
import re
import html as html_mod
from datetime import datetime
from typing import Any

# 中文序号映射
CN_NUMS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二", "十三"]


def cn(n: int) -> str:
    """返回中文序号，0-indexed"""
    return CN_NUMS[n] if n < len(CN_NUMS) else str(n + 1)


def render_html(data: dict) -> str:
    """将分析 JSON 渲染为完整的 HTML 页面"""
    return HTML_TEMPLATE.format(
        title=html_mod.escape(data.get("meeting_title", "会议纪要")),
        hero=render_hero(data),
        nav=render_nav(),
        body=render_body(data),
        generated_time=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )


# ============================================================
# Hero
# ============================================================

def render_hero(data: dict) -> str:
    meta = data.get("meeting_meta", {})
    version = html_mod.escape(data.get("version", "V1.0"))
    gen_note = html_mod.escape(data.get("generation_note", ""))
    if not gen_note:
        gen_note = f"整理版 {version} · 基于会议录音转写稿按语义进行结构化整理 · 原稿存在口语化、同音字和识别误差"

    return f"""<header class="hero">
  <div class="doc-meta">{gen_note}</div>
  <h1>{html_mod.escape(data.get('meeting_title', '会议分析报告'))}</h1>
  <div class="subtitle">{html_mod.escape(data.get('source_note', ''))}</div>
  <div class="meta-grid">
    <div class="meta"><span>会议主题</span><strong>{html_mod.escape(meta.get('topic', '-'))}</strong></div>
    <div class="meta"><span>会议性质</span><strong>{html_mod.escape(meta.get('type', '-'))}</strong></div>
    <div class="meta"><span>核心目标</span><strong>{html_mod.escape(meta.get('core_objective', '-'))}</strong></div>
    <div class="meta"><span>参会角色</span><strong>{html_mod.escape(meta.get('participants', '-'))}</strong></div>
  </div>
</header>"""


# ============================================================
# Navigation
# ============================================================

def render_nav() -> str:
    items = [
        ("#s01", f"{cn(0)}、会议基本信息"),
        ("#s02", f"{cn(1)}、会议摘要"),
        ("#s03", f"{cn(2)}、业务背景与现状梳理"),
        ("#s04", f"{cn(3)}、核心痛点"),
        ("#s05", f"{cn(4)}、关键结论与决策事项"),
        ("#s06", f"{cn(5)}、驾驶舱功能规划"),
        ("#s07", f"{cn(6)}、数据归集与技术落地方案"),
        ("#s08", f"{cn(7)}、实施路径与里程碑建议"),
        ("#s09", f"{cn(8)}、TODO 清单"),
        ("#s10", f"{cn(9)}、风险点与应对建议"),
        ("#s11", f"{cn(10)}、待确认问题"),
        ("#s12", f"{cn(11)}、数据结构（JSON 草案）"),
        ("#s13", f"{cn(12)}、一句话结论"),
    ]
    links = "\n".join(f'    <a href="{href}">{label}</a>' for href, label in items)
    return f"""<nav>
  <h3>📋 目录</h3>
  {links}
</nav>"""


# ============================================================
# Body — 13 sections
# ============================================================

def render_body(data: dict) -> str:
    sections = []
    section_idx = 0  # 0-indexed, maps to cn()

    # ── 一、会议基本信息 ──
    meta = data.get("meeting_meta", {})
    if meta:
        rows = ""
        for label, key in [("会议主题", "topic"), ("会议性质", "type"),
                           ("会议时间", "date"), ("参会角色", "participants"),
                           ("核心目标", "core_objective")]:
            val = html_mod.escape(meta.get(key, "（待确认）"))
            rows += f"""<tr><td style="width:120px"><strong>{label}</strong></td><td>{val}</td></tr>\n"""
        sections.append(f"""<section id="s01">
  <h2>{cn(section_idx)}、会议基本信息</h2>
  <table>{rows}</table>
</section>""")
    section_idx += 1

    # ── 二、会议摘要 ──
    summary = data.get("executive_summary", "")
    if summary:
        sections.append(f"""<section id="s02">
  <h2>{cn(section_idx)}、会议摘要</h2>
  <p class="lead">{html_mod.escape(summary)}</p>
  <div class="ok"><strong>核心目标：</strong>{html_mod.escape(meta.get('core_objective', '-'))}</div>
</section>""")
    section_idx += 1

    # ── 三、业务背景与现状梳理 ──
    bc = data.get("business_context", {})
    if bc:
        parts = []
        # 3.1 集团经营特征
        chars = bc.get("group_characteristics", [])
        if chars:
            lis = "\n".join(f"<li>{html_mod.escape(c)}</li>" for c in chars)
            parts.append(f"<h3>3.1 集团经营特征</h3><ul>{lis}</ul>")

        # overview
        overview = bc.get("overview", "")
        if overview:
            parts.append(f"<p>{html_mod.escape(overview)}</p>")

        # 3.2 主要业务板块
        mods = bc.get("modules", [])
        if mods:
            table_rows = ""
            for m in mods:
                focus = "<br>".join(html_mod.escape(f) for f in m.get("focus_areas", []))
                data_reqs = "<br>".join(html_mod.escape(d) for d in m.get("data_requirements", []))
                table_rows += f"""<tr>
      <td><strong>{html_mod.escape(m.get('name', ''))}</strong></td>
      <td>{html_mod.escape(m.get('current_status', ''))}</td>
      <td>{focus}</td>
      <td>{data_reqs}</td>
    </tr>"""
            parts.append(f"""<h3>3.2 主要业务板块</h3>
  <table>
    <tr><th>业务板块</th><th>现状</th><th>关注重点</th><th>数据需求</th></tr>
    {table_rows}
  </table>""")

        sections.append(f"""<section id="s03">
  <h2>{cn(section_idx)}、业务背景与现状梳理</h2>
  {"".join(parts)}
</section>""")
    section_idx += 1

    # ── 四、核心痛点 ──
    pps = data.get("pain_points", [])
    if pps:
        cards = ""
        for pp in pps:
            cards += f"""<div class="card">
      <span class="tag">痛点 #{pp.get('id', '')}</span>
      <p><strong>{html_mod.escape(pp.get('point', ''))}</strong></p>
      <p style="color:var(--muted);font-size:14px">{html_mod.escape(pp.get('detail', ''))}</p>
    </div>"""
        sections.append(f"""<section id="s04">
  <h2>{cn(section_idx)}、核心痛点</h2>
  <div class="cards">{cards}</div>
</section>""")
    section_idx += 1

    # ── 五、关键结论与决策事项 ──
    kds = data.get("key_decisions", [])
    if kds:
        rows = ""
        for kd in kds:
            rows += f"""<tr>
      <td style="text-align:center;font-weight:700">{kd.get('id', '')}</td>
      <td><strong>{html_mod.escape(kd.get('decision', ''))}</strong></td>
      <td style="color:var(--muted)">{html_mod.escape(kd.get('rationale', ''))}</td>
    </tr>"""
        sections.append(f"""<section id="s05">
  <h2>{cn(section_idx)}、关键结论与决策事项</h2>
  <table>
    <tr><th style="width:40px">#</th><th>结论 / 决策</th><th>说明</th></tr>
    {rows}
  </table>
</section>""")
    section_idx += 1

    # ── 六、驾驶舱功能规划 ──
    sd = data.get("solution_design", {})
    if sd:
        sd_parts = []
        sd_overview = sd.get("overview", "")
        if sd_overview:
            sd_parts.append(f"<p>{html_mod.escape(sd_overview)}</p>")

        sd_mods = sd.get("modules", [])
        for i, sm in enumerate(sd_mods):
            mod_num = f"6.{i + 1}"
            mod_name = html_mod.escape(sm.get("name", ""))
            mod_desc = html_mod.escape(sm.get("description", ""))

            sd_parts.append(f"<h3>{mod_num} {mod_name}</h3>")
            if mod_desc:
                sd_parts.append(f"<p style='color:var(--muted);font-size:15px'>{mod_desc}</p>")

            # Features
            feats = sm.get("features", [])
            if feats:
                feat_lis = "\n".join(f"<li>{html_mod.escape(f)}</li>" for f in feats)
                sd_parts.append(f"<h4>功能点</h4><ul>{feat_lis}</ul>")

            # Data points as tags
            pts = sm.get("data_points", [])
            if pts:
                tags = " ".join(f'<span class="tag">{html_mod.escape(p)}</span>' for p in pts)
                sd_parts.append(f"<p>{tags}</p>")

            # Sub-sections table (for supply chain / process modules)
            subs = sm.get("sub_sections", [])
            if subs:
                sub_rows = ""
                for sub in subs:
                    sub_rows += f"""<tr>
      <td><strong>{html_mod.escape(sub.get('stage', ''))}</strong></td>
      <td>{html_mod.escape(sub.get('data_needed', ''))}</td>
      <td>{html_mod.escape(sub.get('management_value', ''))}</td>
    </tr>"""
                sd_parts.append(f"""<table>
    <tr><th>环节</th><th>需要记录的数据</th><th>管理价值</th></tr>
    {sub_rows}
  </table>""")

        sections.append(f"""<section id="s06">
  <h2>{cn(section_idx)}、驾驶舱功能规划</h2>
  {"".join(sd_parts)}
</section>""")
    section_idx += 1

    # ── 七、数据归集与技术落地方案 ──
    dip = data.get("data_integration_plan", [])
    if dip:
        rows = ""
        for d in dip:
            pri = d.get("priority", "").lower()
            cls = "p0" if pri in ("高", "high") else ("p1" if pri in ("中高", "中", "medium") else "p2")
            rows += f"""<tr>
      <td><strong>{html_mod.escape(d.get('source', ''))}</strong></td>
      <td style="color:var(--muted);font-size:14px">{html_mod.escape(d.get('current_issues', ''))}</td>
      <td>{html_mod.escape(d.get('proposed_approach', ''))}</td>
      <td><span class="priority {cls}">{html_mod.escape(d.get('priority', ''))}</span></td>
    </tr>"""
        sections.append(f"""<section id="s07">
  <h2>{cn(section_idx)}、数据归集与技术落地方案</h2>
  <table>
    <tr><th>数据来源</th><th>当前问题</th><th>建议归集方式</th><th>优先级</th></tr>
    {rows}
  </table>
</section>""")
    section_idx += 1

    # ── 八、实施路径与里程碑建议 ──
    rm = data.get("implementation_roadmap", [])
    if rm:
        rows = ""
        for r in rm:
            phase = r.get("phase", "")
            phase_label = f"阶段{phase}：{r.get('name', '')}" if phase != "" else r.get("name", "")
            rows += f"""<tr>
      <td><strong>{html_mod.escape(phase_label)}</strong></td>
      <td>{html_mod.escape(r.get('goal', ''))}</td>
      <td style="font-size:13px">{html_mod.escape(r.get('actions', ''))}</td>
      <td style="font-size:13px">{html_mod.escape(r.get('deliverables', ''))}</td>
      <td><span class="tag">{html_mod.escape(r.get('timeline', ''))}</span></td>
    </tr>"""
        sections.append(f"""<section id="s08">
  <h2>{cn(section_idx)}、实施路径与里程碑建议</h2>
  <table>
    <tr><th>阶段</th><th>目标</th><th>主要动作</th><th>交付物</th><th>建议周期</th></tr>
    {rows}
  </table>
</section>""")
    section_idx += 1

    # ── 九、TODO 清单 ──
    ais = data.get("action_items", [])
    if ais:
        rows = ""
        for a in ais:
            pri = a.get("priority", "").lower()
            cls = "p0" if pri in ("高", "high") else ("p1" if pri in ("中高", "中", "medium") else "p2")
            status = a.get("status", "待启动")
            rows += f"""<tr>
      <td style="text-align:center">{a.get('id', '')}</td>
      <td>{html_mod.escape(a.get('task', ''))}</td>
      <td>{html_mod.escape(a.get('owner', ''))}</td>
      <td style="font-size:13px">{html_mod.escape(a.get('deliverable', ''))}</td>
      <td><span class="priority {cls}">{html_mod.escape(a.get('priority', ''))}</span></td>
      <td><span class="tag">{html_mod.escape(status)}</span></td>
    </tr>"""
        sections.append(f"""<section id="s09">
  <h2>{cn(section_idx)}、TODO 清单</h2>
  <table>
    <tr><th style="width:30px">#</th><th>任务</th><th>责任方</th><th>交付物</th><th>优先级</th><th>状态</th></tr>
    {rows}
  </table>
</section>""")
    section_idx += 1

    # ── 十、风险点与应对建议 ──
    risks = data.get("risk_analysis", [])
    if risks:
        rows = ""
        for r in risks:
            rows += f"""<tr>
      <td><strong>{html_mod.escape(r.get('risk', ''))}</strong></td>
      <td style="font-size:13px;color:var(--muted)">{html_mod.escape(r.get('manifestation', ''))}</td>
      <td style="font-size:13px">{html_mod.escape(r.get('mitigation', ''))}</td>
    </tr>"""
        sections.append(f"""<section id="s10">
  <h2>{cn(section_idx)}、风险点与应对建议</h2>
  <table>
    <tr><th>风险</th><th>表现</th><th>应对建议</th></tr>
    {rows}
  </table>
</section>""")
    section_idx += 1

    # ── 十一、待确认问题 ──
    oqs = data.get("open_questions", [])
    if oqs:
        qs = "".join(f"<li>{html_mod.escape(q)}</li>" for q in oqs)
        sections.append(f"""<section id="s11">
  <h2>{cn(section_idx)}、待确认问题</h2>
  <ol>{qs}</ol>
</section>""")
    section_idx += 1

    # ── 十二、数据结构（JSON 草案） ──
    jdd = data.get("json_data_draft", {})
    if jdd:
        json_str = json.dumps(jdd, ensure_ascii=False, indent=2)
        json_escaped = html_mod.escape(json_str)
        sections.append(f"""<section id="s12">
  <h2>{cn(section_idx)}、可用于系统的数据结构（JSON 草案）</h2>
  <pre class="code-block">{json_escaped}</pre>
</section>""")
    section_idx += 1

    # ── 十三、一句话结论 ──
    ol = data.get("one_liner", "")
    if ol:
        sections.append(f"""<section id="s13">
  <h2>{cn(section_idx)}、一句话结论</h2>
  <div class="ok"><strong>{html_mod.escape(ol)}</strong></div>
</section>""")
    section_idx += 1

    return "\n".join(sections)


# ============================================================
# HTML 模板
# ============================================================

HTML_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>{title}</title>
  <style>
    :root {{
      --bg: #f6f7fb;
      --paper: #ffffff;
      --ink: #172033;
      --muted: #5c667a;
      --line: #e5e8f0;
      --brand: #304ffe;
      --brand-weak: #eef1ff;
      --green: #0f766e;
      --green-weak: #e8f7f4;
      --orange: #b45309;
      --orange-weak: #fff4e5;
      --red: #b42318;
      --red-weak: #fff0ee;
      --shadow: 0 14px 45px rgba(21,31,56,.08);
      --radius: 18px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: radial-gradient(circle at top left, #eef2ff 0, rgba(238,242,255,0) 34rem), var(--bg);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", Arial, sans-serif;
      line-height: 1.72;
    }}
    a {{ color: var(--brand); text-decoration: none; }}
    .page {{ max-width: 1180px; margin: 0 auto; padding: 42px 28px 80px; }}

    /* ── Hero ── */
    .hero {{
      background: linear-gradient(135deg, #172033 0%, #25324d 62%, #304ffe 100%);
      color: #fff;
      border-radius: 28px;
      padding: 44px 46px;
      box-shadow: var(--shadow);
      position: relative;
      overflow: hidden;
    }}
    .hero::after {{
      content: "";
      position: absolute;
      right: -8rem; top: -8rem;
      width: 22rem; height: 22rem;
      background: rgba(255,255,255,.12);
      border-radius: 50%;
    }}
    .hero .doc-meta {{
      font-size: 14px; opacity: .78; margin-bottom: 6px; position: relative; z-index: 1;
    }}
    .hero h1 {{
      margin: 12px 0 16px; font-size: 36px; line-height: 1.18;
      letter-spacing: -.02em; position: relative; z-index: 1;
    }}
    .hero .subtitle {{
      font-size: 15px; opacity: .85; position: relative; z-index: 1;
    }}
    .meta-grid {{
      display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px;
      margin-top: 28px; position: relative; z-index: 1;
    }}
    .meta {{
      background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.18);
      border-radius: 16px; padding: 14px 16px;
    }}
    .meta span {{ display: block; font-size: 12px; opacity: .72; }}
    .meta strong {{ display: block; margin-top: 4px; font-size: 15px; }}

    /* ── Layout ── */
    .layout {{ display: grid; grid-template-columns: 230px 1fr; gap: 24px; margin-top: 28px; align-items: start; }}
    nav {{
      position: sticky; top: 24px;
      background: rgba(255,255,255,.88); backdrop-filter: blur(10px);
      border: 1px solid var(--line); border-radius: var(--radius);
      padding: 18px; box-shadow: 0 8px 30px rgba(21,31,56,.05);
      max-height: calc(100vh - 48px); overflow-y: auto;
    }}
    nav h3 {{ margin: 0 0 10px; font-size: 15px; }}
    nav a {{
      display: block; padding: 7px 8px; border-radius: 10px;
      color: var(--muted); font-size: 13px;
    }}
    nav a:hover {{ background: var(--brand-weak); color: var(--brand); }}

    /* ── Sections ── */
    section {{
      background: var(--paper); border: 1px solid var(--line);
      border-radius: var(--radius); padding: 28px; margin-bottom: 22px;
      box-shadow: 0 10px 35px rgba(21,31,56,.045);
    }}
    h2 {{
      margin: 0 0 18px; font-size: 24px; line-height: 1.3;
      padding-bottom: 8px; border-bottom: 2px solid var(--brand-weak);
    }}
    h3 {{ margin: 20px 0 10px; font-size: 18px; color: #25324d; }}
    h4 {{ margin: 12px 0 6px; font-size: 15px; color: var(--muted); }}

    /* ── Utilities ── */
    .lead {{ color: var(--muted); font-size: 16px; margin-top: -6px; }}
    .notice {{
      background: var(--orange-weak); border: 1px solid #ffd8a8; color: #743b00;
      border-radius: 16px; padding: 16px 18px; margin-top: 12px; font-size: 14px;
    }}
    .ok {{
      background: var(--green-weak); border: 1px solid #b8e6df; color: #0b4f49;
      border-radius: 16px; padding: 16px 18px;
    }}
    .danger {{
      background: var(--red-weak); border: 1px solid #ffc9c2; color: #7a1f16;
      border-radius: 16px; padding: 16px 18px;
    }}

    /* ── Cards ── */
    .cards {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }}
    .card {{
      background: #fbfcff; border: 1px solid var(--line);
      border-radius: 16px; padding: 18px;
    }}
    .card h3, .card h4 {{ margin-top: 0; }}
    .tag {{
      display: inline-block; border-radius: 999px; padding: 3px 10px;
      font-size: 12px; background: var(--brand-weak); color: var(--brand);
      margin-right: 6px; margin-bottom: 4px;
    }}

    /* ── Tables ── */
    table {{ width: 100%; border-collapse: collapse; margin: 14px 0 10px; font-size: 14px; }}
    th, td {{
      border-bottom: 1px solid var(--line); padding: 10px 10px;
      vertical-align: top; text-align: left;
    }}
    th {{ color: #313d57; background: #f8f9fd; font-weight: 650; white-space: nowrap; }}
    tr:last-child td {{ border-bottom: none; }}

    /* ── Priority badges ── */
    .priority {{
      font-weight: 700; border-radius: 999px; padding: 2px 8px;
      font-size: 11px; white-space: nowrap;
    }}
    .p0 {{ background: var(--red-weak); color: var(--red); }}
    .p1 {{ background: var(--orange-weak); color: var(--orange); }}
    .p2 {{ background: var(--brand-weak); color: var(--brand); }}

    /* ── Lists ── */
    ul, ol {{ padding-left: 1.25rem; }}
    li {{ margin: 5px 0; }}

    /* ── Code block ── */
    pre.code-block {{
      background: #1e293b; color: #e2e8f0; border-radius: 14px;
      padding: 20px 24px; margin: 14px 0 10px;
      font-family: "JetBrains Mono", "Fira Code", "Cascadia Code", "Consolas", monospace;
      font-size: 13px; line-height: 1.65; overflow-x: auto; white-space: pre-wrap;
    }}

    /* ── Footer ── */
    .footer {{ color: var(--muted); text-align: center; font-size: 13px; margin-top: 28px; }}

    @media (max-width: 960px) {{
      .layout {{ grid-template-columns: 1fr; }}
      nav {{ position: static; }}
      .meta-grid, .cards {{ grid-template-columns: 1fr; }}
      .hero {{ padding: 28px 22px; }}
      h1 {{ font-size: 28px; }}
    }}
    @media print {{
      body {{ background: #fff; }}
      .page {{ max-width: none; padding: 0; }}
      nav {{ display: none; }}
      .layout {{ display: block; }}
      section, .hero {{ box-shadow: none; break-inside: avoid; }}
      a {{ color: inherit; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    {hero}
    <div class="layout">
      {nav}
      <main>
        {body}
      </main>
    </div>
    <div class="footer">
      由 Voice 会议纪要工具生成 · {generated_time}<br>
      基于 SenseVoiceSmall 语音识别 + DeepSeek 分析
    </div>
  </div>
</body>
</html>"""


def render_html_preview(data: dict) -> str:
    """渲染紧凑版 HTML，适合在 Web UI 中 inline 展示（不含完整页面结构）"""
    hero = render_hero(data)
    nav = render_nav()
    body = render_body(data)
    return f"""<div class="page">
  {hero}
  <div class="layout">
    {nav}
    <main>{body}</main>
  </div>
</div>"""
