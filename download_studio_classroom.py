#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
StudioClassroom 下載模組 - 終極兼容版
支援：打包ffmpeg / 手動放旁邊 / 系統安裝
"""

import os
import sys
import re
import json
import time
import datetime
import platform
import requests
import shutil
from pathlib import Path
from urllib.parse import urlparse

# ======================
# 1. 環境判斷 - 增加Replit檢測
# ======================
IS_WINDOWS = platform.system() == "Windows"

# 原B版本邏輯
IS_REPLIT = "REPLIT" in os.environ

# 新增：強制Replit檢測（檢查目錄特徵）
def check_replit_environment():
    """檢查是否在Replit環境中"""
    # 方法1：檢查環境變數
    if "REPLIT" in os.environ:
        return True
    
    # 方法2：檢查Replit特有檔案
    if os.path.exists(".replit") or os.path.exists("replit.nix"):
        return True
    
    # 方法3：檢查目錄路徑（Replit通常有/runner/或/replit/）
    current_dir = os.getcwd()
    if "/home/runner/" in current_dir or "/replit/" in current_dir:
        return True
    
    # 方法4：檢查目錄關鍵字
    if "runner" in current_dir.lower() or "replit" in current_dir.lower():
        return True
    
    return False

# 使用強制檢測
IS_REPLIT_STRONG = check_replit_environment()

# ======================
# 2. 日誌系統 - 獨立版
# ======================
def get_logger():
    """獨立日誌系統"""
    class SimpleLogger:
        def __init__(self):
            self.log_file = "studio_download.log"
            self._init_log()
        
        def _init_log(self):
            """初始化日誌文件"""
            try:
                with open(self.log_file, 'a', encoding='utf-8') as f:
                    f.write(f"\n{'='*60}\n")
                    f.write(f"下載模組啟動 - {self._timestamp()}\n")
                    f.write(f"{'='*60}\n")
            except:
                pass
        
        def _timestamp(self):
            return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        def info(self, msg):
            print(f"📝 {msg}")
            self._write_log(msg, "INFO")
        
        def error(self, msg, exception=None):
            print(f"❌ {msg}")
            self._write_log(msg, "ERROR")
            if exception:
                self._write_log(f"異常: {str(exception)}", "ERROR")
        
        def warning(self, msg):
            print(f"⚠️  {msg}")
            self._write_log(msg, "WARNING")
        
        def success(self, msg):
            print(f"✅ {msg}")
            self._write_log(msg, "SUCCESS")
        
        def debug(self, msg):
            """debug 方法"""
            self._write_log(msg, "DEBUG")
        
        def _write_log(self, msg, level):
            try:
                with open(self.log_file, 'a', encoding='utf-8') as f:
                    f.write(f"[{self._timestamp()}] [{level}] {msg}\n")
            except:
                pass
    
    return SimpleLogger()

logger = get_logger()

# ======================
# 3. 下載資料夾判斷
# ======================
def get_output_dir():
    """取得輸出目錄"""
    if IS_WINDOWS and os.path.exists("D:/"):
        output_dir = "D:/downloads"
    else:
        output_dir = "./downloads"
    
    os.makedirs(output_dir, exist_ok=True)
    return output_dir

OUTPUT_DIR = get_output_dir()
logger.info(f"輸出目錄: {OUTPUT_DIR}")

# ======================
# 4. 新增：Replit 7天檔案清理
# ======================
def cleanup_replit_old_files():
    """刪除 ./downloads 目錄中超過7天的檔案"""
    if not IS_REPLIT_STRONG:
        return  # 不是Replit環境，不執行
    
    KEEP_DAYS = 7
    now = time.time()
    
    # 檢查目錄是否存在
    if not os.path.exists(OUTPUT_DIR):
        return
    
    # 獲取目錄中所有檔案
    try:
        files = os.listdir(OUTPUT_DIR)
    except:
        return
    
    deleted_count = 0
    
    for filename in files:
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        # 只處理檔案，跳過目錄
        if not os.path.isfile(filepath):
            continue
        
        try:
            # 獲取檔案修改時間
            mtime = os.path.getmtime(filepath)
            file_age = now - mtime
            
            # 如果超過7天，刪除檔案
            if file_age > KEEP_DAYS * 86400:
                os.remove(filepath)
                deleted_count += 1
                
        except:
            pass  # 如果刪除失敗，跳過
    
    if deleted_count > 0:
        logger.info(f"🧹 已清理 {deleted_count} 個超過7天的舊檔案")

# ======================
# 5. 日期工具
# ======================
def today_str():
    """取得今天的日期格式 (例如 06/19)"""
    return datetime.datetime.now().strftime("%m/%d")

def is_today_free_video(title: str):
    """判斷是否為今日免費影片"""
    if not title:
        return False
    
    title_check = title.lower()
    today = today_str()
    
    EXCLUDE_KEYWORDS = ["tip", "cloud", "資訊雲", "小技巧", "預告", "preview", "feedback"]
    if any(k in title_check for k in EXCLUDE_KEYWORDS):
        return False
    
    if today not in title:
        return False
    
    keywords = ["當日免費", "studio classroom", "空中英語教室", "sc"]
    if not any(k in title_check for k in keywords):
        return False
    
    return True

# ======================
# 6. config.json 支援
# ======================
CONFIG_FILE = "config.json"

def load_config():
    """載入設定檔"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"讀取設定檔失敗: {e}")
            return {"URLS": [], "IDS": []}
    return {"URLS": [], "IDS": []}

def save_config(cfg):
    """儲存設定檔"""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        logger.debug("設定檔儲存成功")
        return True
    except Exception as e:
        logger.error(f"儲存設定檔失敗: {e}")
        return False

def read_urls():
    """讀取 URLS"""
    return load_config().get("URLS", [])

def clear_urls():
    """清空 URLS"""
    cfg = load_config()
    cfg["URLS"] = []
    save_config(cfg)
    logger.info("📄 config.json 的 URLS 已清空")

def read_ids():
    """讀取 IDS"""
    return load_config().get("IDS", [])

def update_ids(uu_id: str):
    """更新 IDS"""
    cfg = load_config()
    ids = set(cfg.get("IDS", []))
    if uu_id not in ids:
        cfg.setdefault("IDS", []).append(uu_id)
        save_config(cfg)
        logger.success(f"✅ 已更新 config.json，新增上傳清單 ID: {uu_id}")
        return True
    return False

# ======================
# 7. 安全頻道 ID 解析
# ======================
def get_channel_id_safe(url: str) -> str:
    """安全獲取頻道ID"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                      'AppleWebKit/537.36 (KHTML, like Gecko) '
                      'Chrome/120.0.0.0 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        html = response.text

        patterns = [
            r'"channelId":"(UC[\w-]+)"',
            r'meta itemprop="channelId" content="(UC[\w-]+)"',
            r'youtube.com/channel/(UC[\w-]+)'
        ]

        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                channel_id = match.group(1)
                logger.debug(f"找到頻道ID: {channel_id}")
                return channel_id

        return None
    except Exception as e:
        logger.error(f"獲取頻道ID錯誤: {e}")
        return None

def uc_to_uu(channel_id: str) -> str:
    """UC 轉 UU（頻道ID轉上傳清單ID）"""
    if channel_id and channel_id.startswith('UC'):
        return "UU" + channel_id[2:]
    return None

# ======================
# 8. FFmpeg 智能尋找系統
# ======================
def find_ffmpeg():
    """
    智能尋找 ffmpeg - 終極兼容版
    優先順序：
    1. 打包內置的 ffmpeg (--add-binary 打包進去)
    2. 同目錄的 ffmpeg.exe (手動放置)
    3. 系統 PATH 中的 ffmpeg
    4. 常見位置
    """
    
    found_paths = []
    
    # ======================
    # 情境1：檢查打包內置的 ffmpeg
    # ======================
    if getattr(sys, 'frozen', False):
        try:
            # PyInstaller 打包的資源在 sys._MEIPASS
            base_path = sys._MEIPASS
            bundled_ffmpeg = os.path.join(base_path, "ffmpeg.exe")
            
            if os.path.exists(bundled_ffmpeg):
                found_paths.append(("打包內置", bundled_ffmpeg))
                logger.debug(f"找到打包內置 ffmpeg: {bundled_ffmpeg}")
        except AttributeError:
            pass  # 沒有 _MEIPASS 屬性
    
    # ======================
    # 情境2：檢查同目錄的 ffmpeg.exe
    # ======================
    # 判斷當前工作目錄
    if getattr(sys, 'frozen', False):
        # 打包版：EXE 所在目錄
        current_dir = os.path.dirname(sys.executable)
        logger.debug(f"打包版，EXE目錄: {current_dir}")
    else:
        # Python 腳本：Python 檔案目錄
        current_dir = os.path.dirname(os.path.abspath(__file__))
        logger.debug(f"Python版，腳本目錄: {current_dir}")
    
    # 檢查同目錄
    same_dir_ffmpeg = os.path.join(current_dir, "ffmpeg.exe")
    if os.path.exists(same_dir_ffmpeg):
        found_paths.append(("同目錄", same_dir_ffmpeg))
        logger.debug(f"找到同目錄 ffmpeg: {same_dir_ffmpeg}")
    
    # ======================
    # 情境3：檢查系統 PATH
    # ======================
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        found_paths.append(("系統PATH", system_ffmpeg))
        logger.debug(f"找到系統PATH ffmpeg: {system_ffmpeg}")
    
    # ======================
    # 情境4：檢查常見位置
    # ======================
    common_paths = [
        "ffmpeg.exe",
        "./ffmpeg.exe",
        "ffmpeg/ffmpeg.exe",
        "./ffmpeg/ffmpeg.exe",
        "bin/ffmpeg.exe",
        "C:\\ffmpeg\\bin\\ffmpeg.exe",
        "D:\\ffmpeg\\bin\\ffmpeg.exe",
    ]
    
    for path in common_paths:
        if os.path.exists(path):
            abs_path = os.path.abspath(path)
            if abs_path not in [p[1] for p in found_paths]:
                found_paths.append(("常見位置", abs_path))
                logger.debug(f"找到常見位置 ffmpeg: {abs_path}")
    
    # ======================
    # 選擇最佳路徑
    # ======================
    if found_paths:
        # 優先順序：打包內置 > 同目錄 > 系統PATH > 常見位置
        priority_order = ["打包內置", "同目錄", "系統PATH", "常見位置"]
        
        for priority in priority_order:
            for source, path in found_paths:
                if source == priority:
                    # 驗證檔案
                    if os.path.exists(path):
                        logger.success(f"✅ 使用 {source} 的 ffmpeg: {path}")
                        
                        # 將目錄加入 PATH 環境變數
                        ffmpeg_dir = os.path.dirname(path)
                        if ffmpeg_dir not in os.environ['PATH']:
                            os.environ['PATH'] = ffmpeg_dir + os.pathsep + os.environ['PATH']
                            logger.debug(f"已將 {ffmpeg_dir} 加入 PATH")
                        
                        return path
        
        # 如果優先順序都沒匹配，返回第一個找到的
        source, path = found_paths[0]
        logger.info(f"使用 {source} 的 ffmpeg: {path}")
        return path
    
    # ======================
    # 都沒找到
    # ======================
    logger.warning("⚠️  未找到 ffmpeg.exe")
    
    # 根據當前模式給出不同提示
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        logger.info("💡 解決方案：")
        logger.info(f"   1. 將 ffmpeg.exe 放在: {exe_dir}")
        logger.info("   2. 或重新打包時使用: --add-binary=\"ffmpeg.exe;.\"")
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        logger.info(f"💡 請將 ffmpeg.exe 放在: {script_dir}")
    
    logger.info("📥 下載連結: https://github.com/BtbN/FFmpeg-Builds/releases")
    logger.info("   下載 ffmpeg-master-latest-win64-gpl.zip")
    
    return None

# ======================
# 9. yt-dlp 下載參數（動態設定）
# ======================
try:
    from yt_dlp import YoutubeDL
    YT_DLP_AVAILABLE = True
    
    def get_ydl_opts():
        """動態生成 yt-dlp 設定（包含 ffmpeg 位置）"""
        # 智能尋找 ffmpeg
        ffmpeg_path = find_ffmpeg()
        
        # 基本設定
        ydl_opts = {
            'format': 'best[height<=360]/best[height<=480]/best',
            'outtmpl': os.path.join(OUTPUT_DIR, '%(title)s.%(ext)s'),
            'restrictfilenames': True,
            'quiet': True,
            'no_warnings': True,
            'postprocessors': [
                {
                    'key': 'FFmpegVideoConvertor', 
                    'preferedformat': 'mp4'
                },
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192'
                }
            ],
            'keepvideo': True,
        }
        
        # 如果有找到 ffmpeg，設定給 yt-dlp
        if ffmpeg_path:
            ydl_opts['ffmpeg_location'] = ffmpeg_path
            logger.info(f"🎬 設定 ffmpeg 位置: {os.path.basename(ffmpeg_path)}")
        else:
            logger.warning("⚠️  未設定 ffmpeg，MP4/MP3 轉換可能失敗")
            logger.info("將嘗試下載現成格式，可能無法提取 MP3")
        
        return ydl_opts
    
    # 掃描用的設定
    scan_opts = {
        "quiet": True, 
        "dump_single_json": True, 
        "extract_flat": True
    }
    
except ImportError:
    YT_DLP_AVAILABLE = False
    logger.error("❌ 未安裝 yt-dlp")
    logger.info("請執行: pip install yt-dlp")

# ======================
# 10. 自動搜尋邏輯
# ======================
def auto_search_studio_free():
    """自動搜尋StudioClassroom免費影片"""
    ids_list = read_ids()
    
    if ids_list:
        CHANNEL_URL = f"https://www.youtube.com/playlist?list={ids_list[0]}"
        logger.info(f"使用上傳清單: {ids_list[0]}")
    else:
        CHANNEL_URL = "https://www.youtube.com/playlist?list=UUYpGVJSZOpYYueS4-EyOy8A"
        logger.info("使用預設上傳清單")
    
    logger.info(f"🔍 正在掃描上傳清單：{CHANNEL_URL} ...")
    
    if not YT_DLP_AVAILABLE:
        logger.error("yt-dlp 不可用，無法自動搜尋")
        return None
    
    try:
        with YoutubeDL(scan_opts) as ydl:
            result = ydl.extract_info(CHANNEL_URL, download=False)
        
        entries = result.get("entries", [])
        logger.info(f"掃描到 {len(entries)} 個影片")
        
        for entry in entries[:10]:
            title = entry.get("title", "")
            url = entry.get("url", "")
            
            if entry.get("_type") != "url":
                continue
            
            logger.info(f"  檢查影片：{title}")
            
            if is_today_free_video(title):
                logger.success(f"✅ 成功找到今日【主要課程】影片：{title}")
                return url
        
        logger.warning(f"⚠️ 在最新 {len(entries)} 筆上傳中，未發現符合今日日期的主要課程影片")
        return None
        
    except Exception as e:
        logger.error(f"❌ 掃描頻道發生錯誤：{e}")
        return None

# ======================
# 11. 手動輸入功能
# ======================
def manual_input_urls():
    """手動輸入YouTube連結"""
    if IS_REPLIT:
        logger.warning("Replit 不支援人工輸入")
        return []
    
    logger.info("\n⚠️ 自動搜尋失敗，且 config.json 的 URLS 為空")
    logger.info("請手動貼上 YouTube 連結（輸入 q 結束）：")
    
    urls = []
    try:
        while True:
            user_input = input("> ").strip()
            if user_input.lower() == "q":
                break
            if user_input:
                urls.append(user_input)
                logger.info(f"已添加: {user_input}")
    except (EOFError, KeyboardInterrupt):
        logger.warning("輸入中斷")
    
    return urls

# ======================
# 12. 處理用戶URL
# ======================
def process_user_urls(urls_list):
    """處理用戶提供的URL，提取頻道ID"""
    processed_urls = []
    
    for url in urls_list:
        try:
            logger.info(f"處理URL: {url}")
            
            cid = get_channel_id_safe(url)
            if cid:
                uu_id = uc_to_uu(cid)
                if uu_id:
                    update_ids(uu_id)
            
            processed_urls.append(url)
            
        except Exception as e:
            logger.warning(f"解析URL失敗 {url}: {e}")
            processed_urls.append(url)
    
    return processed_urls

# ======================
# 13. 主下載流程 - 只在這裡添加清理調用
# ======================
def main():
    """主下載流程"""
    logger.info("\n" + "="*60)
    logger.info("空中英語教室自動下載器 v3.2")
    logger.info("終極兼容版 - 自動尋找 FFmpeg")
    logger.info("="*60)
    logger.info(f"📅 今日日期：{today_str()}")
    
    # 顯示當前模式
    if getattr(sys, 'frozen', False):
        logger.info(f"🏷️  運行模式: 打包版 EXE")
        logger.info(f"📁 EXE 目錄: {os.path.dirname(sys.executable)}")
    else:
        logger.info(f"🏷️  運行模式: Python 腳本")
        logger.info(f"📁 腳本目錄: {os.path.dirname(os.path.abspath(__file__))}")
    
    if not YT_DLP_AVAILABLE:
        logger.error("❌ 錯誤: 未安裝 yt-dlp 模組")
        logger.info("請執行: pip install yt-dlp")
        return False
    
    try:
        # ======================
        # A. 決定下載來源
        # ======================
        auto_url = auto_search_studio_free()
        urls_list = read_urls()
        ids_list = read_ids()
        final_urls = []
        
        if auto_url:
            logger.info("🎯 採用自動掃描結果")
            final_urls = [auto_url]
            
        elif urls_list:
            logger.info(f"🎯 採用 config.json 的 URLS (共 {len(urls_list)} 個)")
            final_urls = process_user_urls(urls_list)
            
        else:
            if IS_WINDOWS and not IS_REPLIT:
                manual_urls = manual_input_urls()
                if manual_urls:
                    final_urls = process_user_urls(manual_urls)
        
        if not final_urls:
            logger.error("❌ 沒有可下載的網址，程式結束")
            return False
        
        logger.info(f"\n📥 準備下載 {len(final_urls)} 個影片至 {OUTPUT_DIR} ...")
        
        # ======================
        # B. 下載每個影片
        # ======================
        downloaded_files = []
        
        for i, url in enumerate(final_urls, 1):
            logger.info(f"\n[{i}/{len(final_urls)}] 分析中...")
            
            try:
                # 動態獲取 yt-dlp 設定（每次都會尋找 ffmpeg）
                ydl_opts = get_ydl_opts()
                
                with YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    real_path = ydl.prepare_filename(info)
                    
                    # 獲取實際的檔案路徑
                    base_path = os.path.splitext(real_path)[0]
                    mp4_path = base_path + ".mp4"
                    mp3_path = base_path + ".mp3"
                    
                    # 檢查並記錄檔案
                    if os.path.exists(mp4_path):
                        downloaded_files.append(mp4_path)
                        file_size = os.path.getsize(mp4_path) / (1024 * 1024)
                        logger.success(f"    ✓ MP4 下載完成：{os.path.basename(mp4_path)} ({file_size:.1f} MB)")
                    
                    if os.path.exists(mp3_path):
                        downloaded_files.append(mp3_path)
                        file_size = os.path.getsize(mp3_path) / (1024 * 1024)
                        logger.success(f"    ✓ MP3 下載完成：{os.path.basename(mp3_path)} ({file_size:.1f} MB)")
                    
                    if os.path.exists(real_path) and not real_path.endswith(('.mp4', '.mp3')):
                        downloaded_files.append(real_path)
                        file_size = os.path.getsize(real_path) / (1024 * 1024)
                        logger.info(f"    ✓ 原始檔案：{os.path.basename(real_path)} ({file_size:.1f} MB)")
                        
            except Exception as e:
                error_msg = str(e)
                logger.error(f"    ✗ 下載失敗：{error_msg[:120]}")
                
                # 如果是 ffmpeg 相關錯誤，給出明確提示
                if "ffmpeg" in error_msg.lower():
                    logger.info("    🔧 故障排除：")
                    logger.info("    1. 確保 ffmpeg.exe 與程式在同一目錄")
                    logger.info("    2. 或使用 --add-binary 重新打包")
        
        # ======================
        # C. 新增：執行Replit清理
        # ======================
        cleanup_replit_old_files()
        
        if urls_list and not auto_url:
            clear_urls()
        
        # ======================
        # D. 顯示結果
        # ======================
        logger.info("\n" + "="*60)
        
        if downloaded_files:
            logger.success(f"🎉 所有作業完成！共下載 {len(downloaded_files)} 個檔案")
            
            logger.info("\n📁 下載檔案清單:")
            for file_path in downloaded_files:
                if os.path.exists(file_path):
                    file_size = os.path.getsize(file_path) / (1024 * 1024)
                    file_type = "MP4" if file_path.endswith('.mp4') else "MP3" if file_path.endswith('.mp3') else "其他"
                    logger.info(f"  [{file_type}] {os.path.basename(file_path)} ({file_size:.1f} MB)")
            
            return True
        else:
            logger.error("❌ 沒有成功下載任何檔案")
            return False
        
    except KeyboardInterrupt:
        logger.warning("\n⚠️ 程式被用戶中斷")
        return False
    except Exception as e:
        logger.error(f"❌ 下載流程發生錯誤：{e}")
        return False
    finally:
        logger.info("="*60)

# ======================
# 14. 支援單模組執行
# ======================
if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"程式錯誤: {e}")
        sys.exit(1)