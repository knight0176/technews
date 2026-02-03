# -*- coding: utf-8 -*-
"""
資料來源抽象基類
所有平台都必須繼承此類別並實作 fetch() 方法
"""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


def calculate_normalized_score(
    primary_value: int = 0,
    secondary_value: int = 0,
    primary_weight: float = 25.0,
    secondary_weight: float = 15.0,
    base_score: int = 10,
    max_score: int = 150
) -> int:
    """
    統一的熱度分數計算（對數縮放）
    
    讓不同來源的分數落在相近範圍（10~150）
    
    Args:
        primary_value: 主要指標（如 views, score, stars）
        secondary_value: 次要指標（如 likes, comments）
        primary_weight: 主要指標權重
        secondary_weight: 次要指標權重
        base_score: 基礎分數
        max_score: 最高分數上限
        
    Returns:
        標準化後的熱度分數
    """
    score = base_score
    
    if primary_value > 0:
        score += math.log10(primary_value + 1) * primary_weight
    
    if secondary_value > 0:
        score += math.log10(secondary_value + 1) * secondary_weight
    
    return min(int(score), max_score)


@dataclass
class NewsItem:
    """新聞/資訊項目的資料結構"""
    source: str              # 來源平台名稱
    title: str               # 標題
    url: str                 # 連結
    description: str         # 描述/摘要
    author: str              # 作者/頻道名稱
    published_at: datetime   # 發布時間
    unique_id: str           # 平台上的唯一識別碼
    hot_score: int = 0       # 熱門度分數（用於排序）
    extra_data: Optional[dict] = None  # 額外資料（如觀看數、按讚數等）

    def to_dict(self) -> dict:
        """轉換為字典格式"""
        return {
            "source": self.source,
            "title": self.title,
            "url": self.url,
            "description": self.description,
            "author": self.author,
            "published_at": self.published_at.isoformat(),
            "unique_id": self.unique_id,
            "hot_score": self.hot_score,
            "extra_data": self.extra_data,
        }


class BaseSource(ABC):
    """
    資料來源抽象基類
    
    要新增平台，只需：
    1. 在 sources/ 資料夾建立新檔案（如 threads.py）
    2. 繼承 BaseSource 類別
    3. 實作 fetch() 方法
    4. 在 config.py 的 ENABLED_SOURCES 加入平台名稱
    """
    
    def __init__(self):
        self.name = self.__class__.__name__.replace("Source", "").lower()
    
    @abstractmethod
    def fetch(self, keywords: List[str]) -> List[NewsItem]:
        """
        抓取資料的主要方法
        
        Args:
            keywords: 要搜尋的關鍵字列表
            
        Returns:
            NewsItem 物件列表
        """
        pass
    
    def is_relevant(self, text: str, keywords: List[str]) -> bool:
        """
        檢查文字是否包含任何關鍵字
        
        Args:
            text: 要檢查的文字
            keywords: 關鍵字列表
            
        Returns:
            是否相關
        """
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in keywords)
    
    def __repr__(self):
        return f"<{self.__class__.__name__}>"
