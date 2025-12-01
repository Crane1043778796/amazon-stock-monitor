import requests
from bs4 import BeautifulSoup
import time
import random
import datetime
import os
import sys
import json

# ================= 配置处理 =================

CONFIG_FILE = "config.json"

def load_or_create_config():
    """
    读取配置文件，如果不存在则让用户输入并生成
    """
    # 如果配置文件存在，直接读取
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                print(f"✅ 已加载配置文件: {CONFIG_FILE}")
                return config
        except Exception:
            print("❌ 配置文件损坏，请重新输入配置。")

    # 如果不存在，或者损坏，提示用户输入
    print("="*50)
    print("欢迎使用亚马逊库存监控小工具 (通用版)")
    print("="*50)
    
    url = input("请输入要监控的亚马逊商品链接 (回车确认):\n").strip()
    while not url.startswith("http"):
        print("❌ 链接格式不对，必须以 http 或 https 开头")
        url = input("请重新输入链接:\n").strip()
        
    bark_key = input("\n请输入 Bark 推送 Key (如果没有请直接回车跳过):\n").strip()
    
    config = {
        "url": url,
        "bark_key": bark_key
    }
    
    # 保存配置
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)
        print(f"\n✅ 配置已保存到 {CONFIG_FILE}，下次运行将自动加载。")
        print("如果要修改配置，请删除文件夹里的 config.json 文件。\n")
        time.sleep(2)
    except Exception as e:
        print(f"⚠️ 无法保存配置文件: {e}")
        
    return config

# 加载配置
user_config = load_or_create_config()
URL = user_config["url"]
BARK_KEY = user_config["bark_key"]
LOG_FILE = "monitor_log.txt"

# 伪装 Header
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,ja;q=0.8,en;q=0.7",
    "Connection": "keep-alive",
}

session = requests.Session()
session.headers.update(HEADERS)

# ================= 功能函数 =================

def write_log(message):
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # 打印到屏幕
    # print(f"[{timestamp}] {message}") 
    # 写入文件
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")

def play_sound():
    if os.name == 'nt':
        import winsound
        winsound.Beep(1000, 500)
    else:
        os.system('afplay /System/Library/Sounds/Glass.aiff') 

def send_notification(title, body):
    if not BARK_KEY: return
    try:
        requests.get(f"https://api.day.app/{BARK_KEY}/{title}/{body}", timeout=5)
    except:
        pass

def check_stock():
    try:
        response = session.get(URL, timeout=10)
        
        if "Robot Check" in response.text or "请输入您在下方看到的字符" in response.text:
            return "CAPTCHA"

        soup = BeautifulSoup(response.content, "html.parser")
        buy_button = soup.find(id="add-to-cart-button")
        buybox_see_all = soup.find(id="buybox-see-all-buying-choices")
        
        availability_div = soup.find(id="availability")
        availability_text = availability_div.get_text().strip().lower() if availability_div else ""

        if buy_button: return True
        if buybox_see_all: return True
        
        out_of_stock_keywords = ["缺货", "currently unavailable", "在庫なし", "temporarily out of stock"]
        for keyword in out_of_stock_keywords:
            if keyword in availability_text:
                return False 

        return False # 默认无货

    except Exception as e:
        write_log(f"网络错误: {e}")
        return None

# ================= 主程序 =================

def main():
    print("-" * 50)
    print(f"🚀 开始监控: {URL[:40]}...")
    print(f"📝 日志文件: {LOG_FILE}")
    print("🛑 关闭请直接点击右上角 X")
    print("-" * 50)

    has_notified = False

    while True:
        try:
            is_in_stock = check_stock()
            current_time = datetime.datetime.now().strftime('%H:%M:%S')
            
            if is_in_stock == "CAPTCHA":
                print(f"[{current_time}] ⚠️ 触发验证码，等待 2 分钟...")
                time.sleep(120)
                continue

            # --- 有货 ---
            if is_in_stock is True:
                print(f"\n🔥 [{current_time}] 有货！！！(报警中...)")
                
                if not has_notified:
                    write_log("发现有货，开始报警")
                    send_notification("亚马逊有货啦", "赶紧去买！")
                    has_notified = True
                
                for _ in range(3): 
                    play_sound()
                    time.sleep(0.5)
                
                time.sleep(5) # 有货时快频检测
            
            # --- 无货 ---
            else:
                if has_notified:
                    write_log("商品变回无货，停止报警")
                    has_notified = False

                status = "无货" if is_in_stock is False else "错误"
                print(f"[{current_time}] 状态: {status}")
                
                # 随机休息 30-60秒
                wait_time = random.randint(30, 60)
                # 倒计时显示
                print(f" -> 等待 {wait_time} 秒...", end="\r") 
                time.sleep(wait_time)
                # 清除倒计时行
                print(" " * 30, end="\r")

        except KeyboardInterrupt:
            sys.exit()
        except Exception as e:
            print(f"错误: {e}")
            time.sleep(30)

if __name__ == "__main__":
    main()