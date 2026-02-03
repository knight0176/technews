# -*- coding: utf-8 -*-
"""
TechNews MVP - 主程式
科技新知追蹤系統
"""

import sys
import time
import io
import random
from datetime import datetime

# 修復 Windows 終端機 Unicode 輸出問題
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import config
from database import Database
from sources import SourceLoader
from notifier import ConsoleNotifier, EmailNotifier
from summarizer import get_summarizer
from reporter import get_reporter


def run_once(db: Database, sources: dict, notifier, keywords: list) -> int:
    """
    執行一次抓取流程
    
    Returns:
        新發現的項目數量
    """
    all_new_items = []
    
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 開始抓取...")
    
    source_count = len(sources)
    for idx, (name, source) in enumerate(sources.items()):
        print(f"\n  📡 正在抓取: {name}")
        try:
            items = source.fetch(keywords)
            print(f"     找到 {len(items)} 則相關內容")
            
            # 儲存並過濾重複
            new_items = db.save_items(items)
            print(f"     其中 {len(new_items)} 則為新內容")
            
            all_new_items.extend([item.to_dict() for item in new_items])
            
        except Exception as e:
            print(f"     ✗ 錯誤: {e}")
            # 錯誤後延遲
            time.sleep(config.RATE_LIMIT.get("on_error", 2.0))
        
        # 來源之間的延遲（最後一個不用等）
        if idx < source_count - 1:
            delay = config.RATE_LIMIT.get("between_sources", 1.0)
            delay += random.uniform(0, 0.5)  # 加入隨機性
            time.sleep(delay)
    
    # 發送通知
    if all_new_items:
        print(f"\n📬 發送通知...")
        notifier.send(all_new_items)
        
        # 標記為已通知
        unique_ids = [item["unique_id"] for item in all_new_items]
        db.mark_notified(unique_ids)
    else:
        print("\n  沒有發現新內容")
    
    # 顯示統計
    stats = db.get_stats()
    print(f"\n📊 統計: 總計 {stats['total']} 則 | 各來源: {stats['by_source']}")
    
    return len(all_new_items)


def run_daily(db: Database, sources: dict, keywords: list, send_email: bool = False) -> int:
    """
    執行每日報告模式
    
    1. 抓取所有來源
    2. 按熱門度排序
    3. 產生 AI 摘要
    4. 輸出到 Console + 儲存 Markdown 檔案
    5. 可選：發送 Email
    
    Args:
        send_email: 是否發送 Email 報告
    
    Returns:
        發現的項目數量
    """
    all_items = []
    
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🚀 開始每日報告抓取...")
    
    # 抓取所有來源
    source_count = len(sources)
    for idx, (name, source) in enumerate(sources.items()):
        print(f"\n  📡 正在抓取: {name}")
        try:
            items = source.fetch(keywords)
            print(f"     找到 {len(items)} 則相關內容")
            
            # 儲存並過濾重複
            new_items = db.save_items(items)
            new_ids = {item.unique_id for item in new_items}
            print(f"     其中 {len(new_items)} 則為新內容")
            
            # 收集所有項目，標記是否為新內容
            for item in items:
                item_dict = item.to_dict()
                item_dict["is_new"] = item.unique_id in new_ids
                all_items.append(item_dict)
            
        except Exception as e:
            print(f"     ✗ 錯誤: {e}")
            time.sleep(config.RATE_LIMIT.get("on_error", 2.0))
        
        # 來源之間的延遲（最後一個不用等）
        if idx < source_count - 1:
            delay = config.RATE_LIMIT.get("between_sources", 1.0)
            delay += random.uniform(0, 0.5)
            time.sleep(delay)
    
    if not all_items:
        print("\n  ⚠ 沒有發現任何內容")
        return 0
    
    # 去重並按熱門度排序
    seen = set()
    unique_items = []
    for item in all_items:
        uid = item.get("unique_id")
        if uid not in seen:
            seen.add(uid)
            unique_items.append(item)
    
    unique_items.sort(key=lambda x: x.get("hot_score", 0), reverse=True)
    
    print(f"\n📊 共 {len(unique_items)} 則唯一內容，按熱門度排序完成")
    
    # 產生報告
    reporter = get_reporter()
    
    # 產生 Markdown 報告
    print("\n📝 正在產生報告...")
    report_content = reporter.generate_report(unique_items, use_ai=True)
    
    # 儲存報告
    filepath = reporter.save_report(report_content)
    print(f"  ✓ 報告已儲存至: {filepath}")
    
    # 在終端機顯示摘要
    summarizer = get_summarizer()
    ai_summary = summarizer.summarize_news(unique_items)
    reporter.print_console_report(unique_items, ai_summary)
    
    # 發送 Email（如果啟用）
    if send_email:
        print("\n📧 正在發送 Email 報告...")
        from notifier import EmailNotifier
        email_notifier = EmailNotifier(config.EMAIL_CONFIG)
        email_notifier.send_daily_report(unique_items, ai_summary)
    
    return len(unique_items)


def main():
    """主函式"""
    print("=" * 60)
    print("  🚀 TechNews MVP - 科技新知追蹤系統")
    print("=" * 60)
    
    # 初始化資料庫
    print("\n📦 初始化資料庫...")
    db = Database(config.DATABASE_PATH)
    
    # 載入資料來源
    print("\n🔌 載入資料來源...")
    loader = SourceLoader()
    sources = loader.load_sources(config.ENABLED_SOURCES)
    
    if not sources:
        print("  ✗ 沒有可用的資料來源！")
        sys.exit(1)
    
    print(f"  已載入 {len(sources)} 個資料來源: {list(sources.keys())}")
    
    # 選擇通知器（MVP 使用終端機通知）
    notifier = ConsoleNotifier()
    
    # 檢查命令列參數
    if len(sys.argv) > 1:
        if sys.argv[1] == "--once":
            # 單次執行模式
            run_once(db, sources, notifier, config.AI_KEYWORDS)
            print("\n✅ 單次執行完成！")
            return
            
        elif sys.argv[1] == "--daily":
            # 每日報告模式
            send_email = "--send-email" in sys.argv or "--email" in sys.argv
            count = run_daily(db, sources, config.AI_KEYWORDS, send_email=send_email)
            print(f"\n✅ 每日報告完成！共處理 {count} 則資訊")
            return
            
        elif sys.argv[1] == "--daemon":
            # 持續執行模式
            print(f"\n⏰ 啟動排程模式，每 {config.FETCH_INTERVAL} 分鐘執行一次")
            print("   按 Ctrl+C 停止\n")
            
            while True:
                try:
                    run_once(db, sources, notifier, config.AI_KEYWORDS)
                    print(f"\n⏳ 等待 {config.FETCH_INTERVAL} 分鐘後再次執行...")
                    time.sleep(config.FETCH_INTERVAL * 60)
                except KeyboardInterrupt:
                    print("\n\n👋 已停止執行")
                    break
            return
            
        elif sys.argv[1] == "--stats":
            # 顯示統計
            stats = db.get_stats()
            print(f"\n📊 資料庫統計:")
            print(f"   總計: {stats['total']} 則")
            print(f"   待通知: {stats['pending_notification']} 則")
            print(f"   各來源: {stats['by_source']}")
            return
            
        elif sys.argv[1] == "--check-ai":
            # 檢查 AI 狀態
            summarizer = get_summarizer()
            if summarizer.is_available():
                print(f"\n✅ Ollama 可用")
                print(f"   模型: {config.OLLAMA_CONFIG['model']}")
            else:
                print(f"\n⚠ Ollama 不可用")
                print(f"   請確認 Ollama 正在運行，且已安裝模型: {config.OLLAMA_CONFIG['model']}")
            return
    
    # 預設：顯示使用說明
    print("\n📖 使用方式:")
    print("   python main.py --once                # 執行一次抓取")
    print("   python main.py --daily               # 產生每日報告（推薦）")
    print("   python main.py --daily --send-email  # 產生每日報告並寄送 Email")
    print("   python main.py --daemon              # 持續執行（每小時）")
    print("   python main.py --stats               # 顯示統計資訊")
    print("   python main.py --check-ai            # 檢查 AI 摘要狀態")
    print("\n📧 Email 設定:")
    print("   請在 .env 檔案中設定以下變數：")
    print("   EMAIL_SENDER=your_email@gmail.com")
    print("   EMAIL_PASSWORD=your_app_password")
    print("   EMAIL_RECIPIENT=recipient@example.com")


if __name__ == "__main__":
    main()
