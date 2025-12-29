#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Win10 SMTP 測試腳本
直接讀取 config.json 測試郵件發送
"""

import os
import sys
import json
import time
import smtplib
import ssl
import socket
from email.mime.text import MIMEText
from datetime import datetime

def load_config():
    """讀取配置文件"""
    config_file = "config.json"
    if not os.path.exists(config_file):
        print(f"❌ 找不到配置文件: {config_file}")
        return None
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        email_config = config.get("EMAIL", {})
        account = email_config.get("account", "").strip()
        password = email_config.get("password", "").strip()
        to_addr = email_config.get("to_addr", "").strip()
        
        if not account or not password:
            print("❌ 配置文件中缺少賬號或密碼")
            return None
        
        return {
            "account": account,
            "password": password,
            "to_addr": to_addr if to_addr else account
        }
        
    except Exception as e:
        print(f"❌ 讀取配置文件失敗: {e}")
        return None

def test_tlsv1_2(config):
    """測試 TLSv1.2 連接 (Win10修復)"""
    print("\n" + "="*60)
    print("測試 TLSv1.2 連接 (Win10修復版)")
    print("="*60)
    
    account = config["account"]
    password = config["password"]
    to_addr = config["to_addr"]
    
    try:
        # 創建 TLSv1.2 上下文
        context = ssl.SSLContext(ssl.PROTOCOL_TLSv1_2)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        
        # 設置兼容的密碼套件
        context.set_ciphers('DEFAULT@SECLEVEL=1')
        
        print(f"📧 發件人: {account}")
        print(f"📧 收件人: {to_addr}")
        print(f"🔐 使用協議: TLSv1.2")
        print(f"🔗 連接服務器: smtp.163.com:465")
        
        # 階段1: 連接服務器
        print("\n[階段1] 連接SMTP服務器...")
        start_time = time.time()
        
        with smtplib.SMTP_SSL("smtp.163.com", 465, 
                            timeout=30, context=context) as server:
            connect_time = time.time() - start_time
            print(f"  ✅ 連接成功 ({connect_time:.2f}秒)")
            
            # 階段2: 登錄認證
            print("[階段2] 登錄認證...")
            login_start = time.time()
            server.login(account, password)
            login_time = time.time() - login_start
            print(f"  ✅ 登錄成功 ({login_time:.2f}秒)")
            
            # 階段3: 發送測試郵件
            print("[階段3] 發送測試郵件...")
            
            # 創建簡單郵件
            msg = MIMEText(f"""這是一封Win10 SMTP測試郵件。

發送時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
測試目的: 驗證TLSv1.2連接在Win10上的兼容性

如果收到此郵件，說明SMTP發送功能正常。
""")
            msg["Subject"] = f"Win10 SMTP測試 - {datetime.now().strftime('%H:%M:%S')}"
            msg["From"] = account
            msg["To"] = to_addr
            
            send_start = time.time()
            server.sendmail(account, to_addr, msg.as_string())
            send_time = time.time() - send_start
            
            total_time = time.time() - start_time
            
            print(f"  ✅ 郵件發送成功 ({send_time:.2f}秒)")
            print(f"\n🎉 所有測試通過!")
            print(f"⏱️  總用時: {total_time:.2f}秒")
            print(f"  ├─ 連接: {connect_time:.2f}秒")
            print(f"  ├─ 登錄: {login_time:.2f}秒")
            print(f"  └─ 發送: {send_time:.2f}秒")
            
            return True
            
    except ssl.SSLError as e:
        print(f"❌ SSL錯誤: {e}")
        
        # 嘗試備用密碼套件
        if "NO_CIPHERS_AVAILABLE" in str(e):
            print("💡 嘗試備用密碼套件...")
            try:
                context = ssl.SSLContext(ssl.PROTOCOL_TLSv1_2)
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                context.set_ciphers('DEFAULT:!aNULL:!eNULL:!MD5')
                
                with smtplib.SMTP_SSL("smtp.163.com", 465, 
                                    timeout=30, context=context) as server:
                    server.login(account, password)
                    print("✅ 備用密碼套件成功!")
                    return True
            except Exception as e2:
                print(f"❌ 備用方案也失敗: {e2}")
        
        return False
        
    except smtplib.SMTPAuthenticationError:
        print("❌ 認證失敗 (535錯誤)")
        print("💡 可能原因:")
        print("  1. 授權碼錯誤（注意：是授權碼不是登錄密碼）")
        print("  2. 授權碼已過期")
        print("  3. SMTP服務未開啟")
        return False
        
    except socket.timeout:
        print("❌ 連接超時")
        print("💡 可能原因:")
        print("  1. 網絡連接不穩定")
        print("  2. 防火牆阻擋")
        print("  3. 163服務器繁忙")
        return False
        
    except Exception as e:
        print(f"❌ 發送失敗: {type(e).__name__}: {e}")
        return False

def test_alternative_methods(config):
    """測試備用連接方式"""
    print("\n" + "="*60)
    print("測試備用連接方式")
    print("="*60)
    
    account = config["account"]
    password = config["password"]
    
    methods = [
        {
            "name": "TLSv1.3 (最新)",
            "setup": lambda: ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        },
        {
            "name": "STARTTLS (端口587)",
            "port": 587,
            "ssl": False
        },
        {
            "name": "原始socket+SSL",
            "custom": True
        }
    ]
    
    for method in methods:
        try:
            print(f"\n嘗試 {method['name']}...")
            
            if method.get("custom"):
                # 原始socket方式
                sock = socket.create_connection(("smtp.163.com", 465), timeout=15)
                context = ssl.create_default_context()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                ssl_sock = context.wrap_socket(sock, server_hostname="smtp.163.com")
                
                server = smtplib.SMTP(timeout=15)
                server.sock = ssl_sock
                server.login(account, password)
                server.quit()
                
                print(f"  ✅ {method['name']} 成功!")
                return method["name"]
                
            elif method.get("ssl") == False:
                # STARTTLS方式
                server = smtplib.SMTP("smtp.163.com", method["port"], timeout=15)
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(account, password)
                server.quit()
                
                print(f"  ✅ {method['name']} 成功!")
                return method["name"]
                
            else:
                # TLS版本方式
                context = method["setup"]()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                
                with smtplib.SMTP_SSL("smtp.163.com", 465, 
                                    timeout=15, context=context) as server:
                    server.login(account, password)
                
                print(f"  ✅ {method['name']} 成功!")
                return method["name"]
                
        except Exception as e:
            print(f"  ❌ {method['name']} 失敗: {type(e).__name__}")
    
    return None

def main():
    """主測試函數"""
    print("="*70)
    print("Win10 SMTP 連接測試工具")
    print("="*70)
    print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. 讀取配置
    print("\n[1] 讀取配置文件 config.json...")
    config = load_config()
    if not config:
        print("❌ 無法讀取配置，測試中止")
        return False
    
    account = config["account"]
    print(f"✅ 配置讀取成功")
    print(f"   賬號: {account}")
    
    # 2. 測試TLSv1.2（主要修復）
    print("\n[2] 執行主要測試...")
    success = test_tlsv1_2(config)
    
    if not success:
        print("\n⚠️  主要測試失敗，嘗試備用方案...")
        alt_method = test_alternative_methods(config)
        
        if alt_method:
            print(f"\n✅ 找到可用的備用方案: {alt_method}")
            print("💡 請在 send_split.py 中使用此連接方式")
        else:
            print("\n❌ 所有連接方式都失敗")
            print("\n🔧 故障排除建議:")
            print("  1. 確認163郵箱授權碼正確（不是登錄密碼）")
            print("  2. 登錄網頁版163郵箱，檢查SMTP服務是否開啟")
            print("  3. 暫時關閉防火牆和殺毒軟件測試")
            print("  4. 嘗試更換網絡環境（如使用手機熱點）")
            print("  5. 等待一段時間再試（163可能有暫時限制）")
    
    # 3. 顯示結果
    print("\n" + "="*70)
    if success:
        print("🎉 測試成功！")
        print("\n💡 接下來:")
        print("  1. 按照同樣方式修改 send_split.py")
        print("  2. 使用 TLSv1.2 上下文")
        print("  3. 測試完整的分卷發送功能")
    else:
        print("❌ 測試失敗")
        print("\n📋 請將以上錯誤信息提供給技術支持")
    
    print(f"\n結束時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    return success

if __name__ == "__main__":
    try:
        result = main()
        
        # 等待用戶查看結果
        if result:
            print("\n✅ 測試成功！3秒後退出...")
            time.sleep(3)
        else:
            print("\n❌ 測試失敗，請查看上方錯誤信息")
            print("按 Enter 鍵退出...")
            input()
            
        sys.exit(0 if result else 1)
        
    except KeyboardInterrupt:
        print("\n\n測試被用戶中斷")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 測試程序錯誤: {e}")
        import traceback
        traceback.print_exc()
        input("\n按 Enter 鍵退出...")
        sys.exit(1)