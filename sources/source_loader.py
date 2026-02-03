# -*- coding: utf-8 -*-
"""
資料來源載入器
自動載入所有啟用的平台模組
"""

import importlib
import os
from typing import Dict, List, Type

from .base import BaseSource


class SourceLoader:
    """
    動態載入資料來源的類別
    
    使用方式：
        loader = SourceLoader()
        sources = loader.load_sources(["youtube", "hackernews"])
        
        for source in sources.values():
            items = source.fetch(keywords)
    """
    
    def __init__(self):
        self.sources_dir = os.path.dirname(__file__)
        self._registry: Dict[str, Type[BaseSource]] = {}
        self._discover_sources()
    
    def _discover_sources(self):
        """自動發現並註冊所有資料來源"""
        for filename in os.listdir(self.sources_dir):
            if filename.endswith(".py") and not filename.startswith("_"):
                if filename in ["base.py", "source_loader.py"]:
                    continue
                    
                module_name = filename[:-3]  # 移除 .py
                try:
                    module = importlib.import_module(f".{module_name}", package="sources")
                    
                    # 尋找繼承自 BaseSource 的類別
                    for attr_name in dir(module):
                        attr = getattr(module, attr_name)
                        if (isinstance(attr, type) and 
                            issubclass(attr, BaseSource) and 
                            attr is not BaseSource):
                            source_name = module_name.replace("_source", "")
                            self._registry[source_name] = attr
                            print(f"  ✓ 已註冊資料來源: {source_name}")
                            
                except Exception as e:
                    print(f"  ✗ 載入 {module_name} 失敗: {e}")
    
    def load_sources(self, enabled_list: List[str]) -> Dict[str, BaseSource]:
        """
        載入指定的資料來源
        
        Args:
            enabled_list: 要啟用的平台名稱列表
            
        Returns:
            平台名稱 -> 實例 的字典
        """
        loaded = {}
        for name in enabled_list:
            if name in self._registry:
                loaded[name] = self._registry[name]()
            else:
                print(f"  ⚠ 找不到資料來源: {name}")
        return loaded
    
    def list_available(self) -> List[str]:
        """列出所有可用的資料來源"""
        return list(self._registry.keys())
    
    def get_source_template(self) -> str:
        """取得新平台的程式碼模板"""
        return '''# -*- coding: utf-8 -*-
"""
[平台名稱] 資料來源
"""

from datetime import datetime
from typing import List

from .base import BaseSource, NewsItem


class [PlatformName]Source(BaseSource):
    """[平台名稱] 資料抓取器"""
    
    def __init__(self):
        super().__init__()
        # 在此初始化 API 客戶端或設定
    
    def fetch(self, keywords: List[str]) -> List[NewsItem]:
        """
        抓取 [平台名稱] 的資料
        
        Args:
            keywords: 要搜尋的關鍵字列表
            
        Returns:
            NewsItem 物件列表
        """
        items = []
        
        # TODO: 實作抓取邏輯
        # 1. 呼叫 API 或爬取網頁
        # 2. 解析回應資料
        # 3. 使用 self.is_relevant() 過濾相關內容
        # 4. 建立 NewsItem 物件並加入 items
        
        return items
'''
