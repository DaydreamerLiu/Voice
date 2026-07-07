"""语音转文字模块 - 基于阿里 SenseVoiceSmall (FunASR)

支持功能：
- 多语言识别（中文/英文/粤语/日语/韩语）
- 自动标点添加
- 逆文本正则化 (ITN)：数字/日期自动格式化
- 情感识别
- 音频事件检测（掌声/笑声等）
"""

import logging
import os
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# SenseVoiceSmall 文本中的特殊标记
TAG_PATTERN = re.compile(r"<\|[^|]+\|>")

# 模型缓存目录
MODEL_DIR = Path(__file__).parent.parent / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


class Transcriber:
    """SenseVoiceSmall 语音转文字引擎"""

    def __init__(
        self,
        model_name: str = "iic/SenseVoiceSmall",
        device: str = "auto",
        language: str = "auto",
        use_itn: bool = True,
    ):
        self.model_name = model_name
        self.device = device
        self.language = language
        self.use_itn = use_itn
        self._model = None

    def load_model(self):
        """加载 SenseVoiceSmall 模型"""
        if self._model is not None:
            return

        logger.info(f"正在加载模型 {self.model_name} ...")

        from funasr import AutoModel

        os.environ.setdefault("MODELSCOPE_CACHE", str(MODEL_DIR))

        if self.device == "auto":
            import torch
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        else:
            device = self.device

        logger.info(f"使用设备: {device}")

        self._model = AutoModel(
            model=self.model_name,
            vad_model="fsmn-vad",
            vad_kwargs={"max_single_segment_time": 30000},
            device=device,
            hub="ms",
        )

        logger.info("模型加载完成 ✓")

    def transcribe(
        self,
        audio_path: str | Path,
        language: Optional[str] = None,
    ) -> dict:
        """转写音频文件

        Returns:
            {
                "text": "带时间戳的完整转录文本",
                "text_plain": "纯文本（已去除特殊标记）",
                "segments": [...],
                "language": "zh",
                "duration_seconds": 123.4,
            }
        """
        self.load_model()

        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")

        logger.info(f"开始转写: {audio_path.name}")

        lang = language or self.language

        result = self._model.generate(
            input=str(audio_path),
            language=lang,
            use_itn=self.use_itn,
            batch_size_s=60,
        )

        return self._parse_result(result, audio_path)

    def _parse_result(self, result: list, audio_path: Path) -> dict:
        """解析 FunASR 返回结果"""
        if not result:
            return {
                "text": "",
                "text_plain": "",
                "segments": [],
                "language": self.language,
                "duration_seconds": 0,
            }

        segments = []
        full_text_parts = []

        for i, item in enumerate(result):
            raw_text = item.get("text", "").strip()

            # 提取特殊标记
            lang_tag = self._extract_tag(raw_text, r"<\|(\w+)\|>", 0)
            emotion_tag = self._extract_tag(raw_text, r"<\|(EMO_\w+)\|>", 0)
            event_tag = self._extract_tag(raw_text, r"<\|(Speech\|BGM\|Laughter\|Applause\w*)\|>", 0)

            # 去除所有特殊标记得到纯文本
            clean_text = TAG_PATTERN.sub("", raw_text).strip()

            if clean_text:
                seg = {
                    "text": clean_text,
                    "index": i,
                    "emotion": emotion_tag,
                    "event": event_tag,
                }
                segments.append(seg)
                full_text_parts.append(clean_text)

        # 语言
        detected_lang = "zh"
        for item in result:
            lang_match = re.search(r"<\|(\w+)\|>", item.get("text", ""))
            if lang_match and len(lang_match.group(1)) <= 5:
                # 短标签可能是语言
                tag = lang_match.group(1)
                if tag not in ("Speech", "BGM", "Laughter", "Applause") and not tag.startswith("EMO_") and tag != "woitn":
                    detected_lang = tag
                    break

        # 从音频文件获取真实时长
        duration_seconds = self._get_audio_duration(audio_path)

        return {
            "text": "\n\n".join(f"[片段 {s['index']+1}] {s['text']}" for s in segments),
            "text_plain": " ".join(s["text"] for s in segments),
            "segments": segments,
            "language": detected_lang,
            "duration_seconds": duration_seconds,
            "file_name": audio_path.name,
        }

    def _extract_tag(self, text: str, pattern: str, group: int = 0) -> Optional[str]:
        """从文本中提取特殊标记"""
        match = re.search(pattern, text)
        return match.group(group) if match else None

    def _get_audio_duration(self, audio_path: Path) -> float:
        """获取音频文件真实时长（秒）"""
        try:
            import torchaudio
            info = torchaudio.info(str(audio_path))
            return info.num_frames / info.sample_rate
        except Exception:
            try:
                from pydub import AudioSegment
                audio = AudioSegment.from_file(str(audio_path))
                return len(audio) / 1000.0
            except Exception:
                logger.warning(f"无法获取音频时长: {audio_path}")
                return 0.0

    def transcribe_brief(self, audio_path: str | Path) -> str:
        """快速转写，只返回纯文本"""
        result = self.transcribe(audio_path)
        return result["text_plain"]

    @property
    def is_loaded(self) -> bool:
        return self._model is not None


def get_audio_info(audio_path: str | Path) -> dict:
    """获取音频文件信息"""
    try:
        import torchaudio
        info = torchaudio.info(str(audio_path))
        duration = info.num_frames / info.sample_rate
        return {
            "duration_seconds": duration,
            "sample_rate": info.sample_rate,
            "channels": info.num_channels,
            "format": Path(audio_path).suffix.lower(),
        }
    except Exception:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(str(audio_path))
        return {
            "duration_seconds": len(audio) / 1000,
            "sample_rate": audio.frame_rate,
            "channels": audio.channels,
            "sample_width": audio.sample_width,
            "format": Path(audio_path).suffix.lower(),
        }
