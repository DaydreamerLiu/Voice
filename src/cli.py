"""命令行接口

用法:
    # 基本用法：转写 + 生成纪要
    python -m src.cli -i meeting.mp3

    # 指定输出目录和纪要风格
    python -m src.cli -i meeting.mp3 -o ./output --style detailed

    # 仅转写，不生成纪要
    python -m src.cli -i meeting.mp3 --transcribe-only

    # 使用 DeepSeek Reasoner 模型
    python -m src.cli -i meeting.mp3 --model deepseek-reasoner

    # 输出 JSON（不渲染 HTML）
    python -m src.cli -i meeting.mp3 --json
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from .transcriber import Transcriber, get_audio_info
from .summarizer import MeetingSummarizer, save_html

load_dotenv()

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False):
    """配置日志"""
    level = logging.DEBUG if verbose else logging.INFO
    fmt = "%(asctime)s [%(levelname)s] %(message)s"
    logging.basicConfig(level=level, format=fmt, datefmt="%H:%M:%S")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="voice",
        description="本地会议纪要工具 - 语音转文字 + 智能纪要生成",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  voice -i meeting.mp3                      # 基本用法
  voice -i meeting.mp3 --style detailed     # 正式详细纪要
  voice -i meeting.mp3 --transcribe-only    # 仅转写
  voice -i meeting.mp3 --model deepseek-reasoner  # 使用 R1 模型

环境变量:
  DEEPSEEK_API_KEY    DeepSeek API Key (必需)
        """,
    )

    parser.add_argument(
        "-i", "--input",
        required=True,
        type=Path,
        help="输入音频文件路径",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("./output"),
        help="输出目录 (默认: ./output)",
    )
    parser.add_argument(
        "--style",
        choices=["standard", "brief", "detailed"],
        default="standard",
        help="会议纪要风格 (默认: standard)",
    )
    parser.add_argument(
        "--model",
        default="deepseek-v4-pro",
        help="DeepSeek 模型 (默认: deepseek-v4-pro)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="输出原始 JSON 而非 HTML 报告",
    )
    parser.add_argument(
        "--language",
        default="auto",
        choices=["auto", "zh", "en", "yue", "ja", "ko"],
        help="音频语言 (默认: auto 自动检测)",
    )
    parser.add_argument(
        "--device",
        default="auto",
        choices=["auto", "cpu", "cuda:0"],
        help="推理设备 (默认: auto)",
    )
    parser.add_argument(
        "--no-itn",
        action="store_true",
        help="禁用逆文本正则化（数字/日期不自动格式化）",
    )
    parser.add_argument(
        "--transcribe-only",
        action="store_true",
        help="仅转写，不生成会议纪要",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="DeepSeek API Key（也可通过环境变量 DEEPSEEK_API_KEY 设置）",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="显示详细日志",
    )

    return parser


def run_transcribe(args: argparse.Namespace) -> dict:
    """执行语音转写"""
    print("\n" + "=" * 60)
    print("  🎤 语音转文字 - SenseVoiceSmall")
    print("=" * 60)

    # 音频信息
    try:
        audio_info = get_audio_info(args.input)
        print(f"\n📁 文件: {args.input.name}")
        print(f"⏱️  时长: {audio_info['duration_seconds']:.1f} 秒")
        print(f"🎵 采样率: {audio_info['sample_rate']} Hz")
    except Exception as e:
        logger.warning(f"无法获取音频信息: {e}")

    # 加载模型并转写
    transcriber = Transcriber(
        device=args.device,
        language=args.language,
        use_itn=not args.no_itn,
    )

    result = transcriber.transcribe(args.input)
    return result


def save_transcript(result: dict, output_dir: Path) -> Path:
    """保存转写结果"""
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    stem = Path(result["file_name"]).stem

    # 保存完整转录（带时间戳）
    transcript_path = output_dir / f"{stem}_transcript_{timestamp}.txt"
    transcript_path.write_text(result["text"], encoding="utf-8")

    # 保存纯文本版本（无时间戳）
    plain_path = output_dir / f"{stem}_transcript_plain_{timestamp}.txt"
    plain_path.write_text(result["text_plain"], encoding="utf-8")

    logger.info(f"转录文本已保存: {transcript_path}")
    return transcript_path


def main():
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(args.verbose)

    # 验证输入文件
    if not args.input.exists():
        print(f"❌ 文件不存在: {args.input}")
        sys.exit(1)

    # ---- Step 1: 语音转写 ----
    try:
        result = run_transcribe(args)
    except Exception as e:
        logger.error(f"转写失败: {e}")
        sys.exit(1)

    print(f"\n📝 转录文本 ({len(result['text_plain'])} 字符):")
    print("-" * 40)
    # 显示前 500 字符预览
    preview = result["text_plain"][:500]
    print(preview + ("..." if len(result["text_plain"]) > 500 else ""))
    print("-" * 40)

    # 保存转录文本
    transcript_path = save_transcript(result, args.output)

    if args.transcribe_only:
        print(f"\n✅ 转写完成！结果保存在: {transcript_path}")
        return

    # ---- Step 2: 生成分析报告 ----
    print("\n" + "=" * 60)
    print("  📋 生成分析报告 - DeepSeek")
    print("=" * 60)

    try:
        summarizer = MeetingSummarizer(
            api_key=args.api_key,
            model=args.model,
        )

        if args.json:
            data = summarizer.analyze(result["text_plain"])
            output_content = json.dumps(data, ensure_ascii=False, indent=2)
            ext = "json"
        else:
            output_content = summarizer.analyze_and_render(result["text_plain"])
            ext = "html"

    except ValueError as e:
        print(f"\n❌ {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"分析报告生成失败: {e}")
        print(f"\n⚠️  生成失败，但转录文本已保存: {transcript_path}")
        sys.exit(1)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    stem = Path(result["file_name"]).stem
    output_path = args.output / f"{stem}_report_{timestamp}.{ext}"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output_content, encoding="utf-8")

    if not args.json:
        print(f"\n📋 分析报告已生成，浏览器打开查看:")
        print(f"   file://{output_path.absolute()}")

    print(f"\n{'=' * 60}")
    print(f"✅ 全部完成！")
    print(f"   转录文本: {transcript_path}")
    print(f"   分析报告: {output_path}")
    print(f"{'=' * 60}\n")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    main()
