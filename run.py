#!/usr/bin/env python3
"""Voice - 会议纪要工具 入口脚本

用法:
    python run.py -i meeting.mp3                 # CLI 模式
    python run.py --web                           # Web 界面模式
"""

import sys
from pathlib import Path

# 确保 src 在 path 中
sys.path.insert(0, str(Path(__file__).parent))

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Voice - 会议纪要工具")
    parser.add_argument("--web", action="store_true", help="启动 Web 界面")
    parser.add_argument("--cli-args", nargs="*", help="传递给 CLI 的额外参数")

    args, unknown = parser.parse_known_args()

    if args.web:
        from src.web_ui import main as web_main
        web_main()
    else:
        from src.cli import main as cli_main
        cli_main()
