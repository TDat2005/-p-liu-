import requests
import time
from urllib.parse import urlparse

class CaptchaSolver:
    def __init__(self, yescaptcha_client_key: str, discord_token: str):
        self.api_key = yescaptcha_client_key
        self.discord_token = discord_token
        self.site_key = "a6a1d5ce-612d-472d-8e37-7601408fbc09"
        self.page_url = "https://owobot.com"
        self.auth_url = "https://discord.com/api/v9/oauth2/authorize?client_id=408785106942164992&response_type=code&redirect_uri=https://owobot.com/api/auth/discord/redirect&scope=identify guilds"
        
    def solve_link(self) -> bool:
        """
        Luồng giả lập OAuth và gọi Yes-Captcha.
        Trả về True nếu giải thành công, False nếu thất bại.
        """
        if not self.api_key:
            print("Chưa cấu hình Yes-Captcha Client Key!")
            return False
            
        print("[INFO] Bắt đầu giải Web Captcha qua Yes-Captcha...")
        
        # Tạo session để lưu Cookies
        session = requests.Session()
        session.headers.update({
            "Authorization": self.discord_token,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        
        try:
            # 1. OAuth2 Authorize
            auth_payload = {
                "authorize": True,
                "permissions": "0",
                "integration_type": 0,
                "location_context": {"guild_id": "10000", "channel_id": "10000", "channel_type": 10000}
            }
            res_auth = session.post(self.auth_url, json=auth_payload)
            if res_auth.status_code != 200:
                print(f"[ERROR] Discord OAuth failed (Status {res_auth.status_code})")
                return False
                
            redirect_url = res_auth.json().get("location")
            if redirect_url:
                # 2. Truy cập redirect để lấy Cookies của owobot.com
                session.get(redirect_url)
            else:
                print("[ERROR] Không lấy được Redirect URL từ Discord OAuth")
                return False

            # 3. Gửi request lấy token giải từ Yes-Captcha
            payload = {
                "clientKey": self.api_key,
                "task": {
                    "type": "HCaptchaTaskProxyless",
                    "websiteURL": self.page_url,
                    "websiteKey": self.site_key
                },
                "softID": 94493
            }
            
            res_create = requests.post("https://api.yescaptcha.com/createTask", json=payload).json()
            if res_create.get("errorId") != 0:
                print(f"[ERROR] Yes-Captcha Create Task Failed: {res_create.get('errorDescription')}")
                return False
                
            task_id = res_create.get("taskId")
            print(f"[INFO] Yes-Captcha Task ID: {task_id}. Đang chờ giải...")
            
            # 4. Chờ Yes-Captcha giải
            solution = None
            for _ in range(60): # Chờ tối đa 120 giây
                time.sleep(2)
                res_result = requests.post("https://api.yescaptcha.com/getTaskResult", json={
                    "clientKey": self.api_key,
                    "taskId": task_id
                }).json()
                
                # Kiểm tra có lỗi từ API
                if res_result.get("errorId", 0) > 0:
                    err_code = res_result.get("errorCode", "UNKNOWN_ERROR")
                    err_desc = res_result.get("errorDescription", "")
                    print(f"[ERROR] Yes-Captcha lỗi: {err_code} - {err_desc}")
                    return False
                
                # Kiểm tra nếu đã giải xong
                if res_result.get("status", "").lower() == "ready" or "solution" in res_result:
                    solution_obj = res_result.get("solution", {})
                    solution = solution_obj.get("gRecaptchaResponse") or solution_obj.get("token")
                    break
                elif res_result.get("status", "").lower() == "failed":
                    print("[ERROR] Yes-Captcha không thể giải captcha này!")
                    return False
                    
            if not solution:
                print("[ERROR] Quá thời gian chờ giải Captcha!")
                return False
                
            print("[INFO] Đã giải xong Captcha. Đang gửi kết quả lên OwO...")
            
            # 5. POST solution lên trang OwO
            verify_url = "https://owobot.com/api/captcha/verify"
            verify_payload = {"token": solution}
            session.headers.update({
                "Referer": "https://owobot.com/captcha",
                "Origin": "https://owobot.com"
            })
            # Remove Authorization header for owobot endpoints
            if "Authorization" in session.headers:
                del session.headers["Authorization"]
                
            res_verify = session.post(verify_url, json=verify_payload)
            if res_verify.status_code == 200:
                print("[INFO] Nộp Captcha cho OwO thành công!")
                return True
            else:
                print(f"[ERROR] Nộp Captcha thất bại (Status {res_verify.status_code})")
                return False
                
        except Exception as e:
            print(f"[ERROR] Quá trình giải Captcha gặp lỗi: {e}")
            return False

class TwoCaptchaSolver:
    def __init__(self, api_key: str, discord_token: str):
        self.api_key = api_key
        self.discord_token = discord_token
        self.site_key = "a6a1d5ce-612d-472d-8e37-7601408fbc09"
        self.page_url = "https://owobot.com"
        self.auth_url = "https://discord.com/api/v9/oauth2/authorize?client_id=408785106942164992&response_type=code&redirect_uri=https://owobot.com/api/auth/discord/redirect&scope=identify guilds"

    def solve_link(self) -> bool:
        if not self.api_key:
            print("Chưa cấu hình 2Captcha API Key!")
            return False
            
        print("[INFO] Bắt đầu giải Web Captcha qua 2Captcha...")
        
        session = requests.Session()
        session.headers.update({
            "Authorization": self.discord_token,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        
        try:
            # 1. OAuth2 Authorize
            auth_payload = {
                "authorize": True,
                "permissions": "0",
                "integration_type": 0,
                "location_context": {"guild_id": "10000", "channel_id": "10000", "channel_type": 10000}
            }
            res_auth = session.post(self.auth_url, json=auth_payload)
            if res_auth.status_code != 200:
                print(f"[ERROR] Discord OAuth failed (Status {res_auth.status_code})")
                return False
                
            redirect_url = res_auth.json().get("location")
            if redirect_url:
                session.get(redirect_url)
            else:
                print("[ERROR] Không lấy được Redirect URL từ Discord OAuth")
                return False

            # 3. Gửi request lấy token giải từ 2Captcha
            payload = {
                "clientKey": self.api_key,
                "task": {
                    "type": "HCaptchaTaskProxyless",
                    "websiteURL": self.page_url,
                    "websiteKey": self.site_key
                }
            }
            
            res_create = requests.post("https://api.2captcha.com/createTask", json=payload).json()
            if res_create.get("errorId") != 0:
                print(f"[ERROR] 2Captcha Create Task Failed: {res_create.get('errorDescription')}")
                return False
                
            task_id = res_create.get("taskId")
            print(f"[INFO] 2Captcha Task ID: {task_id}. Đang chờ giải...")
            
            # 4. Chờ 2Captcha giải
            solution = None
            for _ in range(60): # Chờ tối đa 120 giây
                time.sleep(2)
                res_result = requests.post("https://api.2captcha.com/getTaskResult", json={
                    "clientKey": self.api_key,
                    "taskId": task_id
                }).json()
                
                # Kiểm tra có lỗi từ API
                if res_result.get("errorId", 0) > 0:
                    err_code = res_result.get("errorCode", "UNKNOWN_ERROR")
                    err_desc = res_result.get("errorDescription", "")
                    print(f"[ERROR] 2Captcha lỗi: {err_code} - {err_desc}")
                    return False
                
                # Kiểm tra nếu đã giải xong
                if res_result.get("status", "").lower() == "ready" or "solution" in res_result:
                    solution_obj = res_result.get("solution", {})
                    solution = solution_obj.get("gRecaptchaResponse") or solution_obj.get("token")
                    break
                    
            if not solution:
                print("[ERROR] Quá thời gian chờ giải Captcha bằng 2Captcha!")
                return False
                
            print("[INFO] Đã giải xong bằng 2Captcha. Đang gửi kết quả lên OwO...")
            
            # 5. POST solution lên trang OwO
            verify_url = "https://owobot.com/api/captcha/verify"
            verify_payload = {"token": solution}
            session.headers.update({
                "Referer": "https://owobot.com/captcha",
                "Origin": "https://owobot.com"
            })
            if "Authorization" in session.headers:
                del session.headers["Authorization"]
                
            res_verify = session.post(verify_url, json=verify_payload)
            if res_verify.status_code == 200:
                print("[INFO] Nộp Captcha cho OwO thành công!")
                return True
            else:
                print(f"[ERROR] Nộp Captcha thất bại (Status {res_verify.status_code})")
                return False
                
        except Exception as e:
            print(f"[ERROR] Quá trình giải 2Captcha gặp lỗi: {e}")
            return False
