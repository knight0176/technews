# -*- coding: utf-8 -*-
"""
Instagram 資料來源
透過 RSSHub picnob 路由抓取，無需認證
"""

import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List, Optional
import requests
import hashlib
import re

import config
from .base import BaseSource, NewsItem


class InstagramSource(BaseSource):
    """Instagram 抓取器（透過 RSSHub picnob）"""
    
    def __init__(self):
        super().__init__()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "TechNews Bot/1.0 (RSS Reader)"
        })
        self.working_instance = None  # 快取可用的實例
    
    def fetch(self, keywords: List[str], limit_per_account: int = 5) -> List[NewsItem]:
        """
        抓取所有追蹤帳號的最新貼文
        
        Args:
            keywords: 要過濾的關鍵字列表
            limit_per_account: 每個帳號最多抓取幾則
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        for username in config.INSTAGRAM_ACCOUNTS:
            try:
                account_items = self._fetch_account(username, keywords, limit_per_account)
                items.extend(account_items)
                if account_items:
                    print(f"      ✓ @{username}: {len(account_items)} 則")
            except Exception as e:
                print(f"      ✗ @{username}: {e}")
        
        # 按發布時間排序
        items.sort(key=lambda x: x.published_at, reverse=True)
        return items
    
    def _fetch_account(
        self, 
        username: str, 
        keywords: List[str], 
        limit: int
    ) -> List[NewsItem]:
        """抓取單一帳號的貼文"""
        route = f"/picnob/user/{username}"
        
        # 嘗試各個 RSSHub 實例
        rss_content = self._fetch_from_rsshub(route)
        if not rss_content:
            return []
        
        return self._parse_rss(rss_content, username, keywords, limit)
    
    def _fetch_from_rsshub(self, route: str) -> Optional[str]:
        """從 RSSHub 實例抓取 RSS，支援多實例備援"""
        # 優先使用已知可用的實例
        instances = config.RSSHUB_INSTANCES.copy()
        if self.working_instance and self.working_instance in instances:
            instances.remove(self.working_instance)
            instances.insert(0, self.working_instance)
        
        for instance in instances:
            try:
                url = f"{instance}{route}"
                response = self.session.get(url, timeout=15)
                
                if response.status_code == 200:
                    self.working_instance = instance  # 快取成功的實例
                    return response.text
                    
            except Exception:
                continue
        
        return None
    
    def _parse_rss(
        self, 
        rss_content: str, 
        username: str, 
        keywords: List[str], 
        limit: int
    ) -> List[NewsItem]:
        """解析 RSS 內容"""
        items = []
        
        try:
            root = ET.fromstring(rss_content.encode('utf-8'))
        except ET.ParseError:
            return []
        
        # 處理 RSS 2.0 格式
        entries = root.findall(".//item")
        
        count = 0
        for entry in entries:
            if count >= limit:
                break
            
            item = self._parse_entry(entry, username, keywords)
            if item:
                items.append(item)
                count += 1
        
        return items
    
    def _parse_entry(self, entry, username: str, keywords: List[str]) -> Optional[NewsItem]:
        """解析單一貼文"""
        # 取得標題
        title_elem = entry.find("title")
        title = title_elem.text if title_elem is not None and title_elem.text else f"@{username} 的貼文"
        
        # 取得連結
        link_elem = entry.find("link")
        url = link_elem.text if link_elem is not None and link_elem.text else ""
        
        # 取得描述
        desc_elem = entry.find("description")
        description = ""
        if desc_elem is not None and desc_elem.text:
            # 移除 HTML 標籤
            description = re.sub(r'<[^>]+>', '', desc_elem.text)[:200]
        
        # 取得發布時間
        pub_date = entry.find("pubDate")
        try:
            if pub_date is not None and pub_date.text:
                from email.utils import parsedate_to_datetime
                published_at = parsedate_to_datetime(pub_date.text)
            else:
                published_at = datetime.now()
        except:
            published_at = datetime.now()
        
        # Instagram 貼文通常圖片為主，文字較少
        # 放寬過濾條件：只要帳號在追蹤清單就收錄
        # 如果有關鍵字過濾需求可取消註解下方程式碼
        # text_to_check = f"{title} {description}"
        # if not self.is_relevant(text_to_check, keywords):
        #     return None
        
        # 產生唯一 ID
        unique_id = f"ig_{hashlib.md5(url.encode()).hexdigest()[:12]}" if url else f"ig_{username}_{count}"
        
        return NewsItem(
            source=f"instagram:@{username}",
            title=title.strip()[:100],  # 限制標題長度
            url=url.strip(),
            description=description.strip(),
            author=f"@{username}",
            published_at=published_at,
            unique_id=unique_id,
            hot_score=35,  # Instagram 給予固定分數（標準化後）
            extra_data={
                "username": username,
                "via": "rsshub_picnob",
            }
        )
