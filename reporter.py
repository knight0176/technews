# -*- coding: utf-8 -*-
"""
日報產生器 - 產生 Markdown 格式的每日報告
"""

import os
from datetime import datetime, timedelta
from typing import List, Dict
from dateutil import parser as date_parser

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
        
        # 完整列表（按時間分類）
        lines.append("## 📰 完整列表")
        lines.append("")
        
        # 按時間分類
        time_categories = self._categorize_by_time(items)
        time_labels = ["7天內", "1個月內", "3個月內", "6個月內", "1年內"]
        
        for label in time_labels:
            category_items = time_categories.get(label, [])
            
            # 分界線
            lines.append("═" * 50)
            lines.append("")
            lines.append(f"### 🗓️ {label}（{len(category_items)} 則）")
            lines.append("")
            
            if not category_items:
                lines.append("*無內容*")
                lines.append("")
                continue
            
            # 按熱度排序
            category_items.sort(key=lambda x: x.get("hot_score", 0), reverse=True)
            
            for item in category_items:
                title = item.get("title", "").replace("🔥 ", "").replace("📄 ", "")
                url = item.get("url", "")
                hot_score = item.get("hot_score", 0)
                source = item.get("source", "unknown")
                is_new = item.get("is_new", False)
                
                # 解析並格式化發布時間
                published = self._parse_published_at(item)
                date_str = published.strftime("%m/%d")
                
                # 新內容標記
                new_mark = "🆕 " if is_new else ""
                
                lines.append(f"- {new_mark}[{title}]({url}) `{date_str}` `熱度:{hot_score}` - {source}")
            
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
            "youtube": "🎬 YouTube",
        }
        
        if source.startswith("rss:"):
            return f"📰 {source.replace('rss:', '')}"
        if source.startswith("youtube:"):
            return f"🎬 {source.replace('youtube:', '')}"
        
        return mapping.get(source, f"📌 {source}")
    
    def _parse_published_at(self, item: dict) -> datetime:
        """解析發布時間（統一轉為 naive datetime）"""
        published = item.get("published_at")
        if not published:
            return datetime.now()
        
        if isinstance(published, datetime):
            # 移除時區資訊，統一為 naive datetime
            if published.tzinfo is not None:
                return published.replace(tzinfo=None)
            return published
        
        try:
            parsed = date_parser.parse(published)
            # 移除時區資訊
            if parsed.tzinfo is not None:
                return parsed.replace(tzinfo=None)
            return parsed
        except:
            return datetime.now()
    
    def _categorize_by_time(self, items: List[dict]) -> Dict[str, List[dict]]:
        """
        按發布時間分類項目
        
        分類：7天內、1個月內、3個月內、6個月內、1年內
        超過1年的不顯示
        """
        now = datetime.now()
        
        # 時間段定義（天數, 標籤）
        time_ranges = [
            (7, "7天內"),
            (30, "1個月內"),
            (90, "3個月內"),
            (180, "6個月內"),
            (365, "1年內"),
        ]
        
        categories = {label: [] for _, label in time_ranges}
        
        for item in items:
            published = self._parse_published_at(item)
            days_ago = (now - published).days
            
            # 超過1年的不顯示
            if days_ago > 365:
                continue
            
            # 找到對應的時間段
            for max_days, label in time_ranges:
                if days_ago <= max_days:
                    categories[label].append(item)
                    break
        
        return categories
    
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
