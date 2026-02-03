# -*- coding: utf-8 -*-
"""
Product Hunt 資料來源（使用網頁抓取，無需 API）
抓取最新的科技產品發布
"""

import re
import json
import requests
from datetime import datetime
from typing import List

from .base import BaseSource, NewsItem


class ProducthuntSource(BaseSource):
    """Product Hunt 資料抓取器"""
    
    BASE_URL = "https://www.producthunt.com"
    
    def __init__(self):
        super().__init__()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml",
        })
    
    def fetch(self, keywords: List[str], limit: int = 20) -> List[NewsItem]:
        """
        抓取 Product Hunt 最新產品
        
        Args:
            keywords: 要過濾的關鍵字列表
            limit: 最多抓取幾個產品
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        try:
            # 抓取首頁
            response = self.session.get(self.BASE_URL, timeout=15)
            response.raise_for_status()
            html = response.text
            
            # 嘗試從頁面中提取 JSON 資料
            # Product Hunt 使用 Next.js，資料嵌入在 script 標籤中
            script_pattern = r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>'
            match = re.search(script_pattern, html, re.DOTALL)
            
            if match:
                try:
                    data = json.loads(match.group(1))
                    posts = self._extract_posts(data)
                    
                    for post in posts[:limit]:
                        name = post.get("name", "")
                        tagline = post.get("tagline", "")
                        slug = post.get("slug", "")
                        
                        # 檢查相關性
                        text_to_check = f"{name} {tagline}"
                        if not self.is_relevant(text_to_check, keywords):
                            continue
                        
                        item = NewsItem(
                            source="producthunt",
                            title=f"🚀 {name}",
                            url=f"{self.BASE_URL}/posts/{slug}",
                            description=tagline,
                            author=post.get("maker", "Unknown"),
                            published_at=datetime.now(),
                            unique_id=f"ph_{slug}",
                            extra_data={"votes": post.get("votes", 0)}
                        )
                        items.append(item)
                        
                except json.JSONDecodeError:
                    print("      無法解析 Product Hunt 資料")
            
        except Exception as e:
            print(f"  ✗ Product Hunt 錯誤: {e}")
        
        return items
    
    def _extract_posts(self, data: dict) -> List[dict]:
        """從 Next.js 資料中提取產品列表"""
        posts = []
        
        try:
            # 遍歷尋找產品資料
            def find_posts(obj, depth=0):
                if depth > 10:
                    return
                if isinstance(obj, dict):
                    if "name" in obj and "tagline" in obj and "slug" in obj:
                        posts.append(obj)
                    for value in obj.values():
                        find_posts(value, depth + 1)
                elif isinstance(obj, list):
                    for item in obj:
                        find_posts(item, depth + 1)
            
            find_posts(data)
        except:
            pass
        
        return posts
