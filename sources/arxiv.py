# -*- coding: utf-8 -*-
"""
arXiv 資料來源
抓取最新的 AI 相關學術論文，官方免費 API
"""

import xml.etree.ElementTree as ET
import requests
from datetime import datetime
from typing import List
import urllib.parse

from .base import BaseSource, NewsItem


class ArxivSource(BaseSource):
    """arXiv 論文資料抓取器"""
    
    API_BASE = "http://export.arxiv.org/api/query"
    
    # AI 相關的 arXiv 分類
    CATEGORIES = [
        "cs.AI",   # Artificial Intelligence
        "cs.LG",   # Machine Learning
        "cs.CL",   # Computation and Language (NLP)
        "cs.CV",   # Computer Vision
        "cs.NE",   # Neural and Evolutionary Computing
    ]
    
    def __init__(self):
        super().__init__()
        self.session = requests.Session()
    
    def fetch(self, keywords: List[str], limit: int = 20) -> List[NewsItem]:
        """
        抓取 arXiv 最新 AI 論文
        
        Args:
            keywords: 關鍵字列表（此來源主要使用分類過濾）
            limit: 最多抓取幾篇
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        try:
            # 建立查詢
            cat_query = " OR ".join([f"cat:{cat}" for cat in self.CATEGORIES])
            
            params = {
                "search_query": cat_query,
                "start": 0,
                "max_results": limit,
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
            
            response = self.session.get(self.API_BASE, params=params, timeout=15)
            response.raise_for_status()
            
            # 解析 Atom XML
            root = ET.fromstring(response.content)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            
            for entry in root.findall("atom:entry", ns):
                try:
                    title = entry.find("atom:title", ns).text.strip().replace("\n", " ")
                    
                    # 取得連結
                    link = ""
                    for link_elem in entry.findall("atom:link", ns):
                        if link_elem.get("type") == "text/html":
                            link = link_elem.get("href")
                            break
                    if not link:
                        link = entry.find("atom:id", ns).text
                    
                    # 取得摘要
                    summary = entry.find("atom:summary", ns).text.strip()[:300].replace("\n", " ")
                    
                    # 取得作者
                    authors = entry.findall("atom:author/atom:name", ns)
                    author = authors[0].text if authors else "Unknown"
                    if len(authors) > 1:
                        author += f" 等 {len(authors)} 人"
                    
                    # 取得發布時間
                    published = entry.find("atom:published", ns).text
                    published_at = datetime.fromisoformat(published.replace("Z", "+00:00"))
                    
                    # 取得 arXiv ID
                    arxiv_id = entry.find("atom:id", ns).text.split("/abs/")[-1]
                    
                    item = NewsItem(
                        source="arxiv",
                        title=f"📄 {title}",
                        url=link,
                        description=summary,
                        author=author,
                        published_at=published_at,
                        unique_id=f"arxiv_{arxiv_id.replace('/', '_')}",
                        hot_score=30,  # 學術論文給予固定分數（標準化後）
                    )
                    items.append(item)
                    
                except Exception as e:
                    continue
            
        except Exception as e:
            print(f"  ✗ arXiv API 錯誤: {e}")
        
        return items
