"""Web 界面 - 基于 Gradio

启动:
    python -m src.web_ui
    python -m src.web_ui --port 8080 --share
"""

import argparse
import logging
import os
import time
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv

from .transcriber import Transcriber
from .summarizer import MeetingSummarizer

load_dotenv()

logger = logging.getLogger(__name__)
_transcriber: Transcriber | None = None

CUSTOM_CSS = """
.gradio-container { max-width: 96% !important; }
.main-container { display: flex; gap: 16px; }
.left-panel { flex: 1; min-width: 380px; max-width: 480px; }
.right-panel { flex: 2; min-width: 0; }
.transcript-box textarea {
    font-size: 14px !important;
    line-height: 1.6 !important;
    min-height: 400px !important;
}
.control-panel {
    background: var(--background-fill-secondary);
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 12px;
}
.status-box textarea {
    font-size: 14px !important;
    font-weight: 600 !important;
    text-align: center !important;
    color: var(--color-accent) !important;
}
.result-frame {
    border: none !important;
    width: 100% !important;
    min-height: 700px !important;
}
"""

# 将 HTML 渲染所需的 CSS 注入到包装页面中
STYLE_INJECTION = """
<style>
:root {
  --bg: #f6f7fb; --paper: #ffffff; --ink: #172033; --muted: #5c667a;
  --line: #e5e8f0; --brand: #304ffe; --brand-weak: #eef1ff;
  --green: #0f766e; --green-weak: #e8f7f4; --orange: #b45309;
  --orange-weak: #fff4e5; --red: #b42318; --red-weak: #fff0ee;
  --shadow: 0 14px 45px rgba(21,31,56,.08); --radius: 18px;
}
* { box-sizing: border-box; }
body { margin: 0; background: radial-gradient(circle at top left, #eef2ff 0, rgba(238,242,255,0) 34rem), var(--bg); color: var(--ink); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", Arial, sans-serif; line-height: 1.72; }
a { color: var(--brand); text-decoration: none; }
.page { max-width: 1180px; margin: 0 auto; padding: 20px 20px 60px; }
.hero { background: linear-gradient(135deg, #172033 0%, #25324d 62%, #304ffe 100%); color: #fff; border-radius: 28px; padding: 36px 36px; box-shadow: var(--shadow); position: relative; overflow: hidden; }
.hero::after { content: ""; position: absolute; right: -8rem; top: -8rem; width: 22rem; height: 22rem; background: rgba(255,255,255,.12); border-radius: 50%; }
.hero .doc-meta { font-size: 14px; opacity: .78; margin-bottom: 6px; position: relative; z-index: 1; }
.hero h1 { margin: 12px 0 16px; font-size: 32px; line-height: 1.18; letter-spacing: -.02em; position: relative; z-index: 1; }
.hero .subtitle { font-size: 15px; opacity: .85; position: relative; z-index: 1; }
.meta-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-top: 22px; position: relative; z-index: 1; }
.meta { background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.18); border-radius: 14px; padding: 12px 14px; }
.meta span { display: block; font-size: 11px; opacity: .72; }
.meta strong { display: block; margin-top: 3px; font-size: 14px; }
.layout { display: grid; grid-template-columns: 220px 1fr; gap: 20px; margin-top: 22px; align-items: start; }
nav { position: sticky; top: 20px; background: rgba(255,255,255,.88); backdrop-filter: blur(10px); border: 1px solid var(--line); border-radius: var(--radius); padding: 16px; box-shadow: 0 8px 25px rgba(21,31,56,.05); max-height: calc(100vh - 48px); overflow-y: auto; }
nav h3 { margin: 0 0 8px; font-size: 14px; }
nav a { display: block; padding: 6px 6px; border-radius: 8px; color: var(--muted); font-size: 12px; }
nav a:hover { background: var(--brand-weak); color: var(--brand); }
section { background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); padding: 24px; margin-bottom: 18px; box-shadow: 0 8px 28px rgba(21,31,56,.04); }
h2 { margin: 0 0 18px; font-size: 22px; line-height: 1.3; padding-bottom: 8px; border-bottom: 2px solid var(--brand-weak); }
h3 { margin: 18px 0 8px; font-size: 17px; color: #25324d; }
h4 { margin: 10px 0 5px; font-size: 14px; color: var(--muted); }
.lead { color: var(--muted); font-size: 15px; }
.notice { background: var(--orange-weak); border: 1px solid #ffd8a8; color: #743b00; border-radius: 14px; padding: 14px 16px; margin-top: 10px; font-size: 14px; }
.ok { background: var(--green-weak); border: 1px solid #b8e6df; color: #0b4f49; border-radius: 14px; padding: 14px 16px; }
.danger { background: var(--red-weak); border: 1px solid #ffc9c2; color: #7a1f16; border-radius: 14px; padding: 14px 16px; }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
.card { background: #fbfcff; border: 1px solid var(--line); border-radius: 14px; padding: 16px; }
.card h3, .card h4 { margin-top: 0; }
.tag { display: inline-block; border-radius: 999px; padding: 2px 8px; font-size: 11px; background: var(--brand-weak); color: var(--brand); margin-right: 4px; margin-bottom: 3px; }
table { width: 100%; border-collapse: collapse; margin: 12px 0 8px; font-size: 13px; }
th, td { border-bottom: 1px solid var(--line); padding: 8px 8px; vertical-align: top; text-align: left; }
th { color: #313d57; background: #f8f9fd; font-weight: 650; white-space: nowrap; }
tr:last-child td { border-bottom: none; }
ul, ol { padding-left: 1.2rem; }
li { margin: 4px 0; }
.priority { font-weight: 700; border-radius: 999px; padding: 2px 7px; font-size: 11px; white-space: nowrap; }
.p0 { background: var(--red-weak); color: var(--red); }
.p1 { background: var(--orange-weak); color: var(--orange); }
.p2 { background: var(--brand-weak); color: var(--brand); }
pre.code-block { background: #1e293b; color: #e2e8f0; border-radius: 14px; padding: 20px 24px; margin: 14px 0 10px; font-family: "JetBrains Mono", "Fira Code", "Cascadia Code", "Consolas", monospace; font-size: 13px; line-height: 1.65; overflow-x: auto; white-space: pre-wrap; }
@media (max-width: 900px) {
  .layout { grid-template-columns: 1fr; }
  nav { position: static; }
  .meta-grid, .cards { grid-template-columns: 1fr; }
  .hero { padding: 24px 20px; }
  h1 { font-size: 26px; }
}
@media print {
  body { background: #fff; }
  .page { max-width: none; padding: 0; }
  nav { display: none; }
  .layout { display: block; }
  section, .hero { box-shadow: none; break-inside: avoid; }
  a { color: inherit; }
}
</style>
"""


def get_transcriber(device: str = "auto") -> Transcriber:
    global _transcriber
    if _transcriber is None:
        _transcriber = Transcriber(device=device)
    return _transcriber


def process_audio(audio_file, style, model_choice, api_key_input):
    """处理音频：转写 + 分析 + 生成 HTML 报告"""
    if audio_file is None:
        yield "⚠️ 请先上传音频文件", "", ""
        return

    # Step 1: 转写
    yield "🔊 正在语音转文字...", "", ""

    transcriber = get_transcriber()
    result = transcriber.transcribe(audio_file)

    transcript = result["text"]
    transcript_plain = result["text_plain"]
    duration = result["duration_seconds"]

    stats = (
        f"✅ 转写完成  |  📁 {result['file_name']}  |  "
        f"⏱️ {int(duration // 60)}分{int(duration % 60)}秒  |  "
        f"📝 {len(transcript_plain)}字  |  🌐 {result['language']}"
    )

    yield stats, transcript, ""

    # Step 2: 生成分析报告
    if not transcript_plain.strip():
        yield stats, transcript, "⚠️ 转录文本为空"
        return

    effective_key = api_key_input.strip() or os.getenv("DEEPSEEK_API_KEY")
    if not effective_key:
        yield stats, transcript, "⚠️ 请设置 DEEPSEEK_API_KEY"
        return

    yield stats + "  |  📋 正在生成分析报告...", transcript, ""

    try:
        summarizer = MeetingSummarizer(api_key=effective_key, model=model_choice)
    except Exception as e:
        yield stats, transcript, f"❌ API 初始化失败: {e}"
        return

    try:
        html_content = summarizer.analyze_and_render(transcript_plain)
    except Exception as e:
        yield stats, transcript, f"❌ 生成失败: {e}"
        return

    # 嵌入 CSS 到 HTML 中
    full_html = STYLE_INJECTION + html_content

    # 保存
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(result["file_name"]).stem

    transcript_path = output_dir / f"{stem}_transcript_{timestamp}.txt"
    transcript_path.write_text(transcript, encoding="utf-8")

    html_path = output_dir / f"{stem}_report_{timestamp}.html"
    html_path.write_text(full_html, encoding="utf-8")

    save_msg = f"✅ 完成  |  💾 已保存: {html_path.name}"
    yield save_msg, transcript, full_html


def transcribe_only(audio_file):
    """仅转写"""
    if audio_file is None:
        yield "⚠️ 请先上传音频文件", ""
        return

    yield "🔊 正在转写...", ""

    transcriber = get_transcriber()
    result = transcriber.transcribe(audio_file)
    duration = result["duration_seconds"]
    stats = (
        f"✅ 转写完成  |  📁 {result['file_name']}  |  "
        f"⏱️ {int(duration // 60)}分{int(duration % 60)}秒  |  "
        f"📝 {len(result['text_plain'])}字"
    )
    yield stats, result["text"]


def build_ui():
    with gr.Blocks(
        title="Voice - 会议纪要工具",
        css=CUSTOM_CSS,
        theme=gr.themes.Soft(),
    ) as demo:
        gr.Markdown("# 🎙️ Voice - 本地会议纪要工具")

        with gr.Tabs():
            # ---- Tab 1: 完整流程 ----
            with gr.TabItem("📋 转写 + 分析报告"):
                with gr.Row(elem_classes=["control-panel"]):
                    audio_input = gr.Audio(
                        label="上传录音",
                        type="filepath",
                        sources=["upload", "microphone"],
                        scale=3,
                    )
                    with gr.Column(scale=1, min_width=140):
                        model_dropdown = gr.Dropdown(
                            choices=[
                                ("DeepSeek-V4-Pro", "deepseek-v4-pro"),
                                ("DeepSeek-R1", "deepseek-reasoner"),
                            ],
                            value="deepseek-v4-pro",
                            label="模型",
                        )
                    with gr.Column(scale=1, min_width=120):
                        api_key_input = gr.Textbox(
                            label="API Key",
                            type="password",
                            placeholder="留空用 .env",
                        )
                        submit_btn = gr.Button(
                            "🚀 开始处理", variant="primary", size="lg"
                        )

                # 状态行
                status_output = gr.Textbox(
                    label="", lines=1, interactive=False,
                    show_label=False, elem_classes=["status-box"],
                )

                # 转录区（可折叠）
                with gr.Accordion("📝 转录文本", open=False):
                    transcript_output = gr.Textbox(
                        label="",
                        lines=12,
                        interactive=False,
                        elem_classes=["transcript-box"],
                        show_label=False,
                    )

                # HTML 报告
                html_output = gr.HTML(
                    label="",
                    value="<p style='text-align:center;color:#999;padding:60px'>上传录音后，分析报告将在此展示</p>",
                    elem_classes=["result-frame"],
                )

                submit_btn.click(
                    fn=process_audio,
                    inputs=[audio_input, gr.State("standard"), model_dropdown, api_key_input],
                    outputs=[status_output, transcript_output, html_output],
                )

            # ---- Tab 2: 仅转写 ----
            with gr.TabItem("🎤 仅转写"):
                with gr.Row(elem_classes=["control-panel"]):
                    audio_input_2 = gr.Audio(
                        label="上传录音",
                        type="filepath",
                        sources=["upload", "microphone"],
                        scale=3,
                    )
                    with gr.Column(scale=1, min_width=120):
                        transcribe_btn = gr.Button(
                            "🎤 开始转写", variant="primary", size="lg"
                        )

                status_output_2 = gr.Textbox(
                    label="", lines=1, interactive=False,
                    show_label=False, elem_classes=["status-box"],
                )
                transcript_output_2 = gr.Textbox(
                    label="📝 转录文本",
                    lines=25,
                    interactive=False,
                    elem_classes=["transcript-box"],
                )

                transcribe_btn.click(
                    fn=transcribe_only,
                    inputs=[audio_input_2],
                    outputs=[status_output_2, transcript_output_2],
                )

        gr.Markdown("""
        ---
        ### 🔧 说明
        - 语音识别：阿里 SenseVoiceSmall（本地 GPU），中/英/粤/日/韩
        - 分析报告：DeepSeek API → 结构化 JSON → 专业 HTML 排版
        - 支持格式：WAV, MP3, M4A, FLAC, OGG
        """)

    return demo


def main():
    parser = argparse.ArgumentParser(description="Voice Web UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--share", action="store_true")
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()

    print("正在初始化 SenseVoiceSmall 模型...")
    get_transcriber(args.device).load_model()
    print("模型就绪 ✓")

    demo = build_ui()
    demo.launch(server_name=args.host, server_port=args.port, share=args.share)


if __name__ == "__main__":
    main()
