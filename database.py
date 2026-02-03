# -*- coding: utf-8 -*-
"""
資料庫模組 - 使用 SQLite 儲存與去重
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Optional
from contextlib import contextmanager

from sources.base import NewsItem


class Database:
    """SQLite 資料庫管理類別"""
    
    def __init__(self, db_path: str = "data/technews.db"):
        self.db_path = db_path
        self._ensure_directory()
        self._init_db()
    
    def _ensure_directory(self):
        """確保資料庫目錄存在"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
    
    @contextmanager
    def _get_connection(self):
        """取得資料庫連線"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _init_db(self):
        """初始化資料庫表格"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS news_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    unique_id TEXT UNIQUE NOT NULL,
                    source TEXT NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT,
                    description TEXT,
                    author TEXT,
                    published_at TEXT,
                    fetched_at TEXT NOT NULL,
                    notified INTEGER DEFAULT 0,
                    hot_score INTEGER DEFAULT 0
                )
            ''')
            
            # 升級舊資料庫：新增 hot_score 欄位（如果不存在）
            try:
                cursor.execute("ALTER TABLE news_items ADD COLUMN hot_score INTEGER DEFAULT 0")
            except sqlite3.OperationalError:
                pass  # 欄位已存在
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_unique_id ON news_items(unique_id)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_fetched_at ON news_items(fetched_at)
            ''')
            conn.commit()
    
    def exists(self, unique_id: str) -> bool:
        """檢查項目是否已存在"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM news_items WHERE unique_id = ?", (unique_id,))
            return cursor.fetchone() is not None
    
    def save_item(self, item: NewsItem) -> bool:
        """
        儲存新項目（如果不存在）
        
        Returns:
            True 如果是新項目並儲存成功，False 如果已存在
        """
        if self.exists(item.unique_id):
            return False
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO news_items 
                    (unique_id, source, title, url, description, author, published_at, fetched_at, hot_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    item.unique_id,
                    item.source,
                    item.title,
                    item.url,
                    item.description,
                    item.author,
                    item.published_at.isoformat(),
                    datetime.now().isoformat(),
                    item.hot_score,
                ))
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                return False
    
    def save_items(self, items: List[NewsItem]) -> List[NewsItem]:
        """
        批次儲存項目
        
        Returns:
            成功儲存的新項目列表
        """
        new_items = []
        for item in items:
            if self.save_item(item):
                new_items.append(item)
        return new_items
    
    def get_unnotified(self) -> List[dict]:
        """取得尚未通知的項目（按熱門度排序）"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM news_items 
                WHERE notified = 0 
                ORDER BY hot_score DESC, fetched_at DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]
    
    def get_today_items(self, min_hot_score: int = 0) -> List[dict]:
        """取得今日的項目（按熱門度排序）"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            today = datetime.now().strftime('%Y-%m-%d')
            cursor.execute('''
                SELECT * FROM news_items 
                WHERE fetched_at LIKE ? AND hot_score >= ?
                ORDER BY hot_score DESC, fetched_at DESC
            ''', (f"{today}%", min_hot_score))
            return [dict(row) for row in cursor.fetchall()]
    
    def mark_notified(self, unique_ids: List[str]):
        """標記項目為已通知"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            placeholders = ",".join(["?" for _ in unique_ids])
            cursor.execute(f'''
                UPDATE news_items SET notified = 1 
                WHERE unique_id IN ({placeholders})
            ''', unique_ids)
            conn.commit()
    
    def get_stats(self) -> dict:
        """取得統計資訊"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as total FROM news_items")
            total = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) as pending FROM news_items WHERE notified = 0")
            pending = cursor.fetchone()["pending"]
            cursor.execute("SELECT source, COUNT(*) as count FROM news_items GROUP BY source")
            by_source = {row["source"]: row["count"] for row in cursor.fetchall()}
            
            return {
                "total": total,
                "pending_notification": pending,
                "by_source": by_source,
            }
