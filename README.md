# 🎙️ Voice - 本地会议纪要工具

上传会议录音 → 本地语音转文字 → 智能生成结构化会议纪要

- **语音识别**: 阿里 SenseVoiceSmall（本地运行，无需联网）
- **纪要生成**: DeepSeek API

## 功能特性

- ✅ 本地语音识别，数据不出本机
- ✅ 中文识别 SOTA（SenseVoiceSmall），支持中/英/粤/日/韩
- ✅ 自动标点、数字/日期格式化 (ITN)
- ✅ 情感识别 + 音频事件检测（掌声、笑声等）
- ✅ 三种纪要风格：标准 / 简短 / 正式详细
- ✅ CLI 命令行 + Web 界面双模式

## 快速开始

### 1. 安装依赖

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 需要 ffmpeg（音频格式转换）
sudo apt install ffmpeg   # Ubuntu/Debian
```

### 2. 设置 DeepSeek API Key

```bash
export DEEPSEEK_API_KEY="sk-your-api-key"
```

获取 API Key: https://platform.deepseek.com/api_keys

### 3. 使用

**Web 界面（推荐）：**

```bash
python -m src.web_ui
# 浏览器打开 http://127.0.0.1:7860
```

**命令行：**

```bash
# 基本用法：转写 + 生成纪要
python -m src.cli -i meeting.mp3

# 正式详细纪要
python -m src.cli -i meeting.mp3 --style detailed

# 仅转写不生成纪要
python -m src.cli -i meeting.mp3 --transcribe-only

# 使用 DeepSeek-R1 深度思考模型
python -m src.cli -i meeting.mp3 --model deepseek-reasoner
```

## 输出格式

### 标准纪要 (standard)
- 📋 会议摘要
- 🔑 关键决策
- ✅ 行动项（含负责人/截止时间）
- 💬 讨论要点
- ❓ 待决事项

### 简短纪要 (brief)
- 摘要 + 关键决策 + 行动项

### 正式详细纪要 (detailed)
- 基本信息、概述、核心议题与讨论、决议、行动计划（表格）、遗留问题

## 项目结构

```
Voice/
├── src/
│   ├── transcriber.py    # SenseVoiceSmall 语音转文字
│   ├── summarizer.py     # DeepSeek API 纪要生成
│   ├── prompts.py        # Prompt 模板
│   ├── cli.py            # 命令行接口
│   └── web_ui.py         # Gradio Web 界面
├── requirements.txt
├── models/               # SenseVoiceSmall 模型缓存（自动下载）
└── output/               # 转录文本和纪要输出
```

## 模型对比

本项目选用 **SenseVoiceSmall** 而非 Whisper，原因：

| 维度 | faster-whisper | SenseVoiceSmall |
|------|---------------|-----------------|
| 模型大小 | ~3 GB | ~200 MB |
| 中文准确率 | 良好 | **SOTA 级别** |
| ITN 格式化 | ❌ | ✅ 数字/日期自动格式化 |
| 情感识别 | ❌ | ✅ |
| 音频事件检测 | ❌ | ✅ 掌声/笑声等 |
| 国内下载 | 可能较慢 | ModelScope 极快 |
