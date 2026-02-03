# -*- coding: utf-8 -*-
"""
Threads 資料來源
使用 MetaThreads 非官方抓取（無需 API Key）
"""

import requests
import json
import re
from datetime import datetime
from typing import List, Optional

from .base import BaseSource, NewsItem, calculate_normalized_score


class ThreadsSource(BaseSource):
    """Threads 資料抓取器（使用網頁抓取方式）"""
    
    # 追蹤的 AI 相關帳號
    DEFAULT_ACCOUNTS = [
        "openai",
        "anthropic", 
        "googledeepmind",
        "nvidia",
        "meta",
        "huggingface",
        "langaborada",  # AI 新創
    ]
    
    def __init__(self, accounts: Optional[List[str]] = None):
        super().__init__()
        self.accounts = accounts or self.DEFAULT_ACCOUNTS
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        })
    
    def _fetch_user_threads(self, username: str, limit: int = 5) -> List[dict]:
        """
        抓取單一用戶的 Threads 貼文
        使用 Threads 網頁版本的隱藏 JSON 資料
        """
        threads = []
        
        try:
            url = f"https://www.threads.net/@{username}"
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            html = response.text
            
            # 嘗試從 HTML 中提取 JSON 資料
            # Threads 會在 script 標籤中嵌入 JSON 資料
            json_pattern = r'<script type="application/json"[^>]*>(.*?)</script>'
            matches = re.findall(json_pattern, html, re.DOTALL)
            
            for match in matches:
                try:
                    data = json.loads(match)
                    # 遍歷尋找貼文資料
                    threads.extend(self._extract_posts_from_json(data, username))
                except json.JSONDecodeError:
                    continue
            
            # 如果 JSON 方式失敗，嘗試正則表達式提取
            if not threads:
                threads = self._extract_posts_from_html(html, username)
                
        except Exception as e:
            print(f"      ✗ @{username}: {e}")
        
        return threads[:limit]
    
    def _extract_posts_from_json(self, data: dict, username: str) -> List[dict]:
        """從 JSON 資料中提取貼文"""
        posts = []
        
        def recursive_search(obj, depth=0):
            if depth > 10:  # 防止過深遞迴
                return
            
            if isinstance(obj, dict):
                # 檢查是否為貼文物件
                if "text" in obj and "code" in obj:
                    posts.append({
                        "text": obj.get("text", {}).get("text", "") if isinstance(obj.get("text"), dict) else str(obj.get("text", "")),
                        "code": obj.get("code", ""),
                        "likes": obj.get("like_count", 0),
                        "replies": obj.get("reply_count", 0),
                        "username": username,
                    })
                
                for value in obj.values():
                    recursive_search(value, depth + 1)
                    
            elif isinstance(obj, list):
                for item in obj:
                    recursive_search(item, depth + 1)
        
        recursive_search(data)
        return posts
    
    def _extract_posts_from_html(self, html: str, username: str) -> List[dict]:
        """從 HTML 中直接提取貼文（備用方案）"""
        posts = []
        
        # 簡單的文字提取模式
        text_pattern = r'<span[^>]*class="[^"]*"[^>]*>([^<]{20,500})</span>'
        matches = re.findall(text_pattern, html)
        
        for i, text in enumerate(matches[:3]):  # 限制數量
            # 過濾掉 UI 文字
            if any(skip in text.lower() for skip in ["follow", "like", "reply", "share", "menu"]):
                continue
            
            posts.append({
                "text": text.strip(),
                "code": f"post_{i}",
                "likes": 0,
                "replies": 0,
                "username": username,
            })
        
        return posts
    
    def fetch(self, keywords: List[str], limit_per_account: int = 3) -> List[NewsItem]:
        """
        抓取 Threads 上追蹤帳號的最新貼文
        
        Args:
            keywords: 要過濾的關鍵字列表
            limit_per_account: 每個帳號最多抓取幾則
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        for username in self.accounts:
            try:
                print(f"      ⏳ @{username}...", end=" ")
                threads = self._fetch_user_threads(username, limit_per_account)
                
                count = 0
                for thread in threads:
                    text = thread.get("text", "")
                    
                    # 檢查相關性（對於官方帳號，可以放寬標準）
                    if not text:
                        continue
                    
                    # 計算標準化熱度
                    likes = thread.get("likes", 0)
                    replies = thread.get("replies", 0)
                    hot_score = calculate_normalized_score(
                        primary_value=likes,
                        secondary_value=replies,
                        primary_weight=20.0,
                        secondary_weight=15.0,
                        base_score=15
                    )
                    
                    # 建立唯一 ID
                    code = thread.get("code", "")
                    unique_id = f"threads_{username}_{code}" if code else f"threads_{username}_{hash(text) % 10000}"
                    
                    item = NewsItem(
                        source="threads",
                        title=f"@{username}: {text[:80]}{'...' if len(text) > 80 else ''}",
                        url=f"https://www.threads.net/@{username}/post/{code}" if code else f"https://www.threads.net/@{username}",
                        description=text[:300],
                        author=username,
                        published_at=datetime.now(),
                        unique_id=unique_id,
                        hot_score=hot_score,
                        extra_data={
                            "likes": likes,
                            "replies": replies,
                            "full_text": text,
                        }
                    )
                    items.append(item)
                    count += 1
                
                print(f"{count} 則")
                
            except Exception as e:
                print(f"錯誤: {e}")
                continue
        
        # 按熱門度排序
        items.sort(key=lambda x: x.hot_score, reverse=True)
        return items
