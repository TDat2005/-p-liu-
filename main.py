#!/usr/bin/python

from os import execl, name, system
from sys import executable, argv, stdout
try:
	stdout.reconfigure(encoding='utf-8')
except:
	pass
from signal import signal, SIGINT
from time import sleep, strftime, localtime, time
from datetime import timedelta
import atexit
import random
import subprocess
import os as _os
from re import findall
from base64 import b64encode
import json
from webbrowser import open as open_browser
import cv2
import numpy as np

from menu import UI
from color import color
from data import data
from gems import gems
from exception import exception
try:
	from requests import get
	from inputimeout import inputimeout, TimeoutOccurred
	import discum
	from discum.utils.slash import SlashCommander
except:
	from setup import install
	install()
	from requests import get
	from inputimeout import inputimeout, TimeoutOccurred
	import discum
	from discum.utils.slash import SlashCommander

wbm=[14,17]
ui = UI()
client = data()
is_loop_running = False

def signal_handler(sig: object, frame: object):
	ui.slowPrinting(f"\n{color.warning}[INFO] {color.reset}Ai đó vừa bấm Ctrl+C, nhưng tính năng tự huỷ đã bị vô hiệu hoá! Bot vẫn chạy trâu bò!")
	# Không raise KeyboardInterrupt nữa để chặn đứng Ctrl+C

signal(SIGINT, signal_handler)

bot = discum.Client(token=client.token, log=False, user_agent=[
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/84.0.4147.105 Safari/537.36/PAsMWa7l-11',
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/84.0.4147.135 YaBrowser/20.8.3.115 Yowser/2.5 Safari/537.36',
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:60.7.2) Gecko/20100101 / Firefox/60.7.2'])

def slash(command: str) -> None:
        slashCmds = bot.getSlashCommands(client.OwOID).json()
        s = SlashCommander(slashCmds, application_id=client.OwOID)
        data = s.get([command])
        bot.triggerSlashCommand(client.OwOID, channelID=client.channel, data=data, guildID=client.guildID)

Gems = gems(bot, client)
client.check()

try:
	import web_server
	web_server.set_bot_client(client)
	web_server.set_bot_instance(bot, Gems)
	web_server.start_web_server()
except Exception as e:
	print("Could not start Web Server:", e)

system('cls' if name == 'nt' else 'clear')
ui.slowPrinting(f"{color.okgreen}[AUTO-START] Khởi động bot...{color.reset}")

def at() -> str:
	return f'\033[0;43m{strftime("%d %b %Y %H:%M:%S", localtime())}\033[0;21m'

def save_stats():
	import json, os
	try:
		with open(f"{os.getcwd()}/stats.json", "w", encoding="utf-8") as f:
			json.dump({
				'totalcmd': getattr(client, 'totalcmd', 0),
				'totaltext': getattr(client, 'totaltext', 0),
				'totalhunt': getattr(client, 'totalhunt', 0),
				'totalbattle': getattr(client, 'totalbattle', 0),
				'totalpray': getattr(client, 'totalpray', 0)
			}, f)
	except:
		pass

def getMessages(num: int=1, channel: str=client.channel) -> object:
	messageObject = None
	retries = 0
	while not messageObject and retries <= 10:
		messageObject = bot.getMessages(channel, num=num)
		messageObject = messageObject.json()
		if not isinstance(messageObject, list):
			messageObject = None
			retries += 1
		else:
			break
	return messageObject if isinstance(messageObject, list) else []
@bot.gateway.command
def on_ready(resp: object) -> None:
	if resp.event.ready_supplemental:
		client.guildID = bot.getChannel(client.channel).json().get('guild_id')
		import requests
		r = requests.post('https://discord.com/api/v9/users/@me/channels', headers={"Authorization": client.token}, json={"recipient_id": client.OwOID})
		if r.ok:
			client.dmsID = r.json()['id']
		user = client.user
		ui.slowPrinting(f"Logged in as {user.get('username')}#{user.get('discriminator', '0')}")
		global is_loop_running
		if not is_loop_running:
			is_loop_running = True
			import threading
			threading.Thread(target=loopie, daemon=True).start()
		else:
			ui.slowPrinting(f"{color.okblue}[INFO]{color.reset} Reconnected to Gateway.")

@bot.gateway.command
def security(resp: object) -> None:
	result = None
	if resp.event.message:
		result = issuechecker(resp)
	if result and result == "solved":
		ui.slowPrinting(f'{color.okcyan}[INFO] {color.reset}Captcha Solved. Starting To Run Again')
		sleep(2)
		client.stopped = False
		client.owo_was_offline = False
		
		if getattr(client, '_pending_huntbot_reminder', False):
			client._pending_huntbot_reminder = False
			ui.slowPrinting(f"{at()}{color.okcyan}[INFO] {color.reset}Bắt đầu thu thập HuntBot bị nhỡ trong lúc giải Captcha...")
			def huntbot_sequence_delayed():
				from time import sleep
				import random
				if getattr(client, 'stopped', False): return
				bot.sendMessage(client.channel, "ohb")
				sleep(random.uniform(4.5, 6.0))
				if getattr(client, 'stopped', False): return
				cash = getattr(client, 'huntbot_cash', '24h')
				bot.sendMessage(client.channel, f"ohb {cash}")
			import threading
			threading.Thread(target=huntbot_sequence_delayed, daemon=True).start()
	elif result == "captcha":
		client.stopped = True

		# === Cảnh báo qua Telegram Bot API (spam tin nhắn liên tục) ===
		tg_bot = getattr(client, 'telegram_bot', {})
		if tg_bot.get('enable') and tg_bot.get('bot_token') and tg_bot.get('chat_id'):
			import threading
			def _tg_spam():
				try:
					from requests import post
					token = tg_bot['bot_token']
					chat_id = tg_bot['chat_id']
					api_url = f"https://api.telegram.org/bot{token}/sendMessage"
					emojis = ["🚨", "⚠️", "🔴", "❗", "📢", "🆘"]
					for i in range(30):  # Spam 30 lần, ~1.5 phút
						if not client.stopped:
							break
						emoji = emojis[i % len(emojis)]
						msg = f"{emoji} *BÁO ĐỘNG CAPTCHA!*\n\n🤖 Bot OwO phát hiện Captcha!\n📍 Channel: {client.channel}\n⏰ Lần thứ: {i+1}/30\n\n👉 Vào giải ngay!"
						try:
							post(api_url, json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"}, timeout=5)
						except:
							pass
						sleep(3)
					ui.slowPrinting(f"{color.okgreen}[Telegram Bot] Đã gửi cảnh báo captcha!{color.reset}")
				except Exception as ex:
					ui.slowPrinting(f"{color.fail}[ERROR] Telegram Bot error: {ex}{color.reset}")
			threading.Thread(target=_tg_spam, daemon=True).start()

		# === Cảnh báo qua Ntfy.sh (bypass DND) ===
		ntfy_cfg = getattr(client, 'ntfy', {})
		if ntfy_cfg.get('enable') and ntfy_cfg.get('topic'):
			import threading
			def _ntfy_alert():
				try:
					from requests import post
					server = ntfy_cfg.get('server', 'https://ntfy.sh').rstrip('/')
					topic = ntfy_cfg['topic']
					ntfy_url = f"{server}/{topic}"
					for i in range(5):  # Giảm xuống 5 lần, tổng thời gian ~1 phút
						if not client.stopped:
							break
						try:
							post(ntfy_url, 
							data=f"BAO DONG CAPTCHA #{i+1}! Bot OwO can giai captcha ngay! Channel: {client.channel}".encode('utf-8'),
							headers={
								"Title": "BAO DONG CAPTCHA - OwO Bot",
								"Priority": "urgent",
								"Tags": "warning,rotating_light",
							}, timeout=5)
						except:
							pass
						sleep(12) # Tăng khoảng cách gửi tin để tránh bị rate limit
					ui.slowPrinting(f"{color.okgreen}[Ntfy] Đã gửi cảnh báo captcha!{color.reset}")
				except Exception as ex:
					ui.slowPrinting(f"{color.fail}[ERROR] Ntfy error: {ex}{color.reset}")
			threading.Thread(target=_ntfy_alert, daemon=True).start()

		try:
			import platform
			import os
			ui.slowPrinting(f"{color.warning}[ALARM] Phát âm thanh báo động Captcha!{color.reset}")
			if platform.system() == "Windows":
				import winsound
				for _ in range(5):
					winsound.Beep(2500, 1000)
					sleep(0.2)
			else:
				# === Termux Alarm — chạy trên thread riêng để không block ===
				import threading
				def _alarm_loop():
					# Bước 1: Tăng âm lượng
					os.system("termux-volume music 15 2>/dev/null")
					os.system("termux-volume alarm 15 2>/dev/null")
					os.system("termux-volume ring 15 2>/dev/null")
					
					# Bước 2: Gửi notification với sound (đáng tin cậy nhất)
					os.system('termux-notification --title "⚠️ CAPTCHA" --content "Có Captcha! Vào giải ngay!" --priority high --sound --vibrate 1000,500,1000,500,1000 --id captcha_alarm 2>/dev/null')
					
					# Bước 3: Loop kêu liên tục
					for i in range(20):
						if not client.stopped:
							break  # Captcha đã được giải
						# Vibrate
						os.system("termux-vibrate -d 1000 -f 2>/dev/null")
						# Toast
						os.system("termux-toast -b red -c white '⚠️ BÁO ĐỘNG CAPTCHA!' 2>/dev/null")
						# TTS (chạy nền để không block)
						if i % 3 == 0:  # Mỗi ~4.5 giây nói 1 lần
							os.system("termux-tts-speak 'Báo động! Có Captcha!' &")
						# Beep bằng echo (hoạt động trên mọi terminal)
						os.system("echo -e '\a'")
						sleep(1.5)
				
				threading.Thread(target=_alarm_loop, daemon=True).start()
		except Exception as e:
			ui.slowPrinting(f"{color.fail}[ERROR] Alarm lỗi: {e}{color.reset}")
			
		ui.slowPrinting(f"{color.okcyan}[INFO] {color.reset}Đang đợi bạn giải captcha... Tool sẽ tự động tiếp tục sau khi giải xong.")

def get_ai_response(api_key: str, user_message: str, system_instruction: str = "", provider: str = "gemini", model: str = "") -> str:
	if not hasattr(client, '_ai_lock'):
		import threading
		client._ai_lock = threading.Lock()
		
	with client._ai_lock:
		# Giới hạn gọi AI tối đa 1 lần mỗi 12 giây để tránh lỗi 429 (Rate Limit 5 RPM của Gemini Free Tier)
		if not hasattr(client, '_last_ai_request_time'):
			client._last_ai_request_time = 0.0
		
		now = time()
		if now - client._last_ai_request_time < 12.0:
			# Trả về None để dùng cụm từ random cứu cánh, tránh spam làm khóa API
			return None
			
		client._last_ai_request_time = now

	import requests
	import re as _re
	# Dọn mention tags Discord <@123456> ra khỏi tin nhắn
	clean_msg = _re.sub(r'<@!?\d+>', '', user_message).strip()
	if not clean_msg:
		return None

	provider_lower = provider.lower()
	
	try:
		if provider_lower in ["pollinations", "free"]:
			use_model = model if model else "openai"
			url = "https://text.pollinations.ai/"
			payload = {
				"messages": [],
				"model": use_model
			}
			if system_instruction:
				payload["messages"].append({"role": "system", "content": system_instruction})
			payload["messages"].append({"role": "user", "content": clean_msg})
			
			res = requests.post(url, json=payload, timeout=15)
			if res.ok:
				return res.text.strip()
			else:
				ui.slowPrinting(f"{at()}{color.warning} [AI ERROR] {color.reset} Pollinations trả về {res.status_code}: {res.text[:150]}")

		elif provider_lower == "gemini":
			use_model = model if model else "gemini-2.5-flash"
			url = f"https://generativelanguage.googleapis.com/v1beta/models/{use_model}:generateContent?key={api_key}"
			headers = {"Content-Type": "application/json"}
			payload = {
				"contents": [
					{
						"parts": [
							{"text": clean_msg}
						]
					}
				]
			}
			if system_instruction:
				payload["systemInstruction"] = {
					"parts": [
						{"text": system_instruction}
					]
				}
			res = requests.post(url, json=payload, headers=headers, timeout=15)
			if res.ok:
				data = res.json()
				text = data['candidates'][0]['content']['parts'][0]['text']
				return text.strip()
			else:
				ui.slowPrinting(f"{at()}{color.warning} [AI ERROR] {color.reset} Gemini trả về {res.status_code}: {res.text[:150]}")
				ui.slowPrinting(f"{at()}{color.okcyan} [AI FALLBACK] {color.reset} Tự động chuyển sang dùng Pollinations (Free)...")
				try:
					fb_url = "https://text.pollinations.ai/"
					fb_payload = {"messages": [], "model": "openai"}
					if system_instruction: fb_payload["messages"].append({"role": "system", "content": system_instruction})
					fb_payload["messages"].append({"role": "user", "content": clean_msg})
					res_fb = requests.post(fb_url, json=fb_payload, timeout=15)
					if res_fb.ok: return res_fb.text.strip()
				except Exception as ex:
					ui.slowPrinting(f"{at()}{color.warning} [AI FALLBACK ERROR] {color.reset} Pollinations cũng lỗi: {ex}")
				
		elif provider_lower == "openrouter":
			use_model = model if model else "openrouter/free"
			url = "https://openrouter.ai/api/v1/chat/completions"
			headers = {
				"Authorization": f"Bearer {api_key}",
				"Content-Type": "application/json",
				"HTTP-Referer": "https://github.com/discum/selfbot",
				"X-Title": "Discord Selfbot"
			}
			messages = []
			if system_instruction:
				messages.append({"role": "system", "content": system_instruction})
			messages.append({"role": "user", "content": clean_msg})
			
			payload = {
				"model": use_model,
				"messages": messages
			}
			res = requests.post(url, json=payload, headers=headers, timeout=15)
			if res.ok:
				data = res.json()
				text = data['choices'][0]['message']['content']
				return text.strip()
			else:
				ui.slowPrinting(f"{at()}{color.warning} [AI ERROR] {color.reset} OpenRouter trả về {res.status_code}: {res.text[:150]}")
				
		elif provider_lower == "groq":
			use_model = model if model else "llama-3.3-70b-versatile"
			url = "https://api.groq.com/openai/v1/chat/completions"
			headers = {
				"Authorization": f"Bearer {api_key}",
				"Content-Type": "application/json"
			}
			messages = []
			if system_instruction:
				messages.append({"role": "system", "content": system_instruction})
			messages.append({"role": "user", "content": clean_msg})
			
			payload = {
				"model": use_model,
				"messages": messages
			}
			res = requests.post(url, json=payload, headers=headers, timeout=15)
			if res.ok:
				data = res.json()
				text = data['choices'][0]['message']['content']
				return text.strip()
			else:
				ui.slowPrinting(f"{at()}{color.warning} [AI ERROR] {color.reset} Groq trả về {res.status_code}: {res.text[:150]}")
				
		elif provider_lower == "deepseek":
			use_model = model if model else "deepseek-chat"
			url = "https://api.deepseek.com/chat/completions"
			headers = {
				"Authorization": f"Bearer {api_key}",
				"Content-Type": "application/json"
			}
			messages = []
			if system_instruction:
				messages.append({"role": "system", "content": system_instruction})
			messages.append({"role": "user", "content": clean_msg})
			
			payload = {
				"model": use_model,
				"messages": messages
			}
			res = requests.post(url, json=payload, headers=headers, timeout=15)
			if res.ok:
				data = res.json()
				text = data['choices'][0]['message']['content']
				return text.strip()
			else:
				ui.slowPrinting(f"{at()}{color.warning} [AI ERROR] {color.reset} DeepSeek trả về {res.status_code}: {res.text[:150]}")
				
	except Exception as ex:
		ui.slowPrinting(f"{at()}{color.fail} [AI ERROR] {color.reset} {str(ex)[:150]}")
		
	return None

def is_bot_command(text: str) -> bool:
	t = text.strip().lower()
	if not t:
		return True
	
	# Check custom prefix
	prefix = getattr(client, 'prefix', 'owo').lower()
	if t.startswith(prefix + ' '):
		return True
	
	# 1. Bắt đầu bằng ký tự đặc biệt của lệnh bot (!r, .r, /help, ...)
	# Các prefix phổ biến: !, ., ?, /, $, %, &, *, +, -, =, ~, _, \, #
	import re as _re_cmd
	if _re_cmd.match(r'^[!.\?/$%&\-+=\~_\\#]', t):
		return True
		
	# 2. Lệnh bắt đầu bằng số kết hợp chữ (9d, 3d, 10c...) thường thấy trong game card/drop
	if _re_cmd.match(r'^\d+[a-zA-Z]+$', t):
		return True
		
	# 3. Lệnh neon: neon, neon ..., ne ..., n ...
	if _re_cmd.match(r'^(neon|ne)\b', t) or _re_cmd.match(r'^n\s', t):
		return True
		
	# 4. Lệnh owo/uwu và các tiền tố ngắn: owo, uwu, owh, ow, uw, ob, oh, wb, wh, zb, zh, ab
	# Ví dụ: owo battle, ob, oh, wb...
	if _re_cmd.match(r'^(owo|uwu|owh|ow|uw|ob|oh|wb|wh|zb|zh|ab)\b', t):
		return True
		
	# Tiền tố 1 chữ cái kèm dấu cách: o h, w h, z h, o b, w b...
	if _re_cmd.match(r'^[owz]\s', t):
		return True
		
	# 5. Tin nhắn chỉ toàn emoji OwO hoặc ký tự lặp lại vô nghĩa (thường là spam hoặc bot)
	if t in ['owo', 'uwu', 'owh', 'uwh', 'ovo', 'uqu', 'unu', 'umu']:
		return True
		
	# 6. Lọc các lệnh viết tắt siêu ngắn (1-3 ký tự) của các bot khác (kd, krm, ksa, ncv...)
	# Nếu tin nhắn cực ngắn mà không nằm trong danh sách từ chat tiếng Việt thông dụng -> Coi như lệnh bot
	if len(t) <= 3:
		common_vietnamese_short_words = {
			'hi', 'he', 'ok', 'uh', 'um', 'ko', 'k', 'co', 'khong', 'di', 'sao', 'gi', 'ai', 'o', 'dau', 'nay', 
			'vay', 'the', 'roi', 'chua', 'dcm', 'vl', 'cl', 'dc', 'uhm', 'ye', 'yo', 'va', 'ca', 'lo', 'ae', 
			'e', 'a', 'o', 'y', 'u', 'i', 'oi', 'ha', 'ho', 'huhu', 'haha', 'kaka', 'keke', 'nha', 'nhe', 
			'nhen', 'nho', 'thế', 'gì', 'không', 'có', 'đi', 'ăn', 'uống', 'làm', 'được', 'rồi', 'chưa', 'đâu', 
			'ở', 'đó', 'kia', 'này', 'vậy', 'đc', 'đéo', 'clm', 'clgt', 'vcl', 'duma', 'dm', 'đm', 'cc', 'cđg',
			'đt', 'dt', 'chơi', 'xem', 'ngủ', 'học', 'làm', 'biết', 'biet', 'bt', 'kb', 'acc', 'clone', 'main', 
			'chịu', 'chiu', 'đẹp', 'dep', 'xấu', 'xau', 'ga', 'gà', 'pro', 'vip'
		}
		if t not in common_vietnamese_short_words:
			return True
			
	return False

def check_boss_reward(img_url):
	import requests
	import cv2
	import numpy as np
	import pytesseract
	try:
		r = requests.get(img_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
		if r.status_code != 200: return False
		arr = np.frombuffer(r.content, np.uint8)
		img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
		if img is None: return False
		
		boxes = [10, 162, 314, 466]
		for x in boxes:
			if x + 145 > img.shape[1]: break
			box = img[0:60, x:x+145]
			icon = box[:, :40]
			b, g, r_val = cv2.mean(icon)[:3]
			hsv = cv2.cvtColor(np.uint8([[[b, g, r_val]]]), cv2.COLOR_BGR2HSV)[0][0]
			hue, sat, _ = hsv
			
			if 90 < hue < 120 and sat > 15:
				text_part = box[:, 35:]
				text_part = cv2.resize(text_part, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
				gray = cv2.cvtColor(text_part, cv2.COLOR_BGR2GRAY)
				_, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
				
				custom_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789x'
				data = pytesseract.image_to_string(thresh, config=custom_config).strip()
				data = data.replace('x', '')
				if data.isdigit():
					count = int(data)
					if count >= 3:
						return True
					else:
						ui.slowPrinting(f"{at()}{color.warning} [BOSS FARM] {color.reset} So luong hom Boss ({count}) < 3, bo qua.")
						return False
		
		return False
	except Exception as e:
		ui.slowPrinting(f"{at()}{color.fail} [BOSS ERROR] {color.reset} Loi phan tich OCR: {e}")
		return False

def get_guildboss_fight_button(components):
	if isinstance(components, list):
		for c in components:
			res = get_guildboss_fight_button(c)
			if res: return res
	elif isinstance(components, dict):
		if components.get('custom_id') == 'guildboss_fight': return components
		if 'accessory' in components:
			res = get_guildboss_fight_button(components['accessory'])
			if res: return res
		if 'components' in components:
			res = get_guildboss_fight_button(components['components'])
			if res: return res
	return None

def get_guildboss_reward_image(components):
	found_rewards_text = False
	def traverse(comp):
		nonlocal found_rewards_text
		if isinstance(comp, list):
			for c in comp:
				res = traverse(c)
				if res: return res
		elif isinstance(comp, dict):
			if comp.get('content') == '### Rewards':
				found_rewards_text = True
			elif found_rewards_text and comp.get('type') == 12:
				items = comp.get('items', [])
				if items and 'media' in items[0]:
					return items[0]['media'].get('url') or items[0]['media'].get('proxy_url')
			if 'components' in comp:
				res = traverse(comp['components'])
				if res: return res
		return None
	return traverse(components)

def issuechecker(resp: object) -> str:
	from time import sleep
	m = resp.parsed.auto()
	user = client.user

	auto_huntbot = getattr(client, 'auto_huntbot', {})
	is_reminder = False
	if auto_huntbot.get('enable'):
		reminder_id = auto_huntbot.get('reminder_channel', '')
		
		# Bắt tín hiệu: Đúng User ID của bot nhắc nhở HOẶC đúng Channel ID (ID của DM)
		# Cải tiến: Thường trong file settings ghi là "reminder_channel" tức là Channel ID của DM
		is_from_bot = (m.get('author', {}).get('id') == reminder_id) or (m.get('channel_id') == reminder_id)
		is_targeting_me = (not m.get('guild_id')) or (str(client.user.get('id', '')) in m.get('content', ''))
		
		if is_from_bot and is_targeting_me:
			is_reminder = True

	if is_reminder:
		if getattr(client, 'stopped', False):
			client._pending_huntbot_reminder = True
			ui.slowPrinting(f"{at()}{color.warning} [HUNTBOT] {color.reset} Đang bị Captcha, đã lưu lại nhắc nhở HuntBot để xử lý sau.")
		else:
			def huntbot_sequence():
				if getattr(client, 'stopped', False): return
				ui.slowPrinting(f"{at()}{color.okgreen} [HUNTBOT] {color.reset} Nhận được thông báo HuntBot. Đang tiến hành thả lại...")
				bot.sendMessage(client.channel, "ohb")
				sleep(random.uniform(4.5, 6.0))
				if getattr(client, 'stopped', False): return
				cash = getattr(client, 'huntbot_cash', '24h')
				bot.sendMessage(client.channel, f"ohb {cash}")
			import threading
			threading.Thread(target=huntbot_sequence, daemon=True).start()

	if client.boss_farm.get('enable') and not getattr(client, 'stopped', False) and m.get('channel_id') in client.boss_farm.get('channels', []):
		author = m.get('author', {})
		if author.get('id') == client.OwOID or author.get('username') == 'OwO':
			if 'components' in m:
				fight_btn = get_guildboss_fight_button(m['components'])
				reward_img = get_guildboss_reward_image(m['components'])
				
				if fight_btn and reward_img and not fight_btn.get('disabled', False):
					# --- Chống đánh trùng boss: Dùng Timestamp UID ---
					import time, re, json
					
					components_str = json.dumps(m['components'])
					ts_match = re.search(r'<t:(\d+):R>', components_str)
					boss_uid = ts_match.group(1) if ts_match else None
					
					if not hasattr(client, '_boss_fought_id'):
						client._boss_fought_id = {}  # {channel_id: boss_uid}
					if not hasattr(client, '_boss_fight_cooldown'):
						client._boss_fight_cooldown = {}  # {channel_id: timestamp_last_fight}
					
					boss_channel = m.get('channel_id')
					now_ts = time.time()
					
					last_boss_uid = client._boss_fought_id.get(boss_channel)
					last_fight_time = client._boss_fight_cooldown.get(boss_channel, 0)
					cooldown_seconds = 360  # fallback 6 phút
					
					is_duplicate = False
					if boss_uid:
						if boss_uid == last_boss_uid:
							is_duplicate = True
					else:
						if now_ts - last_fight_time < cooldown_seconds:
							is_duplicate = True
					
					if is_duplicate:
						if client.boss_tickets > 0:
							ui.slowPrinting(f"{at()}{color.warning} [BOSS FARM] {color.reset} Bỏ qua boss trùng. (Vé: {client.boss_tickets}/3)")
					else:
						# Reset boss tickets was removed from here

						if check_boss_reward(reward_img):
							if client.boss_tickets > 0:
								if getattr(client, 'stopped', False): return
								ui.slowPrinting(f"{at()}{color.okgreen} [BOSS FARM] {color.reset} Phát hiện Boss Weapon Crate! Đang giật boss... (Vé: {client.boss_tickets}/3)")
								bot.click(
									fight_btn.get('application_id', client.OwOID), 
									channelID=m['channel_id'], 
									messageID=m['id'], 
									messageFlags=m.get('flags', 0), 
									guildID=m.get('guild_id'),
									data={'component_type': fight_btn['type'], 'custom_id': fight_btn['custom_id']}
								)
								client.boss_tickets -= 1
								client._boss_fought_id[boss_channel] = boss_uid
								client._boss_fight_cooldown[boss_channel] = now_ts
								
								ui.slowPrinting(f"{at()}{color.okgreen} [BOSS FARM] {color.reset} Đã ấn Fight! Tạm tính vé còn lại: {client.boss_tickets}/3")
								try:
									bot.sendMessage(client.channel, "oboss t")
									ui.slowPrinting(f"{at()}{color.okcyan} [BOSS FARM] {color.reset} Đang gửi lệnh oboss t để cập nhật lại số vé chính xác...")
								except:
									pass
								
								# Báo cáo qua Telegram nếu có bật
								tg_bot = getattr(client, 'telegram_bot', {})
								if tg_bot.get('enable') and tg_bot.get('bot_token') and tg_bot.get('chat_id'):
									import threading
									def _tg_boss_alert():
										try:
											from requests import post
											token = tg_bot['bot_token']
											chat_id = tg_bot['chat_id']
											msg = f"🎉 *CHÚC MỪNG! GIẾT ĐƯỢC BOSS NGON!*\n\n🤖 Bot vừa auto đấm được **Boss Weapon Crate**.\n🎫 Số vé còn lại: `{client.boss_tickets}/3`"
											api_url = f"https://api.telegram.org/bot{token}/sendPhoto"
											post(api_url, json={"chat_id": chat_id, "photo": reward_img, "caption": msg, "parse_mode": "Markdown"}, timeout=5)
										except:
											pass
									threading.Thread(target=_tg_boss_alert, daemon=True).start()
							else:
								pass # Tính năng tắt khi hết vé
						else:
							client._boss_fought_id[boss_channel] = boss_uid
							client._boss_fight_cooldown[boss_channel] = now_ts
							ui.slowPrinting(f"{at()}{color.warning} [BOSS FARM] {color.reset} Boss cùi bắp, bỏ qua. (Vé: {client.boss_tickets}/3)")


	# --- Cập nhật số vé Boss chỉ từ kênh spam & lấy từ Embed ---
	if m.get('channel_id') == client.channel:
		author = m.get('author', {})
		if author and (author.get('id') == client.OwOID or author.get('username') == 'OwO'):
			all_text = m.get('content', '')
			for emb in m.get('embeds', []):
				if emb.get('description'): all_text += ' ' + emb['description']
				if emb.get('title'): all_text += ' ' + emb['title']
				if emb.get('author', {}).get('name'): all_text += ' ' + emb['author']['name']
				if emb.get('footer', {}).get('text'): all_text += ' ' + emb['footer']['text']
				if emb.get('fields'):
					for field in emb['fields']:
						if field.get('name'): all_text += ' ' + field['name']
						if field.get('value'): all_text += ' ' + field['value']
			
			# Hỗ trợ giao diện mới của OwO: thông tin vé giấu trong Components
			if m.get('components'):
				import json
				all_text += ' ' + json.dumps(m.get('components'))

			all_text = all_text.lower()
			clean_text = all_text.replace('*', '').replace('`', '').replace('_', '')
			
			if ('boss ticket' in clean_text or 'guild boss' in clean_text) and 'checklist' not in clean_text:
				import re
				match = re.search(r'(\d+)\s*/\s*3', clean_text)
				if match:
					client.boss_tickets = int(match.group(1))
					client.last_boss_ticket_reset = __import__('time').time()
					ui.slowPrinting(f"{at()}{color.okgreen} [BOSS FARM] {color.reset} Đã cập nhật số vé Boss từ phản hồi: {client.boss_tickets}/3")
				elif 'ran out of boss tickets' in clean_text:
					client.boss_tickets = 0
					client.last_boss_ticket_reset = __import__('time').time()
					ui.slowPrinting(f"{at()}{color.okgreen} [BOSS FARM] {color.reset} Đã cập nhật số vé Boss từ phản hồi: 0/3")

	# Reset bộ đếm nếu OwO bot hoạt động trong channel
	if m.get('channel_id') == client.channel:
		author = m.get('author', {})
		if author and (author.get('id') == client.OwOID or author.get('username') == 'OwO'):
			content = m.get('content', '').lower()

			# --- Auto HuntBot Password Solver ---
			all_text_hb = content
			for emb in m.get('embeds', []):
				if emb.get('description'): all_text_hb += ' ' + emb['description'].lower()
				if emb.get('title'): all_text_hb += ' ' + emb['title'].lower()
				if emb.get('author', {}).get('name'): all_text_hb += ' ' + emb['author']['name'].lower()

			if "enter the password" in all_text_hb or "here is your password" in all_text_hb or ("autohunt" in all_text_hb and "password" in all_text_hb):
				img_url = None
				if m.get('attachments'):
					img_url = m['attachments'][0].get('url')
				elif m.get('embeds'):
					for em in m['embeds']:
						if em.get('image'):
							img_url = em['image'].get('url')
							break
				if img_url:
					ui.slowPrinting(f"{at()}{color.warning} [HUNTBOT] {color.reset} Phát hiện Captcha HuntBot. Đang gọi thuật toán NeuraSolver siêu tốc...")
					from huntbot_solver import solveHbCaptcha
					answer = solveHbCaptcha(img_url)
					if answer:
						ui.slowPrinting(f"{at()}{color.okgreen} [HUNTBOT] {color.reset} Mật khẩu là: {answer}. Đang thả lại HuntBot...")
						cash = getattr(client, 'huntbot_cash', '24h')
						ui.slowPrinting(f"{at()}{color.okcyan} [HUNTBOT] {color.reset} Đang chờ thêm một chút để tránh kẹt lệnh...")
						sleep(random.uniform(5.5, 7.5))
						if getattr(client, 'stopped', False): return
						bot.sendMessage(m['channel_id'], f"ohb {cash} {answer}")
					else:
						ui.slowPrinting(f"{at()}{color.fail} [HUNTBOT] {color.reset} NeuraSolver bó tay. Giải ra rỗng (Có thể URL ảnh bị lỗi 403 hoặc ảnh quá mờ). Xin tự nhập!")
				else:
					ui.slowPrinting(f"{at()}{color.warning} [HUNTBOT] {color.reset} LỖI CỰC MẠNH: Không lấy được img_url! Có thể do ảnh không nằm trong attachments hoặc embeds.")
					try:
						ui.slowPrinting(f"DEBUG: attachments={m.get('attachments')}, embeds={m.get('embeds')}")
					except: pass

			if not hasattr(client, 'consecutive_no_owo_response'):
				client.consecutive_no_owo_response = 0
			if getattr(client, 'owo_was_offline', False):
				client.owo_was_offline = False
				ui.slowPrinting(f"{at()}{color.okgreen} [OWO ONLINE] {color.reset} OwO bot đã hoạt động trở lại. Tiếp tục chạy bình thường.")
			client.consecutive_no_owo_response = 0

		# === Kiểm tra tin nhắn của người khác nghi ngờ botting ===
		author_id = author.get('id') if author else None
		if author_id and author_id != client.user.get('id') and not author.get('bot', False):
			content = m.get('content', '').lower()
			suspicious_words = ['bot', 'auto', 'tool', 'tune', 'cheat', 'hack', 'macro', 'tố cáo', 'report', 'báo admin']
			if any(word in content for word in suspicious_words):
				import time as _t
				now = _t.time()
				# Tránh trigger trùng lặp liên tục trong vòng 30 giây
				if now - getattr(client, '_last_suspicion_trigger_time', 0) > 30:
					client._last_suspicion_trigger_time = now
					ui.slowPrinting(f"\n{color.fail}!!! [CẢNH BÁO: NGHI NGỜ BOT] !!! {color.reset}Phát hiện '{author.get('username')}' chat từ nghi ngờ: '{m.get('content')}'")
					
					# 1. Phát âm thanh cảnh báo ngắn (để người dùng thực biết và vào xem)
					try:
						import platform
						if platform.system() == "Windows":
							import winsound
							for _ in range(3):
								winsound.Beep(2200, 400)
								sleep(0.05)
						else:
							import os
							os.system('termux-vibrate -d 500 -f 2>/dev/null')
							os.system('termux-toast -b yellow -c black "Canh bao nghi ngo bot!" 2>/dev/null')
					except:
						pass
					# 2. Trả lời ngay bằng AI (Vẫn cày tiếp tục bình thường không dừng lại)
					auto_resp_cfg = getattr(client, 'auto_respond', {})
					if auto_resp_cfg.get('enable', False):
						ai_cfg = auto_resp_cfg.get('ai_mode', {})
						if ai_cfg.get('enable', False) and ai_cfg.get('api_key'):
							import threading
							def _send_suspicion_response(channel_to_send, user_name, user_msg, _author_id=author_id):
								import random
								from time import sleep
								api_key = ai_cfg.get('api_key')
								sys_inst = ai_cfg.get('system_instruction', '')
								provider = ai_cfg.get('provider', 'gemini')
								model = ai_cfg.get('model', '')
								
								ui.slowPrinting(f"{at()}{color.okblue} [AI] {color.reset} Đang suy nghĩ câu phản hồi cho nghi vấn bot...")
								ai_response = get_ai_response(api_key, user_msg, sys_inst, provider, model)
								if ai_response and ai_response.strip().upper() != "IGNORE":
									delay = random.uniform(3.0, 5.0) + min(3.0, len(ai_response) * 0.05)
									sleep(delay)
									bot.typingAction(channel_to_send)
									sleep(random.uniform(1.0, 2.0))
									if getattr(client, 'stopped', False): return
									bot.sendMessage(channel_to_send, ai_response)
									client.totaltext += 1
									
									# Thêm vào convo window để tiếp tục chat tự nhiên với họ
									import time as _t2
									convo_key = f"{channel_to_send}_{_author_id}"
									client._convo_window[convo_key] = _t2.time() + 60
									
									ui.slowPrinting(f"{at()}{color.okblue} [RESPOND (SUSPICION)] {color.reset} Trả lời {user_name}: {ai_response}")
								else:
									# Fallback nếu AI lỗi hoặc bỏ qua
									phrases = [
										"sao m cứ nói t bot thế nhỉ?",
										"bot cl",
										"bot clgv?",
										"người thật sờ sờ đây kêu bot gì",
										"t đang chơi tay mỏi cả mắt đây này",
										"sao thế ô?",
										"hỏi clg đó ba",
										"nghĩ t thèm bot à",
										"sao kêu t bot?"
									]
									fallback_response = random.choice(phrases)
									delay = random.uniform(2.0, 4.0)
									sleep(delay)
									bot.typingAction(channel_to_send)
									sleep(1.0)
									if getattr(client, 'stopped', False): return
									bot.sendMessage(channel_to_send, fallback_response)
									client.totaltext += 1
									ui.slowPrinting(f"{at()}{color.okblue} [RESPOND (SUSPICION - FALLBACK)] {color.reset} Trả lời {user_name}: {fallback_response}")
							
							user_name = author.get('username', 'unknown')
							user_msg = m.get('content', '')
							threading.Thread(target=_send_suspicion_response, args=(m['channel_id'], user_name, user_msg), daemon=True).start()
						else:
							# Fallback khi không bật AI hoặc không có API key
							import threading
							def _send_fallback_only(channel_to_send, user_name):
								import random
								from time import sleep
								phrases = [
									"sao m cứ nói t bot thế nhỉ?",
									"bot cl",
									"bot clgv?",
									"người thật sờ sờ đây kêu bot gì",
									"t đang chơi tay mỏi cả mắt đây này",
									"sao thế ô?",
									"hỏi clg đó ba",
									"nghĩ t thèm bot à",
									"sao kêu t bot?"
								]
								fallback_response = random.choice(phrases)
								delay = random.uniform(2.0, 4.0)
								sleep(delay)
								bot.typingAction(channel_to_send)
								sleep(1.0)
								bot.sendMessage(channel_to_send, fallback_response)
								client.totaltext += 1
								ui.slowPrinting(f"{at()}{color.okblue} [RESPOND (SUSPICION - NO AI)] {color.reset} Trả lời {user_name}: {fallback_response}")
							
							user_name = author.get('username', 'unknown')
							threading.Thread(target=_send_fallback_only, args=(m['channel_id'], user_name), daemon=True).start()
				return None

	# === Tự động phản hồi tin nhắn của người lạ (Auto-Responder) ===
	auto_resp_cfg = getattr(client, 'auto_respond', {})
	if auto_resp_cfg.get('enable', False) and not client.stopped:
		author_id = m.get('author', {}).get('id')
		author_info = m.get('author', {})
		author_username = author_info.get('username', '').lower()
		author_display = author_info.get('global_name', '')
		author_display = author_display.lower() if author_display else ''
		
		is_bot = (
			author_info.get('bot', False)
			or m.get('webhook_id') is not None
			or author_id == client.OwOID
			or author_id == '408785106942164992'
			or 'bot' in author_username
			or 'bot' in author_display
		)
		if author_id and author_id != client.user.get('id') and not is_bot:
			# Chỉ phản hồi tin nhắn trong kênh farm được cấu hình (client.channel)
			if m.get('channel_id') == client.channel:
				content = m.get('content', '')
				
				if is_bot_command(content):
					should_respond = False
				else:
					is_mention = False
					is_reply_to_us = False
					is_in_convo_window = False
					is_name_called = False
					my_id = client.user.get('id')

					# 1. Check reply: ai đó reply vào tin nhắn của mình
					ref_msg = m.get('referenced_message', {})
					if ref_msg and ref_msg.get('author', {}).get('id') == my_id:
						is_reply_to_us = True

					# 2. Check @mention
					if not is_reply_to_us:
						if f'<@{my_id}>' in content or f'<@!{my_id}>' in content:
							is_mention = True
						if not is_mention and m.get('mentions'):
							for mention in m['mentions']:
								if mention.get('id') == my_id:
									is_mention = True
									break

					# 3. Check tên mình trong tin nhắn (viết bình thường, không @)
					if not is_reply_to_us and not is_mention:
						username = client.user.get('username', '').lower()
						display_name = client.user.get('global_name', '')
						display_name = display_name.lower() if display_name else ''
						content_lower = content.lower()
						if (display_name and display_name in content_lower) or (username and username in content_lower):
							is_name_called = True

					# 4. Check cửa sổ hội thoại (60s sau lần trả lời cuối)
					if not is_mention and not is_reply_to_us and not is_name_called:
						if hasattr(client, '_convo_window'):
							convo_key = f"{m['channel_id']}_{author_id}"
							window_expire = client._convo_window.get(convo_key, 0)
							import time as _t
							if _t.time() < window_expire:
								is_in_convo_window = True

					# 5. Catch-all: trả lời mọi tin nhắn người lạ
					is_general_chat = False
					if not is_mention and not is_reply_to_us and not is_name_called and not is_in_convo_window:
						content_stripped = content.strip()
						if content_stripped and len(content_stripped) > 1:
							is_general_chat = True

					should_respond = is_mention or is_reply_to_us or is_name_called or is_in_convo_window or is_general_chat

				if should_respond:
					import time
					now = time.time()
					if not hasattr(client, '_last_respond_time'):
						client._last_respond_time = {}
					if not hasattr(client, '_convo_window'):
						client._convo_window = {}
					last_time = client._last_respond_time.get(author_id, 0)
					cooldown = auto_resp_cfg.get('cooldown_seconds', 10)

					if now - last_time > cooldown:
						client._last_respond_time[author_id] = now
						import threading
						def _send_response(channel_to_send, user_name, user_msg, _author_id=author_id):
							import random
							from time import sleep
							response_msg = ""
							ai_cfg = auto_resp_cfg.get('ai_mode', {})
							if ai_cfg.get('enable', False) and ai_cfg.get('api_key'):
								api_key = ai_cfg.get('api_key')
								sys_inst = ai_cfg.get('system_instruction', '')
								provider = ai_cfg.get('provider', 'gemini')
								model = ai_cfg.get('model', '')
								clean_msg = user_msg.replace('owo', '').replace('OWO', '').strip()
								if clean_msg:
									ai_response = get_ai_response(api_key, clean_msg, sys_inst, provider, model)
									if ai_response:
										if ai_response.strip().upper() == "IGNORE":
											ui.slowPrinting(f"{at()}{color.warning} [AI FILTER] {color.reset} AI nhận diện đây là lệnh/tin nhắn rác và đã bỏ qua: '{user_msg}'")
											return
										response_msg = ai_response
							if not response_msg:
								phrases = auto_resp_cfg.get('phrases', ["k bt"])
								response_msg = random.choice(phrases) if phrases else "k bt"
							delay = random.uniform(3.0, 5.0) + min(3.0, len(response_msg) * 0.05)
							sleep(delay)
							bot.typingAction(channel_to_send)
							sleep(random.uniform(1.0, 2.0))
							if getattr(client, 'stopped', False): return
							bot.sendMessage(channel_to_send, response_msg)
							client.totaltext += 1
							import time as _t2
							convo_key = f"{channel_to_send}_{_author_id}"
							client._convo_window[convo_key] = _t2.time() + 60
							mode_label = "AI" if (ai_cfg.get('enable', False) and ai_cfg.get('api_key')) else "Random"
							trigger = "Reply" if is_reply_to_us else ("Mention" if is_mention else ("Name" if is_name_called else ("Convo" if is_in_convo_window else "Chat")))
							ui.slowPrinting(f"{at()}{color.okblue} [RESPOND] {color.reset} [{trigger}] {user_name} ({mode_label}): {response_msg}")
						user_name = m.get('author', {}).get('username', 'unknown')
						user_msg = m.get('content', '')
						threading.Thread(target=_send_response, args=(m['channel_id'], user_name, user_msg), daemon=True).start()

	if m.get('author') and (m['author'].get('id') == client.OwOID or m['author'].get('username') == 'OwO'):
		if 'verified that you are human' in m.get('content', '').lower():
			return "solved"

	if (m.get('channel_id') == client.channel or m.get('channel_id') == client.dmsID) and not client.stopped:
			# === Tự động chấp nhận lời mời đấu Battle ===
			if m.get('author') and (m['author'].get('id') == client.OwOID or m['author'].get('username') == 'OwO'):
				is_duel = False
				title = ""
				description = ""
				if m.get('embeds'):
					for embed in m['embeds']:
						# OwO bot có thể đặt text ở title HOẶC author.name (có avatar icon)
						check_fields = []
						if embed.get('title'):
							check_fields.append(embed['title'])
						if embed.get('author', {}).get('name'):
							check_fields.append(embed['author']['name'])
						if embed.get('description'):
							check_fields.append(embed['description'])
						for field_text in check_fields:
							if 'challenges you to a duel' in field_text.lower():
								is_duel = True
								title = field_text
								description = embed.get('description', '')
								break
						if is_duel:
							break
				
				if is_duel and getattr(client, 'auto_accept_battle', True):
					ui.slowPrinting(f"{at()}{color.okcyan} [BATTLE DEBUG] {color.reset} Phát hiện duel! Title: {title[:80]}")
					
					# Kiểm tra xem mình có phải là người bị thách đấu không
					username = client.user.get('username', '').lower()
					display_name = client.user.get('global_name', '')
					display_name = display_name.lower() if display_name else username
					title_lower = title.lower()
					
					ui.slowPrinting(f"{at()}{color.okcyan} [BATTLE DEBUG] {color.reset} username={username} | display={display_name}")
					
					# Đơn giản: nếu tên mình xuất hiện trong title VÀ có "challenges you to a duel" → mình bị thách đấu
					is_our_challenge = username in title_lower or display_name in title_lower
					
					ui.slowPrinting(f"{at()}{color.okcyan} [BATTLE DEBUG] {color.reset} is_our_challenge={is_our_challenge}")

					if is_our_challenge:
						# Trích xuất prefix động từ mô tả của embed
						prefix = "owo"
						if description:
							import re
							# Tìm mẫu `prefix ab` to accept
							match = re.search(r'`([^`\s]+)\s+ab`\s+to\s+accept', description.lower())
							if match:
								prefix = match.group(1).strip()
							else:
								match2 = re.search(r'([^\s]+)\s+ab\s+to\s+accept', description.lower())
								if match2:
									prefix = match2.group(1).strip()

						import threading
						def _accept(use_prefix=prefix):
							import random
							from time import sleep
							delay = random.uniform(1.5, 3.5)
							ui.slowPrinting(f"{at()}{color.okcyan} [BATTLE] {color.reset} Phát hiện lời mời khiêu chiến! Sẽ chấp nhận ({use_prefix} ab) sau {delay:.1f}s...")
							sleep(delay)
							if getattr(client, 'stopped', False): return
							bot.sendMessage(client.channel, f"{use_prefix} ab")
							client.totalcmd += 1
						threading.Thread(target=_accept, daemon=True).start()

			author_info = m.get('author', {})
			if (author_info.get('id') == client.OwOID or author_info.get('username') == 'OwO' or author_info.get('discriminator') == '8456') and (client.user.get('username', '') in m.get('content', '') or str(client.user.get('id', '')) in m.get('content', '')) and not client.stopped:
				if 'banned' in m['content'].lower() and not client.stopped:
					ui.slowPrinting(f'{at()}{color.fail} !!! [BANNED] !!! {color.reset} Your Account Have Been Banned From OwO Bot Please Open An Issue On The Support Discord server')
					return "captcha"
				if any(captcha in m['content'].lower() for captcha in ['(1/5)', '(2/5)', '(3/5)', '(4/5)', '(5/5)']) and not client.stopped:
					client.stopped = True
					ui.slowPrinting(f'{at()}{color.warning} !! [CAPTCHA] !! {color.reset} Phát hiện Captcha! Đã dừng bot để an toàn. Thử giải tự động...')
					if client.solve.get('enable'):
						from api import CaptchaSolver, TwoCaptchaSolver
						from time import sleep
						
						# Thử YesCaptcha 2 lần
						solver_yes = CaptchaSolver(client.solve.get('yescaptcha_client_key'), client.token)
						solved = False
						for attempt in range(2):
							ui.slowPrinting(f'{at()}{color.okcyan}[INFO] {color.reset}Đang thử giải YesCaptcha (Lần {attempt+1}/2)...')
							if solver_yes.solve_link():
								ui.slowPrinting(f'{at()}{color.okcyan}[INFO] {color.reset}Web Captcha Solved bằng YesCaptcha!')
								solved = True
								break
							else:
								ui.slowPrinting(f'{at()}{color.warning}[WARNING] {color.reset}YesCaptcha Lần {attempt+1} thất bại. Thử lại sau 5s...')
								sleep(5)
						
						if solved:
							return "solved"
							
						# Thử 2Captcha 2 lần nếu YesCaptcha thất bại
						solver_2cap = TwoCaptchaSolver(client.solve.get('2captcha_api_key'), client.token)
						for attempt in range(2):
							ui.slowPrinting(f'{at()}{color.okcyan}[INFO] {color.reset}Đang thử giải 2Captcha (Lần {attempt+1}/2)...')
							if solver_2cap.solve_link():
								ui.slowPrinting(f'{at()}{color.okcyan}[INFO] {color.reset}Web Captcha Solved bằng 2Captcha!')
								solved = True
								break
							else:
								ui.slowPrinting(f'{at()}{color.warning}[WARNING] {color.reset}2Captcha Lần {attempt+1} thất bại. Thử lại sau 5s...')
								sleep(5)
								
						if solved:
							return "solved"
					ui.slowPrinting(f'{at()}{color.warning} !! [CAPTCHA FAILED] !! {color.reset} Giải tự động thất bại (hoặc là Image Captcha). Vui lòng giải thủ công!')
					return "captcha"
				if '⚠' in m['content'].lower() and not client.stopped:
					client.stopped = True
					ui.slowPrinting(f'{at()}{color.warning} !! [CAPTCHA] !! {color.reset} Phát hiện Captcha! Đã dừng bot để an toàn. Thử giải tự động...')
					if client.solve.get('enable'):
						from api import CaptchaSolver, TwoCaptchaSolver
						from time import sleep
						
						# Thử YesCaptcha 2 lần
						solver_yes = CaptchaSolver(client.solve.get('yescaptcha_client_key'), client.token)
						solved = False
						for attempt in range(2):
							ui.slowPrinting(f'{at()}{color.okcyan}[INFO] {color.reset}Đang thử giải YesCaptcha (Lần {attempt+1}/2)...')
							if solver_yes.solve_link():
								ui.slowPrinting(f'{at()}{color.okcyan}[INFO] {color.reset}Web Captcha Solved bằng YesCaptcha!')
								solved = True
								break
							else:
								ui.slowPrinting(f'{at()}{color.warning}[WARNING] {color.reset}YesCaptcha Lần {attempt+1} thất bại. Thử lại sau 5s...')
								sleep(5)
						
						if solved:
							return "solved"
							
						# Thử 2Captcha 2 lần nếu YesCaptcha thất bại
						solver_2cap = TwoCaptchaSolver(client.solve.get('2captcha_api_key'), client.token)
						for attempt in range(2):
							ui.slowPrinting(f'{at()}{color.okcyan}[INFO] {color.reset}Đang thử giải 2Captcha (Lần {attempt+1}/2)...')
							if solver_2cap.solve_link():
								ui.slowPrinting(f'{at()}{color.okcyan}[INFO] {color.reset}Web Captcha Solved bằng 2Captcha!')
								solved = True
								break
							else:
								ui.slowPrinting(f'{at()}{color.warning}[WARNING] {color.reset}2Captcha Lần {attempt+1} thất bại. Thử lại sau 5s...')
								sleep(5)
								
						if solved:
							return "solved"
					ui.slowPrinting(f'{at()}{color.warning} !! [CAPTCHA FAILED] !! {color.reset} Giải tự động thất bại (hoặc là Image Captcha). Vui lòng giải thủ công!')
					return "captcha"

	# === Auto Checklist / Quest / Weekly Logic ===
	if getattr(client, 'auto_checklist', False) and not client.stopped:
		from datetime import datetime, timedelta
		_now_dt = datetime.now()
		# OwO reset lúc 14:00 — trước 14h coi như vẫn là "ngày hôm qua"
		if _now_dt.hour < 14:
			today = (_now_dt - timedelta(days=1)).strftime('%Y-%m-%d')
		else:
			today = _now_dt.strftime('%Y-%m-%d')
			
		# OwO Weekly reset: 14:00 Thứ Hai
		_shifted = _now_dt - timedelta(hours=14)
		_y, _w, _d = _shifted.isocalendar()
		current_week = f"{_y}-W{_w}"
		
		if m.get('channel_id') == client.channel:
			author_info = m.get('author', {})
			if author_info and (author_info.get('id') == client.OwOID or author_info.get('username') == 'OwO'):
				# === Extract text từ cả embeds + Components V2 ===
				all_text = m.get('content', '')
				for emb in m.get('embeds', []):
					if emb.get('description'): all_text += ' ' + emb['description']
					if emb.get('title'): all_text += ' ' + emb['title']
					if emb.get('fields'):
						for field in emb['fields']:
							if field.get('name'): all_text += ' ' + field['name']
							if field.get('value'): all_text += ' ' + field['value']
				
				# Extract text từ Components V2 (type 10 = TextDisplay)
				def _extract_v2_text(components):
					texts = []
					for comp in components:
						if comp.get('type') == 10 and comp.get('content'):
							texts.append(comp['content'])
						if comp.get('components'):
							texts.extend(_extract_v2_text(comp['components']))
					return texts
				
				comp_texts = []
				if m.get('components'):
					comp_texts = _extract_v2_text(m['components'])
					all_text += ' ' + ' '.join(comp_texts)
				
				clean_text = all_text.lower().replace('*', '').replace('`', '').replace('_', '')
				
				# === Helper: tìm tất cả buttons recursive ===
				def _find_all_buttons(components):
					buttons = []
					for comp in components:
						if comp.get('type') == 2 and comp.get('custom_id'):
							buttons.append(comp)
						if comp.get('components'):
							buttons.extend(_find_all_buttons(comp['components']))
					return buttons
				
				# ======================================================
				# BẮT SỰ KIỆN QUEST COMPLETE
				# ======================================================
				if 'quest complete:' in clean_text and 'to claim your rewards' in clean_text:
					if client.user.get('username', '').lower() in clean_text or str(client.user.get('id', '')) in clean_text:
						ui.slowPrinting(f"{at()}{color.okgreen} [AUTO QUEST] {color.reset} Phát hiện hoàn thành Quest! Gửi oquest để Claim...")
						import threading
						def _claim_trigger():
							from time import sleep
							sleep(2)
							prefix = getattr(client, 'prefix', 'owo')
							quest_cmd = f"{prefix}quest" if getattr(client, 'abbreviate_commands', True) else f"{prefix} quest"
							bot.sendMessage(client.channel, quest_cmd)
						threading.Thread(target=_claim_trigger, daemon=True).start()

				# ======================================================
				# BẮT SỰ KIỆN NHẬN QUÀ QUEST
				# ======================================================
				if 'you earned' in clean_text and 'from your quest' in clean_text:
					if client.user.get('username', '').lower() in clean_text or str(client.user.get('id', '')) in clean_text:
						ui.slowPrinting(f"{at()}{color.okgreen} [AUTO QUEST] {color.reset} Đã nhận quà Quest thành công! Gửi báo cáo Telegram...")
						from tele_utils import send_telegram_msg
						import re
						match = re.search(r'you earned (.*?) from your quest', clean_text)
						reward = match.group(1).strip().upper() if match else "PHẦN THƯỞNG BÍ ẨN"
						send_telegram_msg(client, f"🎁 *Auto Quest V3:*\nBáo cáo sếp! Vừa Claim thành công nhiệm vụ và bỏ túi: **{reward}**")

				# ======================================================
				# 1. BẮT SỰ KIỆN VOTE (từ Components V2)
				# ======================================================
				if 'for voting' in clean_text and 'checklist' not in clean_text and 'weekly' not in clean_text:
					if getattr(client, '_last_vote_detected', '') != today:
						client._last_vote_detected = today
						ui.slowPrinting(f"{at()}{color.okcyan} [AUTO CHECKLIST] {color.reset} Phát hiện bạn vừa Vote! Nhắc lại sau 12 tiếng...")
						from tele_utils import send_telegram_msg
						send_telegram_msg(client, "✅ *Bạn vừa Vote thành công!*\nBot sẽ nhắc bạn sau 12 tiếng nữa.")
						
						import threading
						def _vote_reminder():
							from time import sleep
							sleep(12 * 3600)
							if getattr(client, 'auto_checklist', False) and not client.stopped:
								from tele_utils import send_telegram_msg
								send_telegram_msg(client, "🔔 *ĐÃ ĐẾN GIỜ VOTE!*\nHãy vào vote cho OwO để hoàn thành tiến độ Weekly nhé!\nhttps://top.gg/bot/408785106942164992/vote")
						threading.Thread(target=_vote_reminder, daemon=True).start()
						
						# Tự động check weekly sau khi vote (nếu tuần này chưa claim)
						if getattr(client, '_weekly_claimed_week', '') != current_week:
							def _send_oweekly():
								from time import sleep
								sleep(3)
								if not client.stopped:
									prefix = getattr(client, 'prefix', 'owo')
									bot.sendMessage(client.channel, f"{prefix}weekly" if getattr(client, 'abbreviate_commands', True) else f"{prefix} weekly")
									ui.slowPrinting(f"{at()}{color.okcyan} [AUTO WEEKLY] {color.reset} Gửi lệnh kiểm tra Weekly sau khi vote...")
							threading.Thread(target=_send_oweekly, daemon=True).start()
				
				# ======================================================
				# 2. XỬ LÝ QUEST — AUTO QUEST ENGINE
				# ======================================================
				if 'quest log' in clean_text or 'quest' in clean_text:
					quest_lines = []
					full_quest_text = ""
					for txt in comp_texts:
						full_quest_text += txt.lower() + "\n"
						if 'Quest Log' in txt or 'Next quest:' in txt or 'Next Quest:' in txt:
							continue
						for line in txt.split('\n'):
							line = line.strip()
							if line:
								quest_lines.append(line)
					
					if quest_lines:
						ui.slowPrinting(f"{at()}{color.okcyan} [AUTO QUEST] {color.reset} Đang phân tích bảng Quest...")
						
						if not hasattr(client, '_quest_rerolled_today'): client._quest_rerolled_today = False
						if not hasattr(client, '_quest_gamble_active'): client._quest_gamble_active = False
						if getattr(client, '_quest_reset_date', '') != today:
							client._quest_rerolled_today = False
							client._quest_reset_date = today
						
						buttons = _find_all_buttons(m.get('components', []))
						claim_btn = next((b for b in buttons if b.get('custom_id') == 'quests:claim' and not b.get('disabled')), None)
						reroll_btn = next((b for b in buttons if b.get('custom_id') == 'quests:rr' and not b.get('disabled')), None)
						
						if claim_btn:
							ui.slowPrinting(f"{at()}{color.okgreen} [AUTO QUEST] {color.reset} Phát hiện nút CLAIM! Đang nhận thưởng...")
							client._quest_gamble_active = False # Dừng gamble nếu vừa claim
							bot.click(
								m['author']['id'],
								channelID=m['channel_id'],
								guildID=m.get('guild_id'),
								messageID=m['id'],
								messageFlags=m.get('flags'),
								customID='quests:claim'
							)
						else:
							needs_reroll = False
							needs_helper = False
							has_gamble = False
							
							# Luật Reroll: Nếu phần thưởng có cowoncy hoặc quest khó (Battle)
							if 'cowoncy' in full_quest_text:
								ui.slowPrinting(f"{at()}{color.warning} [AUTO QUEST] {color.reset} Quà rác (Cowoncy) -> Cần Reroll.")
								needs_reroll = True
							elif 'battle with a friend' in full_quest_text:
								ui.slowPrinting(f"{at()}{color.warning} [AUTO QUEST] {color.reset} Nhiệm vụ khó (Battle) -> Cần Reroll.")
								needs_reroll = True
							
							# Nhờ trợ giúp Helper
							if 'receive' in full_quest_text:
								needs_helper = True
							
							# Tự farm Gamble
							if 'gamble' in full_quest_text:
								has_gamble = True
							
							# Tự farm Action
							if 'send an action' in full_quest_text:
								rep_target = getattr(client, 'rep_target', '')
								if rep_target:
									ui.slowPrinting(f"{at()}{color.okcyan} [AUTO QUEST] {color.reset} Tự động send action cho {rep_target}...")
									import threading
									def _send_action():
										from time import sleep
										sleep(2)
										for _ in range(3):
											# Gửi lệnh vào kênh cày, delay đúng 3s
											bot.sendMessage(client.channel, f"owo hug {rep_target}")
											sleep(3)
									threading.Thread(target=_send_action, daemon=True).start()
							
							# Xử lý Reroll
							if needs_reroll and reroll_btn and not client._quest_rerolled_today:
								ui.slowPrinting(f"{at()}{color.warning} [AUTO QUEST] {color.reset} Đang bấm REROLL...")
								bot.click(
									m['author']['id'],
									channelID=m['channel_id'],
									guildID=m.get('guild_id'),
									messageID=m['id'],
									messageFlags=m.get('flags'),
									customID='quests:rr'
								)
								client._quest_rerolled_today = True
							
							# Cập nhật state
							client._quest_gamble_active = has_gamble
							if has_gamble:
								ui.slowPrinting(f"{at()}{color.okcyan} [AUTO QUEST] {color.reset} Bật chế độ tự động Gamble.")
							
							# Gửi oq cho Helper
							if needs_helper:
								import time
								now_ts = time.time()
								if now_ts - getattr(client, '_quest_last_helper_ping', 0) > 1800:
									client._quest_last_helper_ping = now_ts
									ui.slowPrinting(f"{at()}{color.okcyan} [AUTO QUEST] {color.reset} Gửi oq gọi Helper...")
									import threading
									def _ping_helper():
										from time import sleep
										sleep(2)
										bot.sendMessage('1461283472403468519', "oq")
									threading.Thread(target=_ping_helper, daemon=True).start()
				
				# ======================================================
				# 3. XỬ LÝ OCL — Đếm dấu tick ✅ vs blank_box
				# ======================================================
				# Gửi ocl check định kỳ mỗi 30 phút (nếu chưa claim)
				if not hasattr(client, '_last_ocl_check_time'):
					client._last_ocl_check_time = 0.0
				_now_ts = __import__('time').time()
				if _now_ts - getattr(client, '_last_ocl_check_time', 0) > 1800 and getattr(client, '_daily_ocl_claimed', '') != today:
					client._last_ocl_check_time = _now_ts
					import threading
					def _periodic_ocl():
						from time import sleep
						sleep(random.randint(5, 15))
						if not client.stopped and getattr(client, '_daily_ocl_claimed', '') != today:
							prefix = getattr(client, 'prefix', 'owo')
							bot.sendMessage(client.channel, f"{prefix}cl" if getattr(client, 'abbreviate_commands', True) else f"{prefix} checklist")
							ui.slowPrinting(f"{at()}{color.okcyan} [AUTO CHECKLIST] {color.reset} Gửi lệnh ocl để kiểm tra tiến độ Checklist...")
					threading.Thread(target=_periodic_ocl, daemon=True).start()
				
				# Bắt phản hồi OCL — đếm tick + check nút Claim
				if 'daily checklist' in clean_text or 'checklist' in clean_text:
					# Đếm dấu tick trong Components V2 (chỉ để log)
					total_tasks = 0
					done_tasks = 0
					for txt in comp_texts:
						for line in txt.split('\n'):
							line = line.strip()
							if line.startswith('✅'):
								total_tasks += 1
								done_tasks += 1
							elif 'blank_box' in line or line.startswith('⬜') or line.startswith('☐'):
								total_tasks += 1
					
					if total_tasks > 0:
						ui.slowPrinting(f"{at()}{color.okcyan} [AUTO CHECKLIST] {color.reset} Tiến độ OCL: {done_tasks}/{total_tasks}")
					
					# Check nút Claim — bấm ngay nếu nút sáng (không cần tất cả tick ✅)
					if m.get('components'):
						for btn in _find_all_buttons(m['components']):
							cid = btn.get('custom_id', '').lower()
							if cid == 'checklist:claim' and not btn.get('disabled', False):
								ui.slowPrinting(f"{at()}{color.okgreen} [AUTO CHECKLIST] {color.reset} Nút Claim sáng ({done_tasks}/{total_tasks})! Đang bấm Claim...")
								bot.click(
									btn.get('application_id', client.OwOID),
									channelID=m['channel_id'],
									messageID=m['id'],
									messageFlags=m.get('flags', 0),
									guildID=m.get('guild_id'),
									data={'component_type': btn['type'], 'custom_id': btn['custom_id']}
								)
								from tele_utils import send_telegram_msg
								send_telegram_msg(client, f"🎉 *Checklist Daily:* {done_tasks}/{total_tasks} task xong! Đã claim!")
								client._daily_ocl_claimed = today
							elif cid == 'checklist:claim' and btn.get('disabled', False):
								if 'already claimed' in clean_text or 'rewards already claimed' in clean_text:
									client._daily_ocl_claimed = today
									ui.slowPrinting(f"{at()}{color.okcyan} [AUTO CHECKLIST] {color.reset} Đã claim OCL hôm nay rồi.")
								else:
									ui.slowPrinting(f"{at()}{color.warning} [AUTO CHECKLIST] {color.reset} Nút Claim chưa sáng ({done_tasks}/{total_tasks}). Chờ thêm...")
				
				# ======================================================
				# 4. XỬ LÝ WEEKLY — Đếm dấu tick ✅ vs blank_box
				# ======================================================
				if 'weekly checklist' in clean_text or ('weekly' in clean_text and 'progress' in clean_text):
					total_weekly = 0
					done_weekly = 0
					for txt in comp_texts:
						for line in txt.split('\n'):
							line = line.strip()
							if line.startswith('✅'):
								total_weekly += 1
								done_weekly += 1
							elif 'blank_box' in line or line.startswith('⬜') or line.startswith('☐'):
								total_weekly += 1
					
					if total_weekly > 0:
						ui.slowPrinting(f"{at()}{color.okcyan} [AUTO WEEKLY] {color.reset} Tiến độ Weekly: {done_weekly}/{total_weekly}")
					
					# Check nút Claim Weekly — bấm ngay nếu nút sáng
					if m.get('components'):
						for btn in _find_all_buttons(m['components']):
							cid = btn.get('custom_id', '').lower()
							if cid == 'weeklychecklist:claim' and not btn.get('disabled', False):
								ui.slowPrinting(f"{at()}{color.okgreen} [AUTO WEEKLY] {color.reset} Nút Claim Weekly sáng ({done_weekly}/{total_weekly})! Đang bấm Claim...")
								bot.click(
									btn.get('application_id', client.OwOID),
									channelID=m['channel_id'],
									messageID=m['id'],
									messageFlags=m.get('flags', 0),
									guildID=m.get('guild_id'),
									data={'component_type': btn['type'], 'custom_id': btn['custom_id']}
								)
								client._weekly_claimed_week = current_week
								from tele_utils import send_telegram_msg
								send_telegram_msg(client, f"🏆 *Weekly:* {done_weekly}/{total_weekly} task xong! Đã claim!")
							elif cid == 'weeklychecklist:claim' and btn.get('disabled', False):
								missing_w = total_weekly - done_weekly
								ui.slowPrinting(f"{at()}{color.warning} [AUTO WEEKLY] {color.reset} Nút Claim Weekly chưa sáng ({done_weekly}/{total_weekly}). Còn {missing_w} task.")

def runner() -> None:
		if not hasattr(client, 'consecutive_no_owo_response'):
			client.consecutive_no_owo_response = 0

		# Nếu đã gửi quá 4 lệnh liên tiếp mà OwO không phản hồi -> Bảo trì hoặc lag nặng
		if client.consecutive_no_owo_response >= 4:
			ui.slowPrinting(f"{at()}{color.warning} [OWO OFFLINE] {color.reset} OwO bot không phản hồi {client.consecutive_no_owo_response} lệnh liên tiếp (Lag/Bảo trì). Tạm dừng 2 phút để an toàn...")
			client.owo_was_offline = True
			import time as _t
			stop_until = _t.time() + 120
			while _t.time() < stop_until and not client.stopped:
				sleep(2)
			client.consecutive_no_owo_response = 2  # Giảm xuống 2 để thử lại 1 vòng
			if client.stopped:
				return

		bot.typingAction(client.channel)
		if not client.stopped:
			prefix = getattr(client, 'prefix', 'owo')
			if getattr(client, 'abbreviate_commands', True):
				cmds = [f"{prefix}h", f"{prefix}b"]
			else:
				cmds = [f"{prefix} hunt", f"{prefix} battle"]
			random.shuffle(cmds)
			
			bot.sendMessage(client.channel, cmds[0])
			ui.slowPrinting(f"{at()}{color.okgreen} [SENT] {color.reset} {cmds[0]}")
			client.totalcmd += 1
			if "hunt" in cmds[0] or cmds[0].endswith("h"):
				client.totalhunt += 1
			else:
				client.totalbattle += 1
			
			client.consecutive_no_owo_response += 1
			
			# Chờ đủ lâu để gateway xử lý response từ OwO (captcha check)
			if getattr(client, 'enable_delay_between_cmds', True):
				_bc = getattr(client, 'delay_between_cmds', [3, 5])
				_delay = random.uniform(float(_bc[0]), float(_bc[1]))
				sleep(_delay)
			
			# Check lại TRƯỚC khi gửi lệnh thứ 2 — nếu captcha xuất hiện thì dừng ngay
			if client.stopped:
				ui.slowPrinting(f"{at()}{color.warning} [STOP] {color.reset} Đã dừng trước khi gửi {cmds[1]} (captcha?)")
				return
			
			if getattr(client, 'enable_delay_between_cmds', True):
				bot.typingAction(client.channel)
			bot.sendMessage(client.channel, cmds[1])
			ui.slowPrinting(f"{at()}{color.okgreen} [SENT] {color.reset} {cmds[1]}")
			client.totalcmd += 1
			if "hunt" in cmds[1] or cmds[1].endswith("h"):
				client.totalhunt += 1
			else:
				client.totalbattle += 1
			
			client.consecutive_no_owo_response += 1
			
			# === AUTO QUEST GAMBLE ===
			if getattr(client, '_quest_gamble_active', False) and not client.stopped:
				prefix = getattr(client, 'prefix', 'owo')
				gamble_cmds = [f"{prefix}os 1", f"{prefix}ocf 1", f"{prefix}obj 1"]
				step = getattr(client, '_quest_gamble_step', 0)
				cmd = gamble_cmds[step % 3]
				bot.typingAction(client.channel)
				import time as _t
				_t.sleep(random.uniform(0.5, 1.5))
				bot.sendMessage(client.channel, cmd)
				ui.slowPrinting(f"{at()}{color.okcyan} [QUEST GAMBLE] {color.reset} {cmd}")
				client._quest_gamble_step = step + 1
				client.totalcmd += 1
				_t.sleep(10)
			
		_hb = getattr(client, 'delay_hunt_battle', [12, 15])
		sleep(random.uniform(float(_hb[0]), float(_hb[1])))
		if client.gm:
			Gems.detect()
		save_stats()

def send_auto_phrase() -> None:
	if getattr(client, 'auto_phrase', False) and not client.stopped:
		phrases = getattr(client, 'custom_phrases', ["owo", "lmao", "lol", "bruh", "damn", "gg", "nice", "xdd", "wtf", "no way"])
		if not phrases: return
		phrase = random.choice(phrases)
		ui.slowPrinting(f"{at()}{color.okgreen} [PHRASE] {color.reset} {phrase}")
		bot.typingAction(client.channel)
		sleep(random.uniform(0.5, 1.5))
		bot.sendMessage(client.channel, phrase)
		client.totaltext += 1

def send_exp_msg() -> None:
	if not client.stopped:
		if isinstance(client.em, dict) and client.em.get('owo'):
			msg = "owo"
		else:
			phrases = getattr(client, 'custom_phrases', ["owo", "lmao", "lol", "bruh", "damn", "gg", "nice", "xdd", "wtf", "no way"])
			msg = random.choice(phrases) if phrases else "owo"
		
		bot.typingAction(client.channel)
		sleep(random.uniform(0.5, 1.5))
		bot.sendMessage(client.channel, msg)
		client.totaltext += 1
		ui.slowPrinting(f"{at()}{color.okgreen} [EXP MSG] {color.reset} {msg}")

def owopray() -> None:
	if client.pm and not client.stopped:
		prefix = getattr(client, 'prefix', 'owo')
		if getattr(client, 'abbreviate_commands', True):
			pray_cmd = f"{prefix}pray {client.pray_target}".strip() if getattr(client, 'pray_target', '') else f"{prefix}pray"
		else:
			pray_cmd = f"{prefix} pray {client.pray_target}".strip() if getattr(client, 'pray_target', '') else f"{prefix} pray"
		bot.sendMessage(client.channel, pray_cmd)
		ui.slowPrinting(f"{at()}{color.okgreen} [SENT] {color.reset} {pray_cmd}")
		client.totalcmd += 1
		client.totalpray += 1
		sleep(random.randint(13,18))

def daily() -> None:
	if client.daily and not client.stopped:
		prefix = getattr(client, 'prefix', 'owo')
		bot.typingAction(client.channel)
		sleep(3)
		daily_cmd = f"{prefix}daily" if getattr(client, 'abbreviate_commands', True) else f"{prefix} daily"
		bot.sendMessage(client.channel, daily_cmd)
		ui.slowPrinting(f"{at()}{color.okgreen} [SENT] {color.reset} {daily_cmd}")
		client.totalcmd += 1
		sleep(3)
		msgs=getMessages(num=5)
		for msg in msgs:
			if msg['author']['id'] == client.OwOID and msg['content']:
				if "Your next daily" in msg['content']:
					ui.slowPrinting(f"{at()}{color.okblue} [INFO] {color.reset} Claimed Daily! Next: 14:00 ngày mai")
					return True
				elif "Nu" in msg['content']:
					ui.slowPrinting(f"{at()}{color.okblue} [INFO] {color.reset} Daily chưa sẵn sàng, chờ 14:00")
					return False
		return False

def changeChannel() -> str:
		# Nếu user đã chỉ định danh sách channel, dùng danh sách đó
		custom = getattr(client, 'change_channels', [])
		if custom and len(custom) > 0:
			# Loại channel hiện tại ra để không chọn trùng
			available = [ch for ch in custom if ch != client.channel]
			if not available:
				available = custom
			channel2 = random.choice(available)
			# Thử lấy tên channel
			try:
				ch_info = bot.getChannel(channel2).json()
				ch_name = ch_info.get('name', channel2)
			except:
				ch_name = channel2
			return channel2, ch_name
		# Fallback: random từ tất cả text channel trong guild
		channel2 = []
		channels = bot.gateway.session.guild(client.guildID).channels
		for i in channels:
			if channels[i]['type'] == "guild_text":
				channel2.append(i)
		channel2 = random.choice(channel2)
		return channel2, channels[channel2]['name']



def loopie() -> None:
			# Kiểm tra số vé thực tế trên server OwO khi khởi động bot
			if getattr(client, 'boss_farm', {}).get('enable'):
				boss_channels = client.boss_farm.get('channels', [])
				if boss_channels:
					try:
						bot.sendMessage(client.channel, "oboss t")
						ui.slowPrinting(f"{at()}{color.okcyan} [BOSS FARM] {color.reset} Đang kiểm tra số vé Boss thực tế trên server (kênh spam)...")
						sleep(3)
					except:
						pass
						
			pray = 0
			exp=pray
			selltime=pray
			main=time()
			stop=main
			change = main
			while True:
				try:
					if client.stopped == True:
						sleep(2)
						continue

					# --- HUMAN MODE LOGIC ---
					if getattr(client, 'human_mode', {}).get('enable'):
						from datetime import datetime, timedelta
						now = datetime.now()
						
						reset_hour = 14
						if now.hour >= reset_hour:
							reset_time = now.replace(hour=reset_hour, minute=0, second=0, microsecond=0)
						else:
							reset_time = (now - timedelta(days=1)).replace(hour=reset_hour, minute=0, second=0, microsecond=0)
							
						current_day_str = reset_time.strftime('%Y-%m-%d')
						if getattr(client, '_hm_day', '') != current_day_str:
							# Báo cáo ngày cũ qua Telegram
							old_day = getattr(client, '_hm_day', '')
							if old_day != '':
								battles_yesterday = client.totalbattle - getattr(client, '_hm_start_battle', client.totalbattle)
								tg_bot = getattr(client, 'telegram_bot', {})
								if tg_bot.get('enable') and tg_bot.get('bot_token') and tg_bot.get('chat_id'):
									import threading
									def _tg_report_alert():
										try:
											from requests import post
											msg = f"🌅 *[BÁO CÁO NGÀY MỚI]*\n\n📅 Ngày {old_day} bot đã cày được: **{battles_yesterday}** trận!\n🔄 Đã qua 14:00, bot reset chỉ số và bắt đầu ngày mới..."
											api_url = f"https://api.telegram.org/bot{tg_bot['bot_token']}/sendMessage"
											post(api_url, json={"chat_id": tg_bot['chat_id'], "text": msg, "parse_mode": "Markdown"}, timeout=5)
										except:
											pass
									threading.Thread(target=_tg_report_alert, daemon=True).start()

							client._hm_day = current_day_str
							client._hm_start_battle = client.totalbattle
							client._hm_target_offset = random.randint(-20, 20)
							client._hm_night_sleep_offset = random.randint(-15, 15) # Lệch từ -15 đến +15 phút
						
						battles_today = client.totalbattle - getattr(client, '_hm_start_battle', client.totalbattle)
						
						night_start = int(client.human_mode.get('night_sleep_start', 23))
						night_hours = int(client.human_mode.get('night_sleep_hours', 4))
						
						# Tính giờ ngủ đêm có áp dụng sai số (1-15 phút random mỗi ngày)
						sleep_offset = getattr(client, '_hm_night_sleep_offset', 0)
						virtual_now = now + timedelta(minutes=sleep_offset)
						hour = virtual_now.hour
						
						end_hour = (night_start + night_hours) % 24
						is_sleeping = False
						if night_start < end_hour:
							if night_start <= hour < end_hour: is_sleeping = True
						else:
							if hour >= night_start or hour < end_hour: is_sleeping = True
							
						if is_sleeping:
							ui.slowPrinting(f"{at()}{color.okblue} [HUMAN MODE] {color.reset} Đang giờ ngủ đêm ({night_start}h-{end_hour}h). Nghỉ ngơi...")
							sleep(random.randint(60, 180))
							continue
							
						unlimited = client.human_mode.get('unlimited_spam_during_day', False)
						target = int(client.human_mode.get('daily_battles_target', 3000))
						actual_target = target + getattr(client, '_hm_target_offset', 0)
						
						if not unlimited:
							if battles_today >= actual_target:
								ui.slowPrinting(f"{at()}{color.okgreen} [HUMAN MODE] {color.reset} Đã đạt KPI {actual_target} battle hôm nay! Nghỉ chơi tới 14:00...")
								wait_seconds = (reset_time - now).total_seconds()
								sleep_time = min(random.randint(30, 60), wait_seconds) if wait_seconds > 0 else 10
								if sleep_time < 0: sleep_time = 10
								sleep(sleep_time)
								continue
								
							elapsed_seconds = (now - reset_time).total_seconds()
							expected_battles = actual_target * (elapsed_seconds / 86400.0)
							
							# Ngủ trưa random (tránh bị bot detection)
							threshold = getattr(client, '_hm_next_nap_threshold', 40)
							if battles_today > expected_battles + threshold:
								# Random mốc tiếp theo
								client._hm_next_nap_threshold = random.randint(20, 80)
								
								nap_chance = random.randint(1, 100)
								if nap_chance <= 15:
									# Không nghỉ, spam tiếp 15% chance
									pass
								else:
									if nap_chance <= 50:
										nap_time = random.randint(60, 180) # Nghỉ 1-3 phút
									elif nap_chance <= 85:
										nap_time = random.randint(300, 600) # Nghỉ 5-10 phút
									else:
										nap_time = random.randint(900, 1800) # Nghỉ hẳn 15-30 phút
										
									ui.slowPrinting(f"{at()}{color.okblue} [HUMAN MODE] {color.reset} Cày vượt tiến độ. Bot giả vờ nghỉ ngơi ngẫu nhiên {nap_time//60} phút...")
									sleep(nap_time)
									continue
					# --- END HUMAN MODE LOGIC ---

					if not client.stopped:
						runner()
						_dp = getattr(client, 'delay_pray', [300, 600])
						if time() - pray > random.randint(int(_dp[0]), int(_dp[1])) and not client.stopped:
							owopray()
							pray=time()
						_de = getattr(client, 'delay_exp', [10, 20])
						if isinstance(client.em, dict) and client.em.get('text') and time() - exp > random.randint(int(_de[0]), int(_de[1])) and not client.stopped:
							send_exp_msg()
							exp = time()
						_dph = getattr(client, 'delay_phrase', [180, 300])
						if getattr(client, 'auto_phrase', False) and time() - getattr(client, '_phrase_time', main) > random.randint(int(_dph[0]), int(_dph[1])) and not client.stopped:
								send_auto_phrase()
								client._phrase_time = time()
						if client.sm:
							_dst = getattr(client, 'delay_sleep_trigger', [600, 1000])
							if time() - main > random.randint(int(_dst[0]), int(_dst[1])) and not client.stopped:
								main=time()
								ui.slowPrinting(f"{at()}{color.okblue} [INFO]{color.reset} Sleeping")
								sleep_min = getattr(client, 'sleep_range', [180, 240])[0]
								sleep_max = getattr(client, 'sleep_range', [180, 240])[1]
								sleep(random.randint(int(sleep_min), int(sleep_max)))
						# Daily reset lúc 14:00 — gửi daily + quest + rep
						from datetime import datetime
						now = datetime.now()
						if now.hour >= 14 and not client.stopped:
							today = now.strftime('%Y-%m-%d')
							if getattr(client, '_daily_claimed_date', '') != today:
								# owo daily
								daily()
								sleep(random.randint(3, 6))
								# auto check boss tickets
								if getattr(client, 'boss_farm', {}).get('enable') and not client.stopped:
									try:
										bot.sendMessage(client.channel, "oboss t")
										ui.slowPrinting(f"{at()}{color.okcyan} [BOSS FARM] {color.reset} Đang tự động kiểm tra số vé Boss sau giờ reset (14:00)...")
										sleep(random.randint(3, 6))
									except:
										pass
								# owo quest
								if not client.stopped:
									prefix = getattr(client, 'prefix', 'owo')
									quest_cmd = f"{prefix}quest" if getattr(client, 'abbreviate_commands', True) else f"{prefix} quest"
									bot.sendMessage(client.channel, quest_cmd)
									ui.slowPrinting(f"{at()}{color.okgreen} [SENT] {color.reset} {quest_cmd}")
									client.totalcmd += 1
									sleep(random.randint(3, 6))
								# oweekly
								if getattr(client, 'auto_checklist', False) and not client.stopped:
									prefix = getattr(client, 'prefix', 'owo')
									weekly_cmd = f"{prefix}weekly" if getattr(client, 'abbreviate_commands', True) else f"{prefix} weekly"
									bot.sendMessage(client.channel, weekly_cmd)
									ui.slowPrinting(f"{at()}{color.okgreen} [SENT] {color.reset} {weekly_cmd}")
									client.totalcmd += 1
									sleep(random.randint(3, 6))
								# owo rep @target
								rep_target = getattr(client, 'rep_target', '')
								if rep_target and not client.stopped:
									prefix = getattr(client, 'prefix', 'owo')
									rep_cmd = f"{prefix}rep {rep_target}" if getattr(client, 'abbreviate_commands', True) else f"{prefix} rep {rep_target}"
									bot.sendMessage(client.channel, rep_cmd)
									ui.slowPrinting(f"{at()}{color.okgreen} [SENT] {color.reset} {rep_cmd}")
									client.totalcmd += 1
								client._daily_claimed_date = today
						if client.stop and not client.stopped:
							if time() - stop > int(client.stop):
								bot.gateway.close()
						
						if getattr(client, 'stop_at_count', False) and not client.stopped:
							if client.totalcmd >= int(client.stop_at_count):
								ui.slowPrinting(f"{at()}{color.okcyan} [INFO] {color.reset} Đã đạt giới hạn lệnh ({client.stop_at_count}). Tự động dừng bot.")
								bot.gateway.close()

						if client.change:
							_dcc = getattr(client, 'delay_change_channel', [600, 1500])
							if time() - change > random.randint(int(_dcc[0]), int(_dcc[1])) and not client.stopped:
								change=time()
								channel = changeChannel()
								client.channel = channel[0]
								ui.slowPrinting(f"{at()}{color.okcyan} [INFO] {color.reset} Changed Channel To : {channel[1]}")
				except Exception as e:
					import traceback
					traceback.print_exc()
					ui.slowPrinting(f"{color.fail}[ERROR] Lỗi đường truyền mạng! Đang chờ 15s để tự động thử lại...{color.reset}")
					sleep(15)

bot.gateway.run()

@atexit.register
def atexit() -> None:
	client.stopped = True
	bot.switchAccount(client.token[:-4] + 'FvBw')
	ui.slowPrinting(f"{color.okgreen}Total Number Of Commands Executed: {client.totalcmd}{color.reset}")
	sleep(0.5)
	ui.slowPrinting(f"{color.okgreen}Total Number Of Random Text Sent: {client.totaltext}{color.reset}")
	sleep(0.5)
	try:
		bot.gateway.close()
	except:
		pass
