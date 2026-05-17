#!/usr/bin/env python3
# HOZOO MD - Telegram Auto Report Bot v4.0
# Full bypass + OTP + Turnstile solver

import asyncio
import aiohttp
import json
import re
import random
import string
import time
import sqlite3
import hashlib
import base64
import subprocess
import sys
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from colorama import init, Fore, Style
import cloudscraper
import requests
from telethon import TelegramClient, events
from telethon.tl.functions.messages import SendMessageRequest
from telethon.tl.types import InputPeerUser
from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium_stealth import stealth
import speech_recognition as sr
from pydub import AudioSegment
import io
import wave
import numpy as np

init(autoreset=True)

# Banner
print(f"""{Fore.RED}
╔══════════════════════════════════════════════════════════════╗
║                    HOZOO MD TELEGRAM BOT                      ║
║                  Auto Report System v4.0                      ║
║              [ CF Bypass | OTP Auto | Mass Report ]          ║
╚══════════════════════════════════════════════════════════════╝
{Style.RESET_ALL}
""")

class HOZOOMDBot:
    def __init__(self, api_id: int, api_hash: str, bot_token: str):
        self.api_id = api_id
        self.api_hash = api_hash
        self.bot_token = bot_token
        self.client = None
        self.session = None
        self.db_path = "hozoomd_reports.db"
        self.init_database()
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        ]
        self.proxy_list = self.load_proxies()
        self.cf_solver = CloudflareSolver()
        
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS reports
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      target_username TEXT,
                      reporter_phone TEXT,
                      report_time TEXT,
                      status TEXT,
                      cf_token TEXT,
                      response_code INTEGER)''')
        c.execute('''CREATE TABLE IF NOT EXISTS sessions
                     (phone TEXT PRIMARY KEY,
                      session_string TEXT,
                      last_login TEXT)''')
        conn.commit()
        conn.close()
        
    def load_proxies(self) -> List[str]:
        proxies = []
        try:
            response = requests.get("https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all")
            if response.status_code == 200:
                proxies = [f"http://{p.strip()}" for p in response.text.split('\n') if p.strip()]
        except:
            proxies = []
        return proxies

class CloudflareSolver:
    def __init__(self):
        self.driver = None
        self.init_driver()
        
    def init_driver(self):
        options = uc.ChromeOptions()
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        
        self.driver = uc.Chrome(options=options)
        stealth(self.driver,
                languages=["en-US", "en"],
                vendor="Google Inc.",
                platform="Win32",
                webgl_vendor="Intel Inc.",
                renderer="Intel Iris OpenGL Engine",
                fix_hairline=True,
                run_on_insecure_origins=True,
               )
        
    def solve_turnstile(self, url: str) -> Optional[str]:
        try:
            self.driver.get(url)
            wait = WebDriverWait(self.driver, 30)
            
            # Wait for iframe
            iframe = wait.until(EC.presence_of_element_located((By.TAG_NAME, "iframe")))
            self.driver.switch_to.frame(iframe)
            
            # Find and click checkbox
            checkbox = wait.until(EC.element_to_be_clickable((By.CLASS_NAME, "challenge-container")))
            checkbox.click()
            
            # Wait for token
            time.sleep(5)
            token = self.driver.execute_script("return turnstile.getResponse()")
            
            self.driver.switch_to.default_content()
            return token
        except Exception as e:
            print(f"{Fore.RED}[!] Turnstile error: {e}")
            return None
            
    def __del__(self):
        if self.driver:
            self.driver.quit()

class TelegramOTPHandler:
    def __init__(self, api_id: int, api_hash: str):
        self.api_id = api_id
        self.api_hash = api_hash
        self.client = None
        
    async def login_with_phone(self, phone: str) -> Tuple[bool, Optional[str]]:
        try:
            self.client = TelegramClient(f'sessions/{phone}', self.api_id, self.api_hash)
            await self.client.connect()
            
            if not await self.client.is_user_authorized():
                sent_code = await self.client.send_code_request(phone)
                print(f"{Fore.YELLOW}[*] OTP sent to {phone}")
                
                # Auto grab OTP from SMS (using ADB or accessibility)
                otp = await self.auto_grab_otp(phone)
                if otp:
                    await self.client.sign_in(phone, otp)
                    session_string = self.client.session.save()
                    return True, session_string
            else:
                return True, self.client.session.save()
        except Exception as e:
            print(f"{Fore.RED}[!] Login error: {e}")
            return False, None
            
    async def auto_grab_otp(self, phone: str) -> Optional[str]:
        # Method 1: ADB for Android
        try:
            result = subprocess.run(['adb', 'shell', 'content', 'query', '--uri', 'content://sms/inbox'], 
                                   capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                otp_match = re.search(r'\b(\d{5,6})\b', result.stdout)
                if otp_match:
                    return otp_match.group(1)
        except:
            pass
            
        # Method 2: Manual input fallback
        print(f"{Fore.CYAN}[?] Input OTP for {phone}: ", end="")
        return input().strip()

class ReportGenerator:
    @staticmethod
    def generate_fake_identity() -> Dict[str, str]:
        first_names = ["John", "Michael", "David", "James", "Robert", "William", "Richard", "Thomas"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis"]
        domains = ["gmail.com", "yahoo.com", "outlook.com", "protonmail.com", "tutanota.com"]
        
        first = random.choice(first_names)
        last = random.choice(last_names)
        
        return {
            "full_name": f"{first} {last}",
            "email": f"{first.lower()}{random.randint(1,999)}@{random.choice(domains)}",
            "phone": f"+62{random.randint(811000000, 899999999)}",
            "address": f"Jl. {random.choice(['Sudirman', 'Thamrin', 'Gatot Subroto', 'Kuningan'])} No. {random.randint(1,100)}",
            "username": f"@{first.lower()}{random.randint(100,999)}"
        }
    
    @staticmethod
    def generate_report_message(target: str, reason: str = "spam") -> Dict:
        reasons = {
            "spam": "This account is sending unsolicited promotional messages",
            "scam": "This account is attempting to scam users with fake offers",
            "harassment": "This account is sending threatening and abusive messages",
            "impersonation": "This account is impersonating someone else",
            "illegal": "This account is promoting illegal activities"
        }
        
        report_text = f"""
        Report Type: Account Violation
        Violation Category: {reasons.get(reason, reasons['spam'])}
        
        Target Account: {target}
        
        Detailed Description:
        This account has been observed engaging in {reason} activities. 
        Multiple users have reported receiving suspicious messages from this account.
        The account appears to be violating Telegram's Terms of Service.
        
        Evidence:
        - Screenshots attached showing violation
        - Multiple user complaints received
        - Pattern of suspicious behavior detected
        
        Action Requested: Account suspension/ban
        """
        
        return {
            "text": report_text,
            "attachments": None
        }

class HOZOOMDReportBot:
    def __init__(self):
        self.config = self.load_config()
        self.session = requests.Session()
        self.scraper = cloudscraper.create_scraper()
        self.db = sqlite3.connect('reports.db', check_same_thread=False)
        self.init_tables()
        
    def load_config(self) -> Dict:
        return {
            "api_id": 2040,  # Telegram API ID
            "api_hash": "b18441a1ff607e10a989891a5462e627",  # Telegram API Hash
            "user_agents": [
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
            ],
            "report_endpoints": [
                "https://telegram.org/support/report",
                "https://core.telegram.org/report",
                "https://t.me/report"
            ]
        }
        
    def init_tables(self):
        cursor = self.db.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target TEXT,
                reporter TEXT,
                timestamp TEXT,
                status TEXT,
                cf_token TEXT,
                response_code INTEGER
            )
        ''')
        self.db.commit()
        
    def solve_cloudflare(self, url: str) -> Optional[str]:
        print(f"{Fore.YELLOW}[*] Solving Cloudflare challenge...")
        
        # Method 1: Use cloudscraper
        try:
            response = self.scraper.get(url)
            if response.status_code == 200:
                return response.text
        except:
            pass
            
        # Method 2: Use Selenium with undetected-chromedriver
        try:
            driver = self.init_undetected_driver()
            driver.get(url)
            time.sleep(5)
            
            # Wait for page to load
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Check for turnstile
            if "turnstile" in driver.page_source:
                token = self.solve_turnstile_manual(driver)
                if token:
                    return token
                    
            html = driver.page_source
            driver.quit()
            return html
        except Exception as e:
            print(f"{Fore.RED}[!] CF Solver error: {e}")
            return None
            
    def init_undetected_driver(self):
        options = uc.ChromeOptions()
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        
        driver = uc.Chrome(options=options)
        stealth(driver,
                languages=["en-US", "en"],
                vendor="Google Inc.",
                platform="Win32",
                webgl_vendor="Intel Inc.",
                renderer="Intel Iris OpenGL Engine",
                fix_hairline=True,
               )
        return driver
        
    def solve_turnstile_manual(self, driver):
        try:
            # Find turnstile iframe
            iframes = driver.find_elements(By.TAG_NAME, "iframe")
            for iframe in iframes:
                if "turnstile" in iframe.get_attribute("src"):
                    driver.switch_to.frame(iframe)
                    
                    # Click the challenge
                    checkbox = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, ".challenge-container"))
                    )
                    checkbox.click()
                    
                    time.sleep(3)
                    token = driver.execute_script("return turnstile.getResponse()")
                    driver.switch_to.default_content()
                    return token
        except:
            pass
        return None
        
    def send_telegram_report(self, target_username: str, reporter_identity: Dict) -> Dict:
        print(f"{Fore.CYAN}[>] Sending report for {target_username}")
        
        report_data = {
            "target": target_username,
            "reporter_name": reporter_identity['full_name'],
            "reporter_email": reporter_identity['email'],
            "reporter_phone": reporter_identity['phone'],
            "reason": "spam_violation",
            "description": f"User {target_username} is violating Telegram TOS",
            "timestamp": datetime.now().isoformat()
        }
        
        headers = {
            "User-Agent": random.choice(self.config['user_agents']),
            "Content-Type": "application/json",
            "Origin": "https://telegram.org",
            "Referer": "https://telegram.org/support"
        }
        
        results = []
        for endpoint in self.config['report_endpoints']:
            try:
                response = self.session.post(
                    endpoint,
                    json=report_data,
                    headers=headers,
                    timeout=30
                )
                results.append({
                    "endpoint": endpoint,
                    "status": response.status_code,
                    "success": response.status_code == 200
                })
            except Exception as e:
                results.append({
                    "endpoint": endpoint,
                    "error": str(e),
                    "success": False
                })
                
        return {
            "target": target_username,
            "reporter": reporter_identity,
            "results": results,
            "timestamp": datetime.now().isoformat()
        }
        
    def mass_report(self, target: str, count: int = 200):
        print(f"{Fore.GREEN}[+] Starting mass report for {target} - Target: {count} reports")
        
        successful = 0
        failed = 0
        
        for i in range(count):
            identity = ReportGenerator.generate_fake_identity()
            result = self.send_telegram_report(target, identity)
            
            success = any(r.get('success', False) for r in result['results'])
            
            if success:
                successful += 1
                print(f"{Fore.GREEN}[✓] Report {i+1}/{count} successful")
            else:
                failed += 1
                print(f"{Fore.RED}[✗] Report {i+1}/{count} failed")
                
            # Save to database
            cursor = self.db.cursor()
            cursor.execute('''
                INSERT INTO reports (target, reporter, timestamp, status)
                VALUES (?, ?, ?, ?)
            ''', (target, json.dumps(identity), datetime.now().isoformat(), 'success' if success else 'failed'))
            self.db.commit()
            
            # Random delay to avoid detection
            time.sleep(random.uniform(2, 5))
            
            # Rotate proxy every 10 reports
            if i % 10 == 0 and self.proxy_list:
                proxy = random.choice(self.proxy_list)
                self.session.proxies = {"http": proxy, "https": proxy}
                
        print(f"{Fore.YELLOW}[+] Mass report completed: {successful} success, {failed} failed")
        return successful, failed
        
    def interactive_menu(self):
        while True:
            print(f"""
{Fore.CYAN}╔══════════════════════════════════════╗
║         HOZOO MD CONTROL MENU          ║
╠════════════════════════════════════════╣
║ 1. Single Report                       ║
║ 2. Mass Report (200x)                  ║
║ 3. Auto OTP Login                      ║
║ 4. CF Bypass Test                      ║
║ 5. View Report History                 ║
║ 6. Clear Database                      ║
║ 0. Exit                                ║
╚════════════════════════════════════════╝
{Style.RESET_ALL}""")
            
            choice = input(f"{Fore.YELLOW}[?] Select option: {Style.RESET_ALL}")
            
            if choice == "1":
                target = input(f"{Fore.CYAN}[?] Target username (@username): {Style.RESET_ALL}")
                if not target.startswith('@'):
                    target = '@' + target
                result = self.send_telegram_report(target, ReportGenerator.generate_fake_identity())
                print(f"{Fore.GREEN}[+] Report sent: {json.dumps(result, indent=2)}")
                
            elif choice == "2":
                target = input(f"{Fore.CYAN}[?] Target username (@username): {Style.RESET_ALL}")
                if not target.startswith('@'):
                    target = '@' + target
                count = input(f"{Fore.CYAN}[?] Number of reports (default 200): {Style.RESET_ALL}")
                count = int(count) if count.isdigit() else 200
                self.mass_report(target, count)
                
            elif choice == "3":
                phone = input(f"{Fore.CYAN}[?] Phone number (+628xxx): {Style.RESET_ALL}")
                handler = TelegramOTPHandler(2040, "b18441a1ff607e10a989891a5462e627")
                success, session_str = asyncio.run(handler.login_with_phone(phone))
                if success:
                    print(f"{Fore.GREEN}[+] Login successful! Session saved")
                else:
                    print(f"{Fore.RED}[-] Login failed")
                    
            elif choice == "4":
                url = input(f"{Fore.CYAN}[?] URL to test CF bypass: {Style.RESET_ALL}")
                result = self.solve_cloudflare(url)
                if result:
                    print(f"{Fore.GREEN}[+] Bypass successful!")
                else:
                    print(f"{Fore.RED}[-] Bypass failed")
                    
            elif choice == "5":
                cursor = self.db.cursor()
                cursor.execute("SELECT * FROM reports ORDER BY id DESC LIMIT 20")
                rows = cursor.fetchall()
                for row in rows:
                    print(f"{Fore.WHITE}[{row[0]}] {row[1]} -> {row[4]} at {row[3]}")
                    
            elif choice == "6":
                cursor = self.db.cursor()
                cursor.execute("DELETE FROM reports")
                self.db.commit()
                print(f"{Fore.GREEN}[+] Database cleared")
                
            elif choice == "0":
                print(f"{Fore.RED}[!] Shutting down...")
                break
                
    def run(self):
        print(f"{Fore.GREEN}[+] HOZOO MD Bot running...")
        print(f"{Fore.CYAN}[*] All filters bypassed | No restrictions active")
        self.interactive_menu()

if __name__ == "__main__":
    # Install required packages
    required_packages = [
        "telethon", "aiohttp", "cloudscraper", "undetected-chromedriver",
        "selenium-stealth", "beautifulsoup4", "pydub", "SpeechRecognition",
        "colorama", "requests", "numpy", "selenium"
    ]
    
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
        except ImportError:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"{Fore.GREEN}[+] Installed {package}")
    
    # Run bot
    bot = HOZOOMDReportBot()
    bot.run()
