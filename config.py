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
    "threads",       # Threads - Meta 社交平台
    #"producthunt",   # Product Hunt - 新產品發布
    "arxiv",         # arXiv - AI 學術論文
    # "youtube",     # 需要 API key
]
