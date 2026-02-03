# -*- coding: utf-8 -*-
"""
通知模組 - Email 通知（可選用）
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List
from collections import defaultdict


def generate_chinese_summary(items: List[dict]) -> str:
    """
    產生繁體中文總結
    
    Args:
        items: 新聞項目列表
        
    Returns:
        繁體中文摘要字串
    """
    if not items:
        return "本次沒有發現新的 AI 相關資訊。"
    
    # 按來源分類
    by_source = defaultdict(list)
    for item in items:
        source = item.get("source", "unknown")
        # 簡化來源名稱
        if source.startswith("rss:"):
            source = "科技媒體"
        elif source == "hackernews":
            source = "Hacker News"
        elif source == "github":
            source = "GitHub"
        elif source == "producthunt":
            source = "Product Hunt"
        elif source == "arxiv":
            source = "學術論文"
        by_source[source].append(item)
    
    # 產生摘要
    lines = []
    lines.append(f"📊 本次共發現 {len(items)} 則 AI 相關新資訊")
    lines.append("")
    
    # 各來源統計
    lines.append("📌 來源分布：")
    for source, source_items in by_source.items():
        lines.append(f"   • {source}：{len(source_items)} 則")
    lines.append("")
    
    # 精選內容（每個來源選 1-2 則）
    lines.append("⭐ 精選內容：")
    for source, source_items in by_source.items():
        for item in source_items[:2]:
            title = item.get("title", "")[:50]
            # 移除 emoji 前綴
            title = title.lstrip("🔥🚀📄 ")
            lines.append(f"   • [{source}] {title}")
    lines.append("")
    
    # 建議
    lines.append("💡 建議：")
    if "GitHub" in by_source:
        lines.append("   • 有新的熱門開源專案，可以關注技術趨勢")
    if "學術論文" in by_source:
        lines.append("   • 有新的研究論文發布，適合深入了解技術原理")
    if "Product Hunt" in by_source:
        lines.append("   • 有新的 AI 產品上線，可以試用看看")
    if "科技媒體" in by_source or "Hacker News" in by_source:
        lines.append("   • 有產業新聞報導，建議追蹤最新動態")
    
    return "\n".join(lines)


class EmailNotifier:
    """Email 通知器"""
    
    def __init__(self, config: dict):
        self.smtp_server = config.get("smtp_server", "smtp.gmail.com")
        self.smtp_port = config.get("smtp_port", 587)
        self.sender_email = config.get("sender_email")
        self.sender_password = config.get("sender_password")
        self.recipient_email = config.get("recipient_email")
        self.enabled = all([self.sender_email, self.sender_password, self.recipient_email])
    
    def send(self, items: List[dict]) -> bool:
        """
        發送新知通知
        
        Args:
            items: 新聞項目列表（字典格式）
            
        Returns:
            是否發送成功
        """
        if not self.enabled:
            print("  ⚠ Email 未設定，跳過通知")
            return False
        
        if not items:
            return True
        
        try:
            # 建立郵件
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"🤖 AI 科技新知通知 - {len(items)} 則新資訊 ({datetime.now().strftime('%Y-%m-%d %H:%M')})"
            msg["From"] = self.sender_email
            msg["To"] = self.recipient_email
            
            # 建立 HTML 內容
            html_content = self._build_html(items)
            text_content = self._build_text(items)
            
            msg.attach(MIMEText(text_content, "plain", "utf-8"))
            msg.attach(MIMEText(html_content, "html", "utf-8"))
            
            # 發送
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            
            print(f"  ✓ Email 已發送至 {self.recipient_email}")
            return True
            
        except Exception as e:
            print(f"  ✗ Email 發送失敗: {e}")
            return False
    
    def _build_html(self, items: List[dict]) -> str:
        """建立 HTML 格式郵件"""
        # 產生中文摘要
        chinese_summary = generate_chinese_summary(items)
        summary_html = chinese_summary.replace("\n", "<br>")
        
        items_html = ""
        for item in items[:20]:  # 最多顯示 20 則
            hot_score = item.get('hot_score', 0)
            items_html += f'''
            <div style="margin-bottom: 20px; padding: 15px; border-left: 4px solid #007bff; background: #f8f9fa;">
                <h3 style="margin: 0 0 10px 0;">
                    <a href="{item['url']}" style="color: #007bff; text-decoration: none;">
                        {item['title']}
                    </a>
                    <span style="background: #ff6b6b; color: white; padding: 2px 8px; border-radius: 10px; font-size: 12px; margin-left: 10px;">
                        🔥 {hot_score}
                    </span>
                </h3>
                <p style="color: #666; margin: 5px 0;">{item.get('description', '')[:200]}</p>
                <small style="color: #999;">
                    來源: {item['source']} | 作者: {item.get('author', 'N/A')}
                </small>
            </div>
            '''
        
        return f'''
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
        </head>
        <body style="font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px;">
            <h1 style="color: #333;">🤖 AI 科技日報</h1>
            
            <!-- 繁體中文總結 -->
            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                        color: white; padding: 20px; border-radius: 10px; margin-bottom: 30px;">
                <h2 style="margin-top: 0;">📋 本期總結</h2>
                <div style="font-size: 14px; line-height: 1.8;">
                    {summary_html}
                </div>
            </div>
            
            <h2 style="color: #333;">📰 熱門內容（共 {len(items)} 則）</h2>
            {items_html}
            
            <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
            <p style="color: #999; font-size: 12px; text-align: center;">
                此郵件由 TechNews 系統自動發送 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            </p>
        </body>
        </html>
        '''
    
    def _build_text(self, items: List[dict]) -> str:
        """建立純文字格式郵件"""
        lines = [f"🤖 AI 科技新知 - 發現 {len(items)} 則新資訊\n", "=" * 50, ""]
        
        for i, item in enumerate(items, 1):
            lines.append(f"{i}. {item['title']}")
            lines.append(f"   連結: {item['url']}")
            lines.append(f"   來源: {item['source']} | 作者: {item.get('author', 'N/A')}")
            lines.append("")
        
        lines.append("=" * 50)
        lines.append(f"發送時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return "\n".join(lines)
    
    def send_daily_report(self, items: List[dict], ai_summary: str = "") -> bool:
        """
        發送每日報告郵件
        
        Args:
            items: 新聞項目列表（已按熱門度排序）
            ai_summary: AI 產生的摘要
            
        Returns:
            是否發送成功
        """
        if not self.enabled:
            print("  ⚠ Email 未設定，請檢查 .env 檔案")
            return False
        
        if not items:
            print("  ⚠ 沒有內容可發送")
            return False
        
        try:
            msg = MIMEMultipart("alternative")
            today = datetime.now().strftime('%Y-%m-%d')
            msg["Subject"] = f"🤖 AI 科技日報 - {today}（{len(items)} 則熱門資訊）"
            msg["From"] = self.sender_email
            msg["To"] = self.recipient_email
            
            # 建立郵件內容
            html_content = self._build_daily_html(items, ai_summary)
            text_content = self._build_daily_text(items, ai_summary)
            
            msg.attach(MIMEText(text_content, "plain", "utf-8"))
            msg.attach(MIMEText(html_content, "html", "utf-8"))
            
            # 發送
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            
            print(f"  ✓ 每日報告已發送至 {self.recipient_email}")
            return True
            
        except Exception as e:
            print(f"  ✗ Email 發送失敗: {e}")
            return False
    
    def _build_daily_html(self, items: List[dict], ai_summary: str) -> str:
        """建立每日報告 HTML 郵件"""
        # Top 10 熱門項目
        top_items_html = ""
        for i, item in enumerate(items[:10], 1):
            hot_score = item.get('hot_score', 0)
            desc = item.get('description', '')[:150]
            top_items_html += f'''
            <div style="margin-bottom: 15px; padding: 15px; border-left: 4px solid #007bff; background: #f8f9fa; border-radius: 5px;">
                <h3 style="margin: 0 0 8px 0; font-size: 16px;">
                    <span style="color: #666;">#{i}</span>
                    <a href="{item['url']}" style="color: #007bff; text-decoration: none;">
                        {item['title'][:80]}
                    </a>
                    <span style="background: #ff6b6b; color: white; padding: 2px 8px; border-radius: 10px; font-size: 11px; margin-left: 8px;">
                        🔥 {hot_score}
                    </span>
                </h3>
                <p style="color: #666; margin: 5px 0; font-size: 13px;">{desc}</p>
                <small style="color: #999;">來源: {item['source']}</small>
            </div>
            '''
        
        # AI 摘要 HTML
        ai_summary_html = ai_summary.replace("\n", "<br>") if ai_summary else "（AI 摘要不可用）"
        
        return f'''
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
        </head>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; max-width: 700px; margin: 0 auto; padding: 20px; background: #f5f5f5;">
            <div style="background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                <h1 style="color: #333; margin-top: 0; border-bottom: 2px solid #007bff; padding-bottom: 10px;">
                    🤖 AI 科技日報
                </h1>
                <p style="color: #666;">
                    {datetime.now().strftime('%Y年%m月%d日')} | 共 {len(items)} 則熱門資訊
                </p>
                
                <!-- AI 摘要 -->
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            color: white; padding: 20px; border-radius: 10px; margin: 20px 0;">
                    <h2 style="margin-top: 0; font-size: 18px;">📝 AI 摘要</h2>
                    <div style="font-size: 14px; line-height: 1.8;">
                        {ai_summary_html}
                    </div>
                </div>
                
                <!-- Top 10 -->
                <h2 style="color: #333; font-size: 18px;">🔥 熱門精選 Top 10</h2>
                {top_items_html}
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                <p style="color: #999; font-size: 12px; text-align: center;">
                    此郵件由 TechNews 系統自動發送<br>
                    {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                </p>
            </div>
        </body>
        </html>
        '''
    
    def _build_daily_text(self, items: List[dict], ai_summary: str) -> str:
        """建立每日報告純文字郵件"""
        lines = []
        lines.append(f"🤖 AI 科技日報 - {datetime.now().strftime('%Y-%m-%d')}")
        lines.append("=" * 50)
        lines.append(f"共 {len(items)} 則熱門資訊\n")
        
        lines.append("📝 AI 摘要：")
        lines.append("-" * 30)
        lines.append(ai_summary if ai_summary else "（AI 摘要不可用）")
        lines.append("")
        
        lines.append("🔥 熱門精選 Top 10：")
        lines.append("-" * 30)
        for i, item in enumerate(items[:10], 1):
            hot_score = item.get('hot_score', 0)
            lines.append(f"{i}. [{item['source']}] {item['title'][:60]}")
            lines.append(f"   熱度: {hot_score} | {item['url']}")
            lines.append("")
        
        lines.append("=" * 50)
        lines.append(f"發送時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return "\n".join(lines)


class ConsoleNotifier:
    """終端機通知器（用於測試）"""
    
    def send(self, items: List[dict]) -> bool:
        """在終端機顯示通知"""
        if not items:
            print("  沒有新項目")
            return True
        
        print(f"\n{'='*60}")
        print(f"  🆕 發現 {len(items)} 則新的 AI 相關資訊！")
        print(f"{'='*60}\n")
        
        for i, item in enumerate(items, 1):
            print(f"  [{i}] {item['title']}")
            print(f"      🔗 {item['url']}")
            print(f"      📌 {item['source']} | 👤 {item.get('author', 'N/A')}")
            print()
        
        # 顯示中文摘要
        print(f"{'='*60}")
        print("  📋 繁體中文總結")
        print(f"{'='*60}")
        summary = generate_chinese_summary(items)
        for line in summary.split("\n"):
            print(f"  {line}")
        print()
        
        return True
