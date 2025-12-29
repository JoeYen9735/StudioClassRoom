#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
StudioClassroom 分卷寄送模組 - 終極優化版
✅ Win10: 28MB分卷 + TLSv1.2
✅ Win11: 35MB分卷 + 最新TLS
✅ Replit Secrets 支持
✅ 智能等待策略
"""

import os
import sys
import time
import smtplib
import ssl
import socket
import datetime
import json
import random
import platform
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders

# ======================
# 系統檢測與優化配置
# ======================
def detect_os_and_optimize():
    """
    檢測操作系統並返回優化配置
    """
    system = platform.system()
    release = platform.release()
    
    # 默認配置（保守）
    config = {
        "os_name": f"{system} {release}",
        "os_type": "unknown",
        "chunk_size_mb": 25,
        "tls_version": ssl.PROTOCOL_TLSv1_2,
        "timeout_settings": {
            "base": 30,
            "per_mb": 3.0,
            "max": 150
        },
        "wait_settings": {
            "factor": 0.5,
            "min": 25,
            "max": 75,
            "size_factor": 1.0
        },
        "retry_settings": {
            "max_retries": 3,
            "retry_delay": 5
        }
    }
    
    # Windows系統檢測
    if system == "Windows":
        try:
            # 解析版本號
            version_parts = release.split('.')
            if len(version_parts) >= 3:
                major_version = int(version_parts[0])
                build_number = int(version_parts[2])
            else:
                major_version = int(version_parts[0])
                build_number = 0
            
            is_windows_11 = False
            
            # 方法1: 檢查Build Number (Windows 11 build >= 22000)
            if build_number >= 22000:
                is_windows_11 = True
            
            # 方法2: 檢查註冊表（Windows專用）
            if not is_windows_11:
                try:
                    import winreg
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                       r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
                        product_name, _ = winreg.QueryValueEx(key, "ProductName")
                        if '11' in product_name:
                            is_windows_11 = True
                except:
                    pass
            
            # 根據檢測結果設置配置
            if is_windows_11:
                config.update({
                    "os_type": "windows_11",
                    "os_name": "Windows 11",
                    "chunk_size_mb": 35,  # Win11最佳大小！
                    "tls_version": ssl.PROTOCOL_TLS_CLIENT,
                    "timeout_settings": {
                        "base": 25,
                        "per_mb": 2.0,
                        "max": 120
                    },
                    "wait_settings": {
                        "factor": 0.4,
                        "min": 20,
                        "max": 60,
                        "size_factor": 0.8
                    },
                    "retry_settings": {
                        "max_retries": 2,
                        "retry_delay": 5
                    }
                })
                
            elif major_version == 10:
                # Windows 10
                config.update({
                    "os_type": "windows_10",
                    "os_name": "Windows 10",
                    "chunk_size_mb": 28,
                    "tls_version": ssl.PROTOCOL_TLSv1_2,
                    "timeout_settings": {
                        "base": 30,
                        "per_mb": 3.0,
                        "max": 150
                    },
                    "wait_settings": {
                        "factor": 0.5,
                        "min": 25,
                        "max": 75,
                        "size_factor": 1.0
                    },
                    "retry_settings": {
                        "max_retries": 3,
                        "retry_delay": 5
                    }
                })
                
        except Exception:
            pass
    
    # 非Windows系統
    elif system in ["Darwin", "Linux"]:
        config.update({
            "os_type": system.lower(),
            "os_name": f"{system} {release}",
            "chunk_size_mb": 30,
            "tls_version": ssl.PROTOCOL_TLS_CLIENT,
            "timeout_settings": {
                "base": 20,
                "per_mb": 2.0,
                "max": 100
            }
        })
    
    return config

# 全局優化配置
OS_CONFIG = None

# ======================
# 日誌系統
# ======================
def get_logger():
    """獲取日誌器"""
    try:
        from main import logger
        return logger
    except:
        # 獨立日誌系統
        class SimpleLogger:
            def __init__(self):
                self.log_file = "send_split.log"
            
            def _timestamp(self):
                return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            def info(self, msg):
                print(f"📝 {msg}")
                self._write_log(msg, "INFO")
            
            def error(self, msg):
                print(f"❌ {msg}")
                self._write_log(msg, "ERROR")
            
            def warning(self, msg):
                print(f"⚠️  {msg}")
                self._write_log(msg, "WARNING")
            
            def success(self, msg):
                print(f"✅ {msg}")
                self._write_log(msg, "SUCCESS")
            
            def debug(self, msg):
                self._write_log(msg, "DEBUG")
            
            def _write_log(self, msg, level):
                try:
                    with open(self.log_file, 'a', encoding='utf-8') as f:
                        f.write(f"[{self._timestamp()}] [{level}] {msg}\n")
                except:
                    pass
        
        return SimpleLogger()

logger = get_logger()

# 初始化全局配置
OS_CONFIG = detect_os_and_optimize()

# ======================
# 輔助函數
# ======================
def get_download_dir():
    """取得下載目錄"""
    if os.path.exists("D:/"):
        download_dir = "D:/downloads"
    else:
        download_dir = "downloads"
    
    os.makedirs(download_dir, exist_ok=True)
    return download_dir

def find_today_video():
    """尋找今日的影片檔案"""
    download_dir = get_download_dir()
    today = datetime.datetime.now().strftime("%m_%d")
    
    logger.info(f"在 {download_dir} 中尋找今日影片 ({today}_*)")
    
    if not os.path.exists(download_dir):
        logger.error(f"目錄不存在: {download_dir}")
        return None
    
    # 尋找符合格式的檔案
    for filename in os.listdir(download_dir):
        if filename.lower().endswith('.mp4') and filename.startswith(today):
            file_path = os.path.join(download_dir, filename)
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path) / (1024 * 1024)
                logger.info(f"找到檔案: {filename} ({file_size:.1f} MB)")
                return file_path
    
    # 如果沒找到日期格式，找最新的 mp4 檔案
    mp4_files = []
    for filename in os.listdir(download_dir):
        if filename.lower().endswith('.mp4'):
            file_path = os.path.join(download_dir, filename)
            if os.path.exists(file_path):
                mp4_files.append((file_path, os.path.getmtime(file_path)))
    
    if mp4_files:
        mp4_files.sort(key=lambda x: x[1], reverse=True)
        latest_file = mp4_files[0][0]
        file_size = os.path.getsize(latest_file) / (1024 * 1024)
        logger.info(f"使用最新檔案: {os.path.basename(latest_file)} ({file_size:.1f} MB)")
        return latest_file
    
    logger.error("找不到任何 MP4 檔案")
    return None

def split_file(file_path, chunk_size_mb=None):
    """分割檔案"""
    if chunk_size_mb is None:
        chunk_size_mb = OS_CONFIG["chunk_size_mb"]
    
    chunk_size = chunk_size_mb * 1024 * 1024
    parts = []
    
    if not os.path.exists(file_path):
        logger.error(f"檔案不存在: {file_path}")
        return []
    
    file_size = os.path.getsize(file_path) / (1024 * 1024)
    logger.info(f"分割檔案: {os.path.basename(file_path)} ({file_size:.1f} MB)")
    logger.info(f"分卷大小: {chunk_size_mb} MB ({OS_CONFIG['os_name']} 推薦)")
    
    try:
        with open(file_path, 'rb') as f:
            part_num = 1
            
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                
                part_filename = f"{file_path}.part{part_num}"
                with open(part_filename, 'wb') as part_file:
                    part_file.write(chunk)
                
                part_size = len(chunk) / (1024 * 1024)
                parts.append(part_filename)
                logger.info(f"建立分卷 {part_num}: {os.path.basename(part_filename)} ({part_size:.1f} MB)")
                
                part_num += 1
        
        logger.success(f"分割完成，共 {len(parts)} 個分卷")
        return parts
        
    except Exception as e:
        logger.error(f"分割檔案失敗: {e}")
        return []

def get_email_password(email_config):
    """
    從多個來源獲取郵箱密碼（支持Replit Secrets）
    優先級：
    1. 環境變量 (Replit Secrets)
    2. 配置文件
    3. 交互式輸入
    """
    # 優先從環境變量讀取 (Replit Secrets)
    secret_keys = [
        "EMAIL_PASSWORD",    # 建議使用這個
        "SMTP_PASSWORD",     # 備用1
        "MAIL_PASSWORD",     # 備用2
        "163_PASSWORD"       # 備用3
    ]
    
    for key in secret_keys:
        if key in os.environ and os.environ[key]:
            password = os.environ[key].strip()
            logger.success(f"✅ 從環境變量 {key} 讀取密碼")
            return password
    
    # 嘗試從配置文件讀取（兼容舊版本）
    config_password = email_config.get("password")
    if config_password and str(config_password).strip() and str(config_password).strip().lower() != "null":
        password = str(config_password).strip()
        logger.warning(f"⚠️  從配置文件讀取密碼（建議改用環境變量）")
        return password
    
    # 如果都沒有，提示輸入
    logger.info("💡 請輸入郵箱授權碼：")
    try:
        import getpass
        password = getpass.getpass("授權碼: ").strip()
    except Exception:
        password = input("授權碼: ").strip()
    
    if password:
        logger.info("✅ 使用手動輸入的密碼")
    else:
        logger.error("❌ 未輸入密碼")
    
    return password

def test_smtp_connection(account, password):
    """測試 SMTP 連接"""
    logger.info("測試 SMTP 連接...")
    
    try:
        tls_version = OS_CONFIG["tls_version"]
        
        try:
            context = ssl.SSLContext(tls_version)
        except AttributeError:
            logger.warning(f"TLS版本 {tls_version} 不可用，使用 TLSv1.2")
            context = ssl.SSLContext(ssl.PROTOCOL_TLSv1_2)
        
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        
        if OS_CONFIG["os_type"] == "windows_10":
            context.set_ciphers('DEFAULT@SECLEVEL=1')
        else:
            context.set_ciphers('DEFAULT')
        
        start = time.time()
        with smtplib.SMTP_SSL("smtp.163.com", 465, timeout=30, context=context) as server:
            server.login(account, password)
        
        elapsed = time.time() - start
        logger.success(f"✅ SMTP 連接測試成功 ({elapsed:.2f}秒)")
        logger.info(f"  系統: {OS_CONFIG['os_name']}")
        logger.info(f"  使用協議: {context.protocol}")
        return True
        
    except ssl.SSLError as e:
        logger.error(f"❌ SSL錯誤: {e}")
        
        if OS_CONFIG["tls_version"] != ssl.PROTOCOL_TLSv1_2:
            logger.info("💡 嘗試 TLSv1.2 作為備用...")
            try:
                context = ssl.SSLContext(ssl.PROTOCOL_TLSv1_2)
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                context.set_ciphers('DEFAULT@SECLEVEL=1')
                
                with smtplib.SMTP_SSL("smtp.163.com", 465, timeout=30, context=context) as server:
                    server.login(account, password)
                
                logger.success("✅ TLSv1.2 備用連接成功")
                return True
            except Exception as e2:
                logger.error(f"❌ 備用連接也失敗: {e2}")
        
        return False
            
    except Exception as e:
        logger.error(f"❌ SMTP 連接測試失敗: {e}")
        return False

def calculate_dynamic_timeout(file_size_mb):
    """計算動態超時時間"""
    ts = OS_CONFIG["timeout_settings"]
    rs = OS_CONFIG["retry_settings"]
    
    total_timeout = ts["base"] + (file_size_mb * ts["per_mb"])
    total_timeout = min(total_timeout, ts["max"])
    
    if file_size_mb > 30:
        retries = max(1, rs["max_retries"] - 1)
        retry_delay = rs["retry_delay"] * 1.5
    else:
        retries = rs["max_retries"]
        retry_delay = rs["retry_delay"]
    
    return int(total_timeout), retries, int(retry_delay)

def send_email_part(part_file, from_addr, password, to_addr, index, total):
    """寄送單個分卷"""
    
    if not to_addr:
        logger.warning(f"⚠️ 未設定收件人，跳過寄送：{part_file}")
        return False, 0
    
    subject = f"StudioClassRoom {os.path.basename(part_file)} ({index}/{total})"
    logger.info(f"寄送分卷 {index}/{total}: {os.path.basename(part_file)}")
    
    file_size_mb = os.path.getsize(part_file) / (1024 * 1024)
    logger.info(f"檔案大小: {file_size_mb:.1f} MB")
    
    total_timeout, retries, retry_delay = calculate_dynamic_timeout(file_size_mb)
    logger.info(f"設置超時: {total_timeout}秒, 重試: {retries}次")
    
    for attempt in range(1, retries + 1):
        try:
            tls_version = OS_CONFIG["tls_version"]
            
            try:
                context = ssl.SSLContext(tls_version)
            except AttributeError:
                context = ssl.SSLContext(ssl.PROTOCOL_TLSv1_2)
            
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            if OS_CONFIG["os_type"] == "windows_10":
                context.set_ciphers('DEFAULT@SECLEVEL=1')
            else:
                context.set_ciphers('DEFAULT')
            
            msg = MIMEMultipart()
            msg["From"] = from_addr
            msg["To"] = to_addr
            msg["Subject"] = subject
            
            with open(part_file, 'rb') as f:
                mime = MIMEBase('application', 'octet-stream')
                mime.set_payload(f.read())
                encoders.encode_base64(mime)
                mime.add_header('Content-Disposition', 'attachment', 
                              filename=os.path.basename(part_file))
                msg.attach(mime)
            
            start_time = time.time()
            
            with smtplib.SMTP_SSL("smtp.163.com", 465, 
                                timeout=total_timeout, context=context) as server:
                login_timeout = min(15, total_timeout // 3)
                server.sock.settimeout(login_timeout)
                server.login(from_addr, password)
                
                send_timeout = total_timeout - login_timeout
                server.sock.settimeout(send_timeout)
                server.sendmail(from_addr, to_addr, msg.as_string())
            
            elapsed = time.time() - start_time
            logger.success(f"✅ 已寄送：{os.path.basename(part_file)} ({elapsed:.1f}秒)")
            return True, elapsed
            
        except socket.timeout as e:
            logger.error(f"❌ 連接超時 (嘗試 {attempt}/{retries}): {e}")
            total_timeout = min(total_timeout * 1.5, 300)
            
        except smtplib.SMTPServerDisconnected as e:
            logger.error(f"❌ 服務器斷開連接 (嘗試 {attempt}/{retries}): {e}")
            
        except smtplib.SMTPDataError as e:
            error_code = e.smtp_code
            error_msg = e.smtp_error.decode('utf-8', errors='ignore') if isinstance(e.smtp_error, bytes) else str(e.smtp_error)
            
            if error_code == 550 and "flow over limit" in error_msg:
                logger.error(f"❌ 163郵箱流量限制 (嘗試 {attempt}/{retries})")
                logger.info("💡 建議: 等待1小時後再試，或減少分卷大小")
                return False, 0
            
            logger.error(f"❌ SMTP錯誤 {error_code} (嘗試 {attempt}/{retries}): {error_msg}")
                
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ 寄送失敗 (嘗試 {attempt}/{retries}): {error_msg[:100]}")
            
            if file_size_mb > 35 and ("exceeds" in error_msg.lower() or "too large" in error_msg.lower()):
                logger.error(f"⚠️ 檔案太大 ({file_size_mb}MB)，建議減少分卷大小")
                return False, 0
        
        if attempt < retries:
            wait_time = retry_delay * (2 ** (attempt - 1))
            logger.info(f"⏳ 等待 {wait_time} 秒後重試...")
            time.sleep(wait_time)
    
    logger.error(f"❌ 最終失敗：{part_file}")
    return False, 0

def calculate_wait_time(previous_send_time, file_size_mb, current_index, total_parts):
    """智能計算等待時間"""
    ws = OS_CONFIG["wait_settings"]
    
    base_wait = previous_send_time * ws["factor"] if previous_send_time > 0 else ws["min"]
    size_wait = file_size_mb * ws["size_factor"]
    progress_factor = (current_index / total_parts) * 15
    
    total_wait = base_wait + size_wait + progress_factor
    final_wait = max(ws["min"], min(total_wait, ws["max"]))
    
    if OS_CONFIG["os_type"] == "windows_10":
        random_factor = random.uniform(0.85, 1.15)
    else:
        random_factor = random.uniform(0.9, 1.1)
    
    final_wait = int(final_wait * random_factor)
    
    return final_wait

def cleanup_parts(parts):
    """清理分卷檔案"""
    logger.info("清理臨時檔案...")
    
    deleted_count = 0
    error_count = 0
    
    for part_file in parts:
        try:
            if os.path.exists(part_file):
                os.remove(part_file)
                deleted_count += 1
        except Exception as e:
            logger.warning(f"刪除檔案失敗 {part_file}: {e}")
            error_count += 1
    
    logger.info(f"清理完成: 刪除 {deleted_count} 個，失敗 {error_count} 個")

# ======================
# 主寄送函數
# ======================
def main(config=None):
    """主寄送流程"""
    logger.info("=" * 60)
    logger.info("StudioClassroom 分卷寄送系統")
    logger.info("=" * 60)
    logger.info(f"🏁 系統檢測: {OS_CONFIG['os_name']}")
    logger.info(f"📅 開始時間: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    logger.info(f"🎯 優化配置:")
    logger.info(f"  分卷大小: {OS_CONFIG['chunk_size_mb']} MB")
    logger.info(f"  超時設置: {OS_CONFIG['timeout_settings']['base']}+{OS_CONFIG['timeout_settings']['per_mb']}×大小")
    logger.info(f"  等待策略: 係數{OS_CONFIG['wait_settings']['factor']}, 範圍{OS_CONFIG['wait_settings']['min']}-{OS_CONFIG['wait_settings']['max']}秒")
    
    try:
        if not config or "EMAIL" not in config:
            logger.error("未提供郵件設定")
            return False
        
        email_config = config["EMAIL"]
        account = email_config.get("account", "").strip()
        to_addr = email_config.get("to_addr", "").strip()
        
        # 獲取密碼（支持Replit Secrets）
        password = get_email_password(email_config)
        if not password:
            logger.error("❌ 無法獲取密碼")
            return False
        
        # 優先使用系統推薦分卷大小，其次使用配置
        config_chunk_size = email_config.get("chunk_size_mb")
        if config_chunk_size:
            chunk_size_mb = config_chunk_size
            logger.info(f"📦 使用配置分卷大小: {chunk_size_mb} MB")
        else:
            chunk_size_mb = OS_CONFIG["chunk_size_mb"]
            logger.info(f"📦 使用系統推薦分卷大小: {chunk_size_mb} MB")
        
        if not account:
            logger.error("請設定 EMAIL.account")
            return False
        
        if not to_addr:
            logger.warning("未設定收件人 (EMAIL.to_addr)，將不寄送郵件")
            return True
        
        logger.info(f"📧 寄件人: {account}")
        logger.info(f"📧 收件人: {to_addr}")
        
        # 測試 SMTP 連接
        if not test_smtp_connection(account, password):
            return False
        
        # 尋找影片檔案
        video_file = find_today_video()
        if not video_file:
            logger.error("找不到要寄送的影片檔案")
            return False
        
        # 分割檔案
        parts = split_file(video_file, chunk_size_mb)
        if not parts:
            logger.error("分割檔案失敗")
            return False
        
        # 寄送每個分卷
        total = len(parts)
        success_count = 0
        
        logger.info(f"開始寄送 {total} 個分卷...")
        logger.info("💡 使用智能等待策略，避免163郵箱限制")
        
        start_time = time.time()
        previous_send_time = 0
        
        for i, part in enumerate(parts, start=1):
            elapsed_minutes = (time.time() - start_time) / 60
            
            if success_count >= 4 and elapsed_minutes < 60:
                wait_minutes = 60 - elapsed_minutes
                if wait_minutes > 0:
                    logger.warning(f"⚠️ 接近每小時限制，等待 {int(wait_minutes)} 分鐘...")
                    time.sleep(wait_minutes * 60)
                    start_time = time.time()
            
            part_size_mb = os.path.getsize(part) / (1024 * 1024)
            success, send_time = send_email_part(part, account, password, to_addr, i, total)
            
            if success:
                success_count += 1
                previous_send_time = send_time
                logger.success(f"📤 第 {i}/{total} 個分卷發送成功 (累計: {success_count})")
                
                if i < len(parts):
                    wait_time = calculate_wait_time(
                        previous_send_time=send_time,
                        file_size_mb=part_size_mb,
                        current_index=i,
                        total_parts=total
                    )
                    
                    logger.info(f"⏳ 智能等待 {wait_time} 秒後發送下一個分卷...")
                    time.sleep(wait_time)
            else:
                logger.error(f"📤 第 {i}/{total} 個分卷發送失敗")
        
        # 清理分卷檔案
        cleanup_parts(parts)
        
        # 計算總用時
        total_time = time.time() - start_time
        total_minutes = total_time / 60
        
        logger.info("=" * 60)
        if success_count == total:
            logger.success(f"🎉 所有分卷寄送成功 ({success_count}/{total})")
            logger.info(f"⏱️  總用時: {total_minutes:.1f} 分鐘")
            logger.info(f"📊 平均速度: {total/(total_minutes/60):.1f} 個/小時")
            
            avg_send_time = total_time / total
            logger.info(f"💡 系統性能: 平均 {avg_send_time/60:.1f} 分鐘/分卷")
            
            if OS_CONFIG["os_type"] == "windows_11" and avg_send_time > 80:
                logger.info("💡 建議: Win11可以嘗試增加分卷大小到40MB")
            elif OS_CONFIG["os_type"] == "windows_10" and avg_send_time < 70:
                logger.info("💡 建議: Win10可以嘗試分卷大小到30MB")
            
            return True
        elif success_count > 0:
            logger.warning(f"⚠️ 部分分卷寄送成功 ({success_count}/{total})")
            logger.info(f"⏱️  總用時: {total_minutes:.1f} 分鐘")
            logger.info("💡 部分成功也算完成任務")
            return True
        else:
            logger.error(f"❌ 所有分卷寄送失敗 (0/{total})")
            logger.info("💡 建議: 嘗試減少分卷大小")
            return False
            
    except KeyboardInterrupt:
        logger.warning("寄送被用戶中斷")
        return False
    except Exception as e:
        logger.error(f"寄送流程失敗: {e}")
        import traceback
        logger.debug(traceback.format_exc())
        return False
    finally:
        logger.info(f"結束時間: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)

# ======================
# 獨立執行
# ======================
if __name__ == "__main__":
    try:
        print(f"🔍 系統檢測: {OS_CONFIG['os_name']}")
        print(f"💡 推薦分卷大小: {OS_CONFIG['chunk_size_mb']} MB")
        
        if OS_CONFIG["os_type"] == "windows_11":
            print("🚀 Win11 優化: 建議分卷大小 35-40MB")
        elif OS_CONFIG["os_type"] == "windows_10":
            print("🔧 Win10 優化: 建議分卷大小 25-30MB")
        
        print()
        
        # 嘗試讀取設定檔
        config_file = "config.json"
        config = None
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                logger.info(f"讀取設定檔: {config_file}")
            except Exception as e:
                logger.error(f"讀取設定檔失敗: {e}")
                config = None
        
        # 如果 config 為 None，創建默認配置
        if not config:
            config = {
                "EMAIL": {
                    "account": "",
                    "to_addr": ""
                }
            }
        
        # 交互式設置帳號（如果配置文件中沒有）
        if not config["EMAIL"].get("account"):
            print("📧 請輸入寄件人郵箱:")
            config["EMAIL"]["account"] = input("帳號: ").strip()
        
        if not config["EMAIL"].get("to_addr"):
            print("📧 請輸入收件人郵箱 (留空則使用寄件人):")
            to_addr = input("收件人: ").strip()
            config["EMAIL"]["to_addr"] = to_addr if to_addr else config["EMAIL"]["account"]
        
        success = main(config)
        
        if success:
            logger.info("✅ 程序執行成功，3秒後退出...")
            time.sleep(3)
        else:
            logger.info("❌ 程序執行失敗，請查看日誌")
            input("按 Enter 鍵退出...")
        
        sys.exit(0 if success else 1)
        
    except Exception as e:
        logger.error(f"程序錯誤: {e}")
        import traceback
        traceback.print_exc()
        input("\n按 Enter 鍵退出...")
        sys.exit(1)