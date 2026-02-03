# -*- coding: utf-8 -*-
"""
RSS Feed 資料來源
支援多個科技媒體的 RSS 訂閱，完全免費無需 API
"""

import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List
import requests
from email.utils import parsedate_to_datetime

from .base import BaseSource, NewsItem


class RssSource(BaseSource):
    """RSS Feed 資料抓取器"""
    
    # 主流科技媒體 RSS feeds
    FEEDS = {
        "TechCrunch AI": "https://techcrunch.com/category/artificial-intelligence/feed/",
        "The Verge Tech": "https://www.theverge.com/rss/tech/index.xml",
        "Wired AI": "https://www.wired.com/feed/tag/ai/latest/rss",
        "MIT Tech Review": "https://www.technologyreview.com/feed/",
        "Ars Technica": "https://feeds.arstechnica.com/arstechnica/technology-lab",
        "VentureBeat AI": "https://venturebeat.com/category/ai/feed/",
    }
    
    def __init__(self):
        super().__init__()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "TechNews Bot/1.0 (RSS Reader)"
        })
    
    def fetch(self, keywords: List[str], limit_per_feed: int = 10) -> List[NewsItem]:
        """
        抓取所有 RSS feeds 的最新文章
        
        Args:
            keywords: 要過濾的關鍵字列表
            limit_per_feed: 每個 feed 最多抓取幾篇
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        for feed_name, feed_url in self.FEEDS.items():
            try:
                feed_items = self._fetch_feed(feed_name, feed_url, keywords, limit_per_feed)
                items.extend(feed_items)
                print(f"      ✓ {feed_name}: {len(feed_items)} 則")
            except Exception as e:
                print(f"      ✗ {feed_name}: {e}")
        
        return items
    
    def _fetch_feed(self, feed_name: str, feed_url: str, keywords: List[str], limit: int) -> List[NewsItem]:
        """抓取單一 RSS feed"""
        items = []
        
        response = self.session.get(feed_url, timeout=15)
        response.raise_for_status()
        
        # 解析 XML
        root = ET.fromstring(response.content)
        
        # 處理不同格式的 RSS (RSS 2.0 和 Atom)
        entries = root.findall(".//item")  # RSS 2.0
        if not entries:
            # Atom 格式
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            entries = root.findall(".//atom:entry", ns)
        
        count = 0
        for entry in entries:
            if count >= limit:
                break
            
            item = self._parse_entry(entry, feed_name, keywords)
            if item:
                items.append(item)
                count += 1
        
        return items
    
    def _parse_entry(self, entry, feed_name: str, keywords: List[str]) -> NewsItem:
        """解析單一文章"""
        # 取得標題
        title_elem = entry.find("title")
        if title_elem is None:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            title_elem = entry.find("atom:title", ns)
        title = title_elem.text if title_elem is not None else ""
        
        # 取得連結
        link_elem = entry.find("link")
        if link_elem is None:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            link_elem = entry.find("atom:link", ns)
            url = link_elem.get("href", "") if link_elem is not None else ""
        else:
            url = link_elem.text if link_elem.text else link_elem.get("href", "")
        
        # 取得描述
        desc_elem = entry.find("description")
        if desc_elem is None:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            desc_elem = entry.find("atom:summary", ns)
        description = ""
        if desc_elem is not None and desc_elem.text:
            # 移除 HTML 標籤
            import re
            description = re.sub(r'<[^>]+>', '', desc_elem.text)[:200]
        
        # 取得發布時間
        pub_date = entry.find("pubDate")
        if pub_date is None:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            pub_date = entry.find("atom:published", ns)
        
        try:
            if pub_date is not None and pub_date.text:
                published_at = parsedate_to_datetime(pub_date.text)
            else:
                published_at = datetime.now()
        except:
            published_at = datetime.now()
        
        # 檢查相關性
        text_to_check = f"{title} {description}"
        if not self.is_relevant(text_to_check, keywords):
            return None
        
        # 產生唯一 ID
        import hashlib
        unique_id = f"rss_{hashlib.md5(url.encode()).hexdigest()[:12]}"
        
        return NewsItem(
            source=f"rss:{feed_name}",
            title=title.strip(),
            url=url.strip(),
            description=description.strip(),
            author=feed_name,
            published_at=published_at,
            unique_id=unique_id,
            hot_score=35,  # RSS 新聞給予固定分數（標準化後）
        )
