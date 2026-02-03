# -*- coding: utf-8 -*-
"""
AI 摘要模組 - 使用 Ollama 本地模型產生繁體中文摘要
"""

import requests
import json
from typing import List, Optional
from datetime import datetime

import config


class OllamaSummarizer:
    """Ollama AI 摘要產生器"""
    
    def __init__(self):
        self.base_url = config.OLLAMA_CONFIG.get("base_url", "http://localhost:11434")
        self.model = config.OLLAMA_CONFIG.get("model", "qwen2.5:1.5b")
        self.timeout = config.OLLAMA_CONFIG.get("timeout", 120)
    
    def _call_ollama(self, prompt: str) -> Optional[str]:
        """呼叫 Ollama API"""
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                    }
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get("response", "").strip()
            
        except requests.exceptions.ConnectionError:
            print("  ⚠ 無法連接 Ollama，請確認 Ollama 正在運行")
            return None
        except requests.exceptions.Timeout:
            print("  ⚠ Ollama 回應超時")
            return None
        except Exception as e:
            print(f"  ⚠ Ollama 錯誤: {e}")
            return None
    
    def is_available(self) -> bool:
        """檢查 Ollama 是否可用"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m.get("name", "") for m in models]
                return any(self.model in name for name in model_names)
            return False
        except:
            return False
    
    def summarize_news(self, items: List[dict], top_n: int = 10) -> str:
        """
        產生新聞摘要
        
        Args:
            items: 新聞項目列表（按熱門度排序）
            top_n: 摘要前 N 則熱門新聞
            
        Returns:
            繁體中文摘要
        """
        if not items:
            return "今日沒有發現新的 AI 相關資訊。"
        
        # 取得前 N 則熱門新聞
        top_items = items[:top_n]
        
        # 準備新聞內容
        news_content = []
        for i, item in enumerate(top_items, 1):
            source = item.get("source", "unknown")
            title = item.get("title", "").replace("🔥 ", "").replace("📄 ", "")
            desc = item.get("description", "")[:100]
            hot_score = item.get("hot_score", 0)
            
            news_content.append(f"{i}. [{source}] {title} (熱度:{hot_score})\n   {desc}")
        
        news_text = "\n\n".join(news_content)
        today = datetime.now().strftime("%Y年%m月%d日")
        
        prompt = f"""你是一位專業的科技新聞編輯。請根據以下今日（{today}）的 AI 科技新聞，用「繁體中文」撰寫一份簡潔的日報摘要。

重要：必須使用繁體中文（台灣用語），不要使用簡體中文。

要求：
1. 用 300-500 字總結今日重點
2. 按重要性排列，先講最熱門的話題
3. 使用專業但易懂的語言
4. 如果有多個來源報導同一事件，請合併說明
5. 結尾給一句簡短的趨勢觀察

今日新聞列表：
{news_text}

請直接輸出繁體中文摘要內容，不要加標題或前綴："""

        print("  🤖 正在使用 AI 產生摘要...")
        summary = self._call_ollama(prompt)
        
        if summary:
            return summary
        else:
            # 如果 AI 失敗，使用備用的規則式摘要
            return self._fallback_summary(top_items)
    
    def _fallback_summary(self, items: List[dict]) -> str:
        """備用的規則式摘要（當 AI 不可用時）"""
        if not items:
            return "今日沒有發現新的 AI 相關資訊。"
        
        today = datetime.now().strftime("%Y年%m月%d日")
        
        # 按來源分類
        by_source = {}
        for item in items:
            source = item.get("source", "unknown")
            if source.startswith("rss:"):
                source = "科技媒體"
            by_source.setdefault(source, []).append(item)
        
        lines = [f"📊 {today} AI 科技日報摘要"]
        lines.append("")
        lines.append(f"今日共發現 {len(items)} 則熱門 AI 相關資訊。")
        lines.append("")
        
        # 最熱門的 3 則
        lines.append("🔥 今日最熱門：")
        for item in items[:3]:
            title = item.get("title", "").replace("🔥 ", "").replace("📄 ", "")[:50]
            hot_score = item.get("hot_score", 0)
            lines.append(f"  • {title} (熱度: {hot_score})")
        
        lines.append("")
        lines.append("📌 來源分布：")
        for source, source_items in by_source.items():
            lines.append(f"  • {source}：{len(source_items)} 則")
        
        return "\n".join(lines)


# 單例模式
_summarizer = None

def get_summarizer() -> OllamaSummarizer:
    """取得摘要器實例"""
    global _summarizer
    if _summarizer is None:
        _summarizer = OllamaSummarizer()
    return _summarizer
