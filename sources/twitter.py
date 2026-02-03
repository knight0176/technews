# -*- coding: utf-8 -*-
"""
Twitter/X 資料來源
透過 RSSHub 抓取，實驗性功能
公開實例大多沒配置認證，成功率較低
"""

import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List, Optional
import requests
import hashlib
import re

import config
from .base import BaseSource, NewsItem


class TwitterSource(BaseSource):
    """Twitter/X 抓取器（透過 RSSHub）"""
    
    def __init__(self):
        super().__init__()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "TechNews Bot/1.0 (RSS Reader)"
        })
        self.working_instance = None  # 快取可用的實例
        self.failed_instances = set()  # 記錄失敗的實例
    
    def fetch(self, keywords: List[str], limit_per_account: int = 5) -> List[NewsItem]:
        """
        抓取所有追蹤帳號的最新推文
        
        Args:
            keywords: 要過濾的關鍵字列表
            limit_per_account: 每個帳號最多抓取幾則
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        success_count = 0
        fail_count = 0
        
        for username in config.TWITTER_ACCOUNTS:
            try:
                account_items = self._fetch_account(username, keywords, limit_per_account)
                if account_items:
                    items.extend(account_items)
                    print(f"      ✓ @{username}: {len(account_items)} 則")
                    success_count += 1
                else:
                    # 沒有內容但沒報錯，可能是實例沒配置認證
                    fail_count += 1
            except Exception as e:
                print(f"      ✗ @{username}: {e}")
                fail_count += 1
        
        # 如果全部失敗，給出提示
        if success_count == 0 and fail_count > 0:
            print(f"      ⚠ Twitter 抓取失敗，公開實例可能沒有配置認證")
        
        # 按發布時間排序
        items.sort(key=lambda x: x.published_at, reverse=True)
        return items
    
    def _fetch_account(
        self, 
        username: str, 
        keywords: List[str], 
        limit: int
    ) -> List[NewsItem]:
        """抓取單一帳號的推文"""
        route = f"/twitter/user/{username}"
        
        # 嘗試各個 RSSHub 實例
        rss_content = self._fetch_from_rsshub(route)
        if not rss_content:
            return []
        
        return self._parse_rss(rss_content, username, keywords, limit)
    
    def _fetch_from_rsshub(self, route: str) -> Optional[str]:
        """從 RSSHub 實例抓取 RSS，支援多實例備援"""
        # 建立實例優先順序：可用的 > 未嘗試的 > 失敗的
        instances = []
        
        # 優先使用已知可用的實例
        if self.working_instance:
            instances.append(self.working_instance)
        
        # 加入其他實例
        for inst in config.RSSHUB_INSTANCES:
            if inst not in instances and inst not in self.failed_instances:
                instances.append(inst)
        
        for instance in instances:
            try:
                url = f"{instance}{route}"
                response = self.session.get(url, timeout=20)
                
                # 檢查是否為有效 RSS（不是錯誤頁面）
                if response.status_code == 200:
                    content = response.text
                    # 簡單檢查是否為 RSS/XML 格式
                    if '<rss' in content or '<feed' in content or '<?xml' in content:
                        # 檢查是否包含錯誤訊息
                        if 'Error' not in content[:500] and 'error' not in content[:200].lower():
                            self.working_instance = instance
                            return content
                
                # 如果回傳錯誤，標記此實例
                self.failed_instances.add(instance)
                    
            except requests.Timeout:
                self.failed_instances.add(instance)
                continue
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
        if not entries:
            # 嘗試 Atom 格式
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            entries = root.findall(".//atom:entry", ns)
        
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
        """解析單一推文"""
        # 取得標題（推文內容）
        title_elem = entry.find("title")
        if title_elem is None:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            title_elem = entry.find("atom:title", ns)
        
        title = title_elem.text if title_elem is not None and title_elem.text else ""
        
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
            desc_elem = entry.find("atom:content", ns)
        
        description = ""
        if desc_elem is not None and desc_elem.text:
            # 移除 HTML 標籤
            description = re.sub(r'<[^>]+>', '', desc_elem.text)[:280]
        
        # 取得發布時間
        pub_date = entry.find("pubDate")
        if pub_date is None:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            pub_date = entry.find("atom:published", ns)
        
        try:
            if pub_date is not None and pub_date.text:
                from email.utils import parsedate_to_datetime
                try:
                    published_at = parsedate_to_datetime(pub_date.text)
                except:
                    # 嘗試 ISO 格式
                    pub_text = pub_date.text.replace("Z", "+00:00")
                    published_at = datetime.fromisoformat(pub_text)
            else:
                published_at = datetime.now()
        except:
            published_at = datetime.now()
        
        # 追蹤的帳號都是 AI 相關，放寬過濾
        # 如需嚴格過濾可取消註解
        # text_to_check = f"{title} {description}"
        # if not self.is_relevant(text_to_check, keywords):
        #     return None
        
        # 產生唯一 ID
        if url:
            unique_id = f"tw_{hashlib.md5(url.encode()).hexdigest()[:12]}"
        else:
            unique_id = f"tw_{username}_{hashlib.md5(title.encode()).hexdigest()[:8]}"
        
        # 清理標題（推文可能很長）
        display_title = title[:100] + "..." if len(title) > 100 else title
        
        return NewsItem(
            source=f"twitter:@{username}",
            title=display_title.strip(),
            url=url.strip(),
            description=description.strip() if description != title else "",
            author=f"@{username}",
            published_at=published_at,
            unique_id=unique_id,
            hot_score=35,  # Twitter 給予固定分數（標準化後）
            extra_data={
                "username": username,
                "via": "rsshub",
                "full_text": title,
            }
        )
