# -*- coding: utf-8 -*-
"""
日報產生器 - 產生 Markdown 格式的每日報告
"""

import os
from datetime import datetime
from typing import List

import config
from summarizer import get_summarizer


class DailyReporter:
    """每日報告產生器"""
    
    def __init__(self):
        self.reports_dir = config.REPORTS_DIR
        self._ensure_directory()
        self.summarizer = get_summarizer()
    
    def _ensure_directory(self):
        """確保報告目錄存在"""
        os.makedirs(self.reports_dir, exist_ok=True)
    
    def generate_report(self, items: List[dict], use_ai: bool = True) -> str:
        """
        產生每日報告
        
        Args:
            items: 新聞項目列表（已按熱門度排序）
            use_ai: 是否使用 AI 產生摘要
            
        Returns:
            Markdown 格式的報告內容
        """
        today = datetime.now()
        date_str = today.strftime("%Y-%m-%d")
        date_display = today.strftime("%Y年%m月%d日 %A")
        
        # 取得 AI 摘要
        if use_ai and items:
            ai_summary = self.summarizer.summarize_news(items)
        else:
            ai_summary = self.summarizer._fallback_summary(items)
        
        # 按來源分類
        by_source = {}
        for item in items:
            source = item.get("source", "unknown")
            by_source.setdefault(source, []).append(item)
        
        # 建立 Markdown 內容
        lines = []
        
        # 標題
        lines.append(f"# 🤖 AI 科技日報 - {date_str}")
        lines.append("")
        lines.append(f"> 產生時間：{today.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        
        # 概覽
        lines.append("## 📊 今日概覽")
        lines.append("")
        lines.append(f"- **發現資訊**：{len(items)} 則")
        lines.append(f"- **資料來源**：{len(by_source)} 個平台")
        if items:
            top_item = items[0]
            top_title = top_item.get("title", "")[:50].replace("🔥 ", "").replace("📄 ", "")
            lines.append(f"- **最熱話題**：{top_title}（熱度：{top_item.get('hot_score', 0)}）")
        lines.append("")
        
        # AI 摘要
        lines.append("## 📝 AI 摘要")
        lines.append("")
        lines.append(ai_summary)
        lines.append("")
        
        # 熱門精選 Top 5
        lines.append("## 🔥 熱門精選（Top 5）")
        lines.append("")
        for i, item in enumerate(items[:5], 1):
            title = item.get("title", "").replace("🔥 ", "").replace("📄 ", "")
            url = item.get("url", "")
            source = item.get("source", "unknown")
            hot_score = item.get("hot_score", 0)
            desc = item.get("description", "")[:150]
            
            lines.append(f"### {i}. {title}")
            lines.append("")
            lines.append(f"- **來源**：{source}")
            lines.append(f"- **熱度**：{hot_score}")
            lines.append(f"- **連結**：[點擊查看]({url})")
            if desc:
                lines.append(f"- **摘要**：{desc}")
            lines.append("")
        
        # 完整列表（按來源分類，優先顯示 GitHub/Threads/HN）
        lines.append("## 📰 完整列表")
        lines.append("")
        
        # 來源優先順序
        source_priority = ["github", "threads", "hackernews"]
        sorted_sources = []
        for s in source_priority:
            if s in by_source:
                sorted_sources.append(s)
        for s in by_source:
            if s not in sorted_sources:
                sorted_sources.append(s)
        
        for source in sorted_sources:
            source_items = by_source[source]
            source_display = self._get_source_display_name(source)
            lines.append(f"### {source_display}（{len(source_items)} 則）")
            lines.append("")
            
            for item in source_items[:10]:  # 每個來源最多顯示 10 則
                title = item.get("title", "").replace("🔥 ", "").replace("📄 ", "")
                url = item.get("url", "")
                hot_score = item.get("hot_score", 0)
                
                lines.append(f"- [{title}]({url}) `熱度:{hot_score}`")
            
            if len(source_items) > 10:
                lines.append(f"- ... 還有 {len(source_items) - 10} 則")
            lines.append("")
        
        # 頁尾
        lines.append("---")
        lines.append("")
        lines.append(f"*此報告由 TechNews 系統自動產生 | {today.strftime('%Y-%m-%d %H:%M:%S')}*")
        
        return "\n".join(lines)
    
    def _get_source_display_name(self, source: str) -> str:
        """取得來源的顯示名稱"""
        mapping = {
            "hackernews": "🟠 Hacker News",
            "github": "⬛ GitHub Trending",
            "arxiv": "📄 arXiv 論文",
            "threads": "🔵 Threads",
            "producthunt": "🟢 Product Hunt",
        }
        
        if source.startswith("rss:"):
            return f"📰 {source.replace('rss:', '')}"
        
        return mapping.get(source, f"📌 {source}")
    
    def save_report(self, content: str) -> str:
        """
        儲存報告到檔案
        
        Returns:
            報告檔案路徑
        """
        today = datetime.now().strftime("%Y-%m-%d")
        filename = f"{today}.md"
        filepath = os.path.join(self.reports_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        
        return filepath
    
    def print_console_report(self, items: List[dict], ai_summary: str):
        """在終端機顯示報告"""
        today = datetime.now()
        
        print("\n" + "=" * 60)
        print(f"  🤖 AI 科技日報 - {today.strftime('%Y-%m-%d')}")
        print("=" * 60)
        
        print(f"\n📊 今日發現 {len(items)} 則熱門資訊\n")
        
        # 顯示 Top 5
        print("🔥 熱門精選 Top 5：")
        print("-" * 40)
        for i, item in enumerate(items[:5], 1):
            title = item.get("title", "")[:50].replace("🔥 ", "").replace("📄 ", "")
            source = item.get("source", "unknown")
            hot_score = item.get("hot_score", 0)
            print(f"  {i}. [{source}] {title}")
            print(f"     熱度: {hot_score} | {item.get('url', '')[:50]}...")
            print()
        
        # 顯示 AI 摘要
        print("-" * 40)
        print("📝 AI 摘要：")
        print("-" * 40)
        for line in ai_summary.split("\n"):
            print(f"  {line}")
        
        print("\n" + "=" * 60)


# 單例模式
_reporter = None

def get_reporter() -> DailyReporter:
    """取得報告產生器實例"""
    global _reporter
    if _reporter is None:
        _reporter = DailyReporter()
    return _reporter
