# -*- coding: utf-8 -*-
"""
Hacker News 資料來源
使用官方免費 API，無需申請 key
"""

import time
import requests
from datetime import datetime
from typing import List

import config
from .base import BaseSource, NewsItem, calculate_normalized_score

# 熱門度門檻設定（原始 score，非標準化分數）
MIN_RAW_SCORE = 30


class HackernewsSource(BaseSource):
    """Hacker News 資料抓取器"""
    
    API_BASE = "https://hacker-news.firebaseio.com/v0"
    
    def __init__(self):
        super().__init__()
        self.session = requests.Session()
    
    def _calculate_hot_score(self, score: int, comments: int) -> int:
        """計算標準化熱度分數（對數縮放）"""
        return calculate_normalized_score(
            primary_value=score,
            secondary_value=comments,
            primary_weight=25.0,
            secondary_weight=15.0,
            base_score=10
        )
    
    def fetch(self, keywords: List[str], limit: int = 50) -> List[NewsItem]:
        """
        抓取 Hacker News 最新文章
        
        Args:
            keywords: 要過濾的關鍵字列表
            limit: 最多抓取幾篇（增加以確保過濾後有足夠內容）
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        try:
            # 取得最新文章 ID 列表（改用 topstories 取得熱門文章）
            response = self.session.get(f"{self.API_BASE}/topstories.json", timeout=10)
            response.raise_for_status()
            story_ids = response.json()[:limit]
            
            for i, story_id in enumerate(story_ids):
                try:
                    # 請求間延遲（第一個不用等）
                    if i > 0:
                        time.sleep(config.RATE_LIMIT.get("between_requests", 0.3))
                    
                    # 取得文章詳情
                    detail_resp = self.session.get(
                        f"{self.API_BASE}/item/{story_id}.json", 
                        timeout=10
                    )
                    detail_resp.raise_for_status()
                    story = detail_resp.json()
                    
                    if not story or story.get("type") != "story":
                        continue
                    
                    title = story.get("title", "")
                    url = story.get("url", f"https://news.ycombinator.com/item?id={story_id}")
                    score = story.get("score", 0)
                    comments = story.get("descendants", 0)
                    
                    # 計算熱門度
                    hot_score = self._calculate_hot_score(score, comments)
                    
                    # 過濾低熱門度內容（用原始 score 判斷）
                    if score < MIN_RAW_SCORE:
                        continue
                    
                    # 檢查是否與關鍵字相關
                    if not self.is_relevant(title, keywords):
                        continue
                    
                    item = NewsItem(
                        source="hackernews",
                        title=title,
                        url=url,
                        description=f"🔥 Score: {score} | 💬 Comments: {comments}",
                        author=story.get("by", "unknown"),
                        published_at=datetime.fromtimestamp(story.get("time", 0)),
                        unique_id=f"hn_{story_id}",
                        hot_score=hot_score,
                        extra_data={
                            "score": score,
                            "comments": comments,
                        }
                    )
                    items.append(item)
                    
                except Exception as e:
                    print(f"    取得文章 {story_id} 失敗: {e}")
                    continue
                    
        except Exception as e:
            print(f"  ✗ Hacker News API 錯誤: {e}")
        
        # 按熱門度排序
        items.sort(key=lambda x: x.hot_score, reverse=True)
        return items
