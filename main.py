#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主程式 - StudioClassroom 自動下載器
自動執行下載和寄送流程，執行完畢自動退出
"""

import os
import sys
import time
import json
import datetime
import traceback

# ======================
# 1. 日誌系統
# ======================
def get_logger():
    """建立日誌器"""
    class Logger:
        def __init__(self):
            self.log_file = "app.log"
            self._init_log()
        
        def _init_log(self):
            """初始化日誌文件"""
            try:
                with open(self.log_file, 'a', encoding='utf-8') as f:
                    f.write(f"\n{'='*60}\n")
                    f.write(f"StudioClassroom 系統啟動 - {self._timestamp()}\n")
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
    
    return Logger()

logger = get_logger()

# ======================
# 2. 載入設定
# ======================
def load_config():
    """載入設定檔"""
    config_file = "config.json"
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            logger.info(f"讀取設定檔: {config_file}")
            return config
        except Exception as e:
            logger.error(f"讀取設定檔失敗: {e}")
            return {}
    else:
        logger.error(f"設定檔不存在: {config_file}")
        logger.info("請建立 config.json 檔案")
        return {}

# ======================
# 3. 檢查模組
# ======================
def check_modules():
    """檢查必要模組"""
    required_modules = ['yt_dlp', 'requests']
    
    for module in required_modules:
        try:
            __import__(module)
            logger.debug(f"模組檢查: {module} ✓")
        except ImportError as e:
            logger.error(f"未安裝必要模組: {module}")
            logger.info(f"請執行: pip install {module}")
            return False
    
    # 檢查自定義模組
    custom_modules = ['download_studio_classroom', 'send_split']
    for module in custom_modules:
        try:
            __import__(module)
            logger.debug(f"模組檢查: {module}.py ✓")
        except ImportError as e:
            logger.error(f"找不到模組檔案: {module}.py")
            return False
    
    return True

# ======================
# 4. 顯示系統資訊
# ======================
def show_system_info():
    """顯示系統資訊"""
    import platform
    
    logger.info("=" * 60)
    logger.info("StudioClassroom 自動化系統")
    logger.info("=" * 60)
    
    # 運行環境
    if getattr(sys, 'frozen', False):
        logger.info(f"運行環境: 打包版 EXE")
        logger.info(f"EXE目錄: {os.path.dirname(sys.executable)}")
    else:
        logger.info(f"運行環境: Python 腳本")
        logger.info(f"Python版本: {platform.python_version()}")
    
    # 系統資訊
    logger.info(f"系統平台: {platform.system()} {platform.release()}")
    logger.info(f"當前時間: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 工作目錄
    logger.info(f"工作目錄: {os.getcwd()}")
    
    return True

# ======================
# 5. 執行模式處理
# ======================
def get_execution_mode(config):
    """取得執行模式"""
    # 從配置讀取模式，預設為 download_send
    mode = config.get("MODE", "download_send").lower()
    
    valid_modes = ["download_only", "send_only", "download_send"]
    
    if mode not in valid_modes:
        logger.warning(f"無效的執行模式: {mode}，使用預設模式: download_send")
        mode = "download_send"
    
    logger.info(f"執行模式: {mode}")
    
    if mode == "download_only":
        logger.info("僅下載影片，不寄送")
    elif mode == "send_only":
        logger.info("僅寄送已下載的影片")
    else:  # download_send
        logger.info("執行下載+寄送流程")
    
    return mode

# ======================
# 6. 主流程
# ======================
def main():
    """主執行流程"""
    try:
        # 顯示系統資訊
        show_system_info()
        
        # 載入設定
        config = load_config()
        if not config:
            logger.error("無法載入設定，程式結束")
            return False
        
        # 檢查必要模組
        if not check_modules():
            logger.error("模組檢查失敗，程式結束")
            return False
        
        # 取得執行模式
        mode = get_execution_mode(config)
        
        # 執行相應的流程
        if mode == "download_only":
            return run_download_only(config)
        elif mode == "send_only":
            return run_send_only(config)
        else:  # download_send
            return run_download_and_send(config)
            
    except KeyboardInterrupt:
        logger.warning("\n程式被用戶中斷")
        return False
    except Exception as e:
        logger.error(f"主程式執行錯誤: {e}")
        logger.debug(traceback.format_exc())
        return False

def run_download_only(config):
    """僅下載模式"""
    logger.info("\n" + "=" * 60)
    logger.info("步驟1: 下載影片")
    logger.info("=" * 60)
    
    try:
        import download_studio_classroom
        return download_studio_classroom.main()
    except Exception as e:
        logger.error(f"下載模組執行失敗: {e}")
        return False

def run_send_only(config):
    """僅寄送模式"""
    logger.info("\n" + "=" * 60)
    logger.info("步驟1: 寄送分卷")
    logger.info("=" * 60)
    
    try:
        import send_split
        return send_split.main(config)
    except Exception as e:
        logger.error(f"寄送模組執行失敗: {e}")
        return False

def run_download_and_send(config):
    """下載+寄送模式"""
    # 步驟1: 下載
    logger.info("\n" + "=" * 60)
    logger.info("步驟1: 下載影片")
    logger.info("=" * 60)
    
    try:
        import download_studio_classroom
        download_success = download_studio_classroom.main()
    except Exception as e:
        logger.error(f"下載模組執行失敗: {e}")
        return False
    
    # 步驟2: 寄送（僅當下載成功時）
    if download_success:
        logger.info("\n" + "=" * 60)
        logger.info("步驟2: 寄送分卷")
        logger.info("=" * 60)
        
        try:
            import send_split
            send_success = send_split.main(config)
            
            if send_success:
                logger.success("🎉 所有作業完成！")
                return True
            else:
                logger.error("❌ 寄送失敗，但下載成功")
                return True  # 下載成功也算部分成功
        except Exception as e:
            logger.error(f"寄送模組執行失敗: {e}")
            return False
    else:
        logger.error("❌ 下載失敗，跳過寄送")
        return False

# ======================
# 7. 主程式入口
# ======================
if __name__ == "__main__":
    # 執行主程式
    success = main()
    
    # 顯示最終結果
    logger.info("\n" + "=" * 60)
    if success:
        logger.success("✅ 程式執行成功")
        logger.info("📁 檔案已儲存至 downloads 資料夾")
    else:
        logger.error("❌ 程式執行失敗")
        logger.info("📄 請查看 app.log 日誌檔案")
    
    logger.info(f"結束時間: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)
    
    # 等待3秒讓使用者看到結果
    logger.info("⏳ 3秒後自動退出...")
    time.sleep(3)
    
    # 直接退出，不需要按 Enter
    sys.exit(0 if success else 1)