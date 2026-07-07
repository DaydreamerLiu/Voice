"""会议纪要生成模块 - 基于 DeepSeek API

输出结构化 JSON → 渲染为专业 HTML
"""

import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from .prompts import ANALYSIS_SYSTEM, ANALYSIS_USER_TEMPLATE
from .renderer import render_html

load_dotenv()

logger = logging.getLogger(__name__)

DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-pro"


class MeetingSummarizer:
    """会议分析引擎 - DeepSeek + HTML 渲染"""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        base_url: str = DEEPSEEK_BASE_URL,
        max_tokens: int = 16384,
        temperature: float = 0.3,
    ):
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY")
        if not self.api_key:
            raise ValueError(
                "请设置 DEEPSEEK_API_KEY 环境变量，或传入 api_key 参数\n"
                "获取: https://platform.deepseek.com/api_keys"
            )

        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.client = OpenAI(api_key=self.api_key, base_url=base_url)
        logger.info(f"DeepSeek 客户端就绪: model={model}")

    def analyze(self, transcript: str) -> dict:
        """将转录文本分析为结构化 JSON

        Returns:
            完整的分析 JSON dict（13 个板块）
        """
        if not transcript.strip():
            raise ValueError("转录文本为空")

        user_message = ANALYSIS_USER_TEMPLATE.replace(
            "__TRANSCRIPT_PLACEHOLDER__", transcript
        )

        max_input = 30000
        if len(user_message) > max_input:
            logger.warning(f"转录文本过长，截取前 {max_input} 字符")
            user_message = ANALYSIS_USER_TEMPLATE.replace(
                "__TRANSCRIPT_PLACEHOLDER__", transcript[:max_input // 2]
            )

        logger.info("正在生成分析报告 (JSON 模式)...")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": ANALYSIS_SYSTEM},
                {"role": "user", "content": user_message},
            ],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        usage = response.usage
        logger.info(
            f"分析完成 ✓ "
            f"(input: {usage.prompt_tokens}, output: {usage.completion_tokens})"
        )

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            # 尝试从 markdown 代码块中提取 JSON
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0]
            elif "```" in raw:
                raw = raw.split("```")[1].split("```")[0]
            data = json.loads(raw)

        return data

    def analyze_and_render(self, transcript: str) -> str:
        """分析并渲染为完整 HTML 页面"""
        data = self.analyze(transcript)
        return render_html(data)

    def analyze_and_render_preview(self, transcript: str) -> str:
        """分析并渲染为紧凑 HTML（Web UI inline 展示）"""
        from .renderer import render_html_preview
        data = self.analyze(transcript)
        return render_html_preview(data)


def save_html(html: str, output_path: str | Path) -> Path:
    """保存 HTML 文件"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    logger.info(f"HTML 已保存: {output_path}")
    return output_path
