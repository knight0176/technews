# -*- coding: utf-8 -*-
"""
YouTube 資料來源
使用 YouTube 原生 RSS feed，無需 API key，完全免費
"""

import time
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List
import requests
import hashlib

import config
from .base import BaseSource, NewsItem, calculate_normalized_score


class YoutubeSource(BaseSource):
    """YouTube 頻道 RSS 抓取器"""
    
    RSS_BASE = "https://www.youtube.com/feeds/videos.xml?channel_id="
    
    def __init__(self):
        super().__init__()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "TechNews Bot/1.0 (YouTube RSS Reader)"
        })
    
    def fetch(self, keywords: List[str], limit_per_channel: int = 5) -> List[NewsItem]:
        """
        抓取所有追蹤頻道的最新影片
        
        Args:
            keywords: 要過濾的關鍵字列表
            limit_per_channel: 每個頻道最多抓取幾部影片
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        for idx, (channel_name, channel_id) in enumerate(config.YOUTUBE_CHANNELS.items()):
            try:
                # 請求間延遲（第一個不用等）
                if idx > 0:
                    time.sleep(config.RATE_LIMIT.get("between_requests", 0.3))
                
                channel_items = self._fetch_channel(
                    channel_name, channel_id, keywords, limit_per_channel
                )
                items.extend(channel_items)
                if channel_items:
                    print(f"      ✓ {channel_name}: {len(channel_items)} 則")
            except Exception as e:
                print(f"      ✗ {channel_name}: {e}")
        
        # 按發布時間排序
        items.sort(key=lambda x: x.published_at, reverse=True)
        return items
    
    def _fetch_channel(
        self, 
        channel_name: str, 
        channel_id: str, 
        keywords: List[str], 
        limit: int
    ) -> List[NewsItem]:
        """抓取單一頻道的 RSS"""
        items = []
        
        feed_url = f"{self.RSS_BASE}{channel_id}"
        response = self.session.get(feed_url, timeout=15)
        response.raise_for_status()
        
        # 解析 Atom XML
        root = ET.fromstring(response.content)
        ns = {"atom": "http://www.w3.org/2005/Atom", "media": "http://search.yahoo.com/mrss/"}
        
        entries = root.findall("atom:entry", ns)
        
        count = 0
        for entry in entries:
            if count >= limit:
                break
            
            item = self._parse_entry(entry, channel_name, keywords, ns)
            if item:
                items.append(item)
                count += 1
        
        return items
    
    def _parse_entry(
        self, 
        entry, 
        channel_name: str, 
        keywords: List[str], 
        ns: dict
    ) -> NewsItem:
        """解析單一影片 entry"""
        # 取得標題
        title_elem = entry.find("atom:title", ns)
        title = title_elem.text if title_elem is not None else ""
        
        # 取得影片連結
        link_elem = entry.find("atom:link", ns)
        url = link_elem.get("href", "") if link_elem is not None else ""
        
        # 取得影片 ID
        video_id_elem = entry.find("{http://www.youtube.com/xml/schemas/2015}videoId")
        video_id = video_id_elem.text if video_id_elem is not None else ""
        
        # 取得描述與統計數據（media:group）
        media_group = entry.find("media:group", ns)
        description = ""
        views = 0
        likes = 0
        
        if media_group is not None:
            # 描述
            desc_elem = media_group.find("media:description", ns)
            if desc_elem is not None and desc_elem.text:
                description = desc_elem.text[:200]
                if len(desc_elem.text) > 200:
                    description += "..."
            
            # 社群統計（觀看數、評分）
            community = media_group.find("media:community", ns)
            if community is not None:
                # 觀看數
                stats_elem = community.find("media:statistics", ns)
                if stats_elem is not None:
                    views = int(stats_elem.get("views", 0))
                
                # 評分數（按讚）
                rating_elem = community.find("media:starRating", ns)
                if rating_elem is not None:
                    likes = int(rating_elem.get("count", 0))
        
        # 取得發布時間
        published_elem = entry.find("atom:published", ns)
        try:
            if published_elem is not None and published_elem.text:
                pub_text = published_elem.text.replace("Z", "+00:00")
                published_at = datetime.fromisoformat(pub_text)
            else:
                published_at = datetime.now()
        except:
            published_at = datetime.now()
        
        # 檢查相關性（標題或描述包含關鍵字）
        text_to_check = f"{title} {description}"
        if not self.is_relevant(text_to_check, keywords):
            return None
        
        # 計算熱度分數（觀看數 / 1000 + 按讚數 / 10）
        hot_score = self._calculate_hot_score(views, likes)
        
        # 產生唯一 ID
        unique_id = f"yt_{video_id}" if video_id else f"yt_{hashlib.md5(url.encode()).hexdigest()[:12]}"
        
        # 格式化觀看數顯示
        views_display = self._format_views(views)
        
        return NewsItem(
            source=f"youtube:{channel_name}",
            title=title.strip(),
            url=url.strip(),
            description=f"👁 {views_display} | 👍 {likes:,}" if views > 0 else description.strip(),
            author=channel_name,
            published_at=published_at,
            unique_id=unique_id,
            hot_score=hot_score,
            extra_data={
                "video_id": video_id,
                "channel_id": config.YOUTUBE_CHANNELS.get(channel_name, ""),
                "views": views,
                "likes": likes,
            }
        )
    
    def _calculate_hot_score(self, views: int, likes: int) -> int:
        """計算標準化熱度分數（對數縮放）"""
        return calculate_normalized_score(
            primary_value=views,
            secondary_value=likes,
            primary_weight=12.0,   # 降低觀看數權重
            secondary_weight=8.0,  # 降低按讚數權重
            base_score=10
        )
    
    def _format_views(self, views: int) -> str:
        """格式化觀看數顯示"""
        if views >= 1_000_000:
            return f"{views / 1_000_000:.1f}M"
        elif views >= 1_000:
            return f"{views / 1_000:.1f}K"
        else:
            return str(views)
