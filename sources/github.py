# -*- coding: utf-8 -*-
"""
GitHub Trending 資料來源
抓取 GitHub 上熱門的 AI 相關專案，無需 API
"""

import re
import requests
from datetime import datetime
from typing import List

from .base import BaseSource, NewsItem, calculate_normalized_score

# GitHub 不過濾關鍵字，因為 Trending 本身就是熱門專案
SKIP_KEYWORD_FILTER = True


class GithubSource(BaseSource):
    """GitHub Trending 資料抓取器"""
    
    TRENDING_URL = "https://github.com/trending"
    
    def __init__(self):
        super().__init__()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        })
    
    def fetch(self, keywords: List[str], limit: int = 25) -> List[NewsItem]:
        """
        抓取 GitHub Trending 專案
        
        Args:
            keywords: 要過濾的關鍵字列表
            limit: 最多抓取幾個專案
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        try:
            # 抓取趨勢頁面
            response = self.session.get(self.TRENDING_URL, timeout=15)
            response.raise_for_status()
            html = response.text
            
            # 匹配每個 article 區塊
            article_pattern = r'<article class="Box-row">(.*?)</article>'
            articles = re.findall(article_pattern, html, re.DOTALL)
            
            for article in articles[:limit]:
                try:
                    # 提取 repo 路徑 - 從 h2 中的 a href 提取
                    # 格式: href="/owner/repo"
                    path_pattern = r'<h2[^>]*>.*?<a[^>]*href="(/[^/]+/[^"]+)"[^>]*>'
                    path_match = re.search(path_pattern, article, re.DOTALL)
                    if not path_match:
                        continue
                    
                    repo_path = path_match.group(1).strip()
                    
                    # 清理路徑（移除可能的尾部斜線或其他字符）
                    repo_path = repo_path.split('"')[0]
                    
                    # 取得專案名稱
                    parts = repo_path.strip('/').split('/')
                    if len(parts) != 2:
                        continue
                    owner, repo_name = parts
                    full_name = f"{owner}/{repo_name}"
                    
                    # 提取描述
                    desc_pattern = r'<p[^>]*class="[^"]*col-9[^"]*"[^>]*>(.*?)</p>'
                    desc_match = re.search(desc_pattern, article, re.DOTALL)
                    description = ""
                    if desc_match:
                        description = re.sub(r'<[^>]+>', '', desc_match.group(1)).strip()
                    
                    # 提取 stars 數量
                    # 格式: <a href="/owner/repo/stargazers" ...>數字</a>
                    stars_pattern = r'href="[^"]+/stargazers"[^>]*>.*?(\d[\d,]*)'
                    stars_match = re.search(stars_pattern, article, re.DOTALL)
                    total_stars = 0
                    if stars_match:
                        stars_str = stars_match.group(1).replace(",", "")
                        total_stars = int(stars_str)
                    
                    # 提取今日 stars（如果有）
                    today_stars_pattern = r'(\d[\d,]*)\s*stars?\s+today'
                    today_match = re.search(today_stars_pattern, article, re.IGNORECASE)
                    stars_today = 0
                    if today_match:
                        stars_today = int(today_match.group(1).replace(",", ""))
                    
                    # 標準化熱度計算
                    hot_score = calculate_normalized_score(
                        primary_value=stars_today if stars_today > 0 else total_stars // 10,
                        secondary_value=0,
                        primary_weight=30.0,
                        base_score=20
                    )
                    
                    # 檢查相關性（可選，GitHub Trending 通常都是熱門專案）
                    text_to_check = f"{full_name} {description}"
                    if not SKIP_KEYWORD_FILTER and not self.is_relevant(text_to_check, keywords):
                        continue
                    
                    item = NewsItem(
                        source="github",
                        title=f"🔥 {full_name}",
                        url=f"https://github.com{repo_path}",
                        description=description[:200] if description else "Trending on GitHub",
                        author=owner,
                        published_at=datetime.now(),
                        unique_id=f"gh_{full_name.replace('/', '_')}_{datetime.now().strftime('%Y%m%d')}",
                        hot_score=hot_score,
                        extra_data={
                            "repo": full_name, 
                            "stars_today": stars_today,
                            "total_stars": total_stars,
                        }
                    )
                    items.append(item)
                    
                except Exception as e:
                    print(f"    解析專案失敗: {e}")
                    continue
            
        except Exception as e:
            print(f"  ✗ GitHub Trending 錯誤: {e}")
        
        # 按熱門度排序
        items.sort(key=lambda x: x.hot_score, reverse=True)
        return items
