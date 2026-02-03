# -*- coding: utf-8 -*-
"""
專案配置檔案
"""

import os
from dotenv import load_dotenv

# 載入 .env 檔案
load_dotenv()

# 資料庫設定
DATABASE_PATH = "data/technews.db"

# 報告輸出目錄
REPORTS_DIR = "reports"

# 排程設定（分鐘）
FETCH_INTERVAL = 60

# 熱門度門檻設定
MIN_HOT_SCORE = 50  # HackerNews 等來源的最低熱門度

# AI 相關關鍵字（用於過濾）
AI_KEYWORDS = [
    "AI", "人工智慧", "artificial intelligence",
    "GPT", "ChatGPT", "Claude", "Gemini", "LLM",
    "機器學習", "machine learning", "deep learning",
    "神經網路", "neural network",
    "大型語言模型", "生成式AI", "generative AI",
    "Stable Diffusion", "Midjourney", "DALL-E",
    "OpenAI", "Anthropic", "Google AI", "Meta AI",
    "Copilot", "自動化", "automation",
    "RAG", "向量資料庫", "embedding",
    "prompt", "fine-tuning", "微調",
]

# Ollama 設定
OLLAMA_CONFIG = {
    "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    "model": os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"),
    "timeout": 120,  # 秒
}

# Threads 追蹤帳號
THREADS_ACCOUNTS = [
    "openai",
    "anthropic",
    "googledeepmind",
    "nvidia",
    "meta",
    "huggingface",
]

# YouTube 追蹤頻道（可擴充）
YOUTUBE_CHANNELS = {
    "OpenAI": "UCXZCJLdBC09xxGZ6gcdrc6A",
    "Google DeepMind": "UCP7jMXSY2xbc3KCAE0MHQ-A",
    "Two Minute Papers": "UCbfYPyITQ-7l4upoX8nvctg",
    "Lex Fridman": "UCSHZKyawb77ixDdsGog4iWA",
    "3Blue1Brown": "UCYO_jab_esuFRV4b17AJtAw",
    "Andrej Karpathy": "UCXUPKJO5MZQN11PqgIvyuvQ",
    # 以下頻道 ID 需確認後啟用
    # "NVIDIA": "找到正確 ID 後填入",
    # "Yannic Kilcher": "找到正確 ID 後填入",
}

# Instagram 追蹤帳號（透過 RSSHub picnob，可擴充）
INSTAGRAM_ACCOUNTS = [
    "openai",
    "nvidia",
    "googledeepmind",
    "anthropic_ai",
    "meta.ai",
    "huggingface",
]

# Twitter 追蹤帳號（透過 RSSHub，實驗性，可擴充）
TWITTER_ACCOUNTS = [
    "OpenAI",
    "AnthropicAI",
    "GoogleAI",
    "nvidia",
    "huggingface",
    "ylecun",
    "karpathy",
]

# RSSHub 公開實例（依優先順序）
RSSHUB_INSTANCES = [
    "https://rsshub.app",
    "https://rsshub.rssforever.com",
    "https://rsshub.moeyy.xyz",
    "https://rss.fatpandac.com",
]

# Email 通知設定（從 .env 讀取）
EMAIL_CONFIG = {
    "smtp_server": os.getenv("EMAIL_SMTP_SERVER", "smtp.gmail.com"),
    "smtp_port": int(os.getenv("EMAIL_SMTP_PORT", "587")),
    "sender_email": os.getenv("EMAIL_SENDER", ""),
    "sender_password": os.getenv("EMAIL_PASSWORD", ""),
    "recipient_email": os.getenv("EMAIL_RECIPIENT", ""),
}

# 啟用的平台（可在此新增/移除平台）
ENABLED_SOURCES = [
    "hackernews",    # Hacker News - 科技社群熱門話題
    "rss",           # RSS - TechCrunch, The Verge, Wired 等媒體
    "github",        # GitHub Trending - 熱門開源專案
    # "threads",     # Threads - Meta 社交平台（暫停：ToS 風險）
    # "producthunt", # Product Hunt - 新產品發布
    "arxiv",         # arXiv - AI 學術論文
    "youtube",       # YouTube - AI 相關頻道（原生 RSS，官方支援）
    # "instagram",   # Instagram - 透過 RSSHub picnob（暫停：ToS 風險）
    # "twitter",     # Twitter/X - 透過 RSSHub（暫停：ToS 風險）
]

# Rate Limiting 設定（秒）
RATE_LIMIT = {
    "between_sources": 1.0,      # 來源之間的延遲
    "between_requests": 0.3,     # 同一來源內請求間的延遲
    "on_error": 2.0,             # 發生錯誤後的延遲
}
