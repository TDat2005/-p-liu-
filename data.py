from version import Version
from requests import get
from color import color
from menu import UI
from time import sleep
from re import findall
from inputimeout import TimeoutOccurred, inputimeout
from webbrowser import open as open_browser
from os import getcwd
import json
ui = UI()
class data:
	def __init__(self):
		self.commands=[
			"hunt",
			"hunt",
			"battle"
			]
		self.wbm = [13,18]
		self.OwOID = '408785106942164992'
		self.totalcmd = 0
		self.totaltext = 0
		self.totalhunt = 0
		self.totalbattle = 0
		self.totalpray = 0
		try:
			with open(f'{getcwd()}/stats.json', 'r', encoding='utf-8') as f:
				st = json.load(f)
				self.totalcmd = st.get('totalcmd', 0)
				self.totaltext = st.get('totaltext', 0)
				self.totalhunt = st.get('totalhunt', 0)
				self.totalbattle = st.get('totalbattle', 0)
				self.totalpray = st.get('totalpray', 0)
		except:
			pass
		self.stopped = False
		self.version = int(''.join(map(str, Version)))
		self.wait_time_daily = 60
		with open(f'{getcwd()}/settings.json', "r", encoding="utf-8") as file:
			data = json.load(file)
			self.token = data["token"]
			self.channel = data["channel"]
			self.gm = data["gm"]
			self.sm = data["sm"]
			self.pm = data["pm"]
			self.em = data["em"]
			self.daily = data["daily"]
			self.stop = data["stop"]
			self.stop_at_count = data.get("stop_at_count", False)
			self.human_mode = data.get("human_mode", {
				"enable": False,
				"unlimited_spam_during_day": False,
				"daily_battles_target": 3000,
				"night_sleep_start": 23,
				"night_sleep_hours": 4
			})

			self.sell = data.get('sell', {})
			self.solve = data.get('solve', {})
			self.change = data.get('change', False)
			self.boss_farm = data.get('boss_farm', {'enable': False, 'channels': []})
			self.boss_tickets = 3
			self.last_boss_ticket_reset = __import__('time').time()
			self.pray_target = data.get('pray_target', '')
			self.rep_target = data.get('rep_target', '')
			self.auto_phrase = data.get('auto_phrase', False)
			self.custom_phrases = data.get('custom_phrases', ["owo", "lmao", "lol", "bruh", "damn", "gg", "nice", "xdd", "wtf", "no way"])
			self.telegram_bot = data.get('telegram_bot', {"enable": False, "bot_token": "", "chat_id": ""})
			self.ntfy = data.get('ntfy', {"enable": False, "topic": "owo-captcha-alert", "server": "https://ntfy.sh"})
			self.change_channels = data.get('change_channels', [])
			self.auto_accept_battle = data.get('auto_accept_battle', True)
			self.auto_respond = data.get('auto_respond', {})
			self.prefix = data.get('prefix', 'owo')
			self.abbreviate_commands = data.get('abbreviate_commands', True)
	
			self.sleep_range = data.get('sleep_range', [180, 240])
			self.auto_huntbot = data.get('auto_huntbot', {})
			self.huntbot_cash = data.get('huntbot_cash', '24h')

			# === Delay Settings (tất cả đều là [min, max] tính bằng giây) ===
			self.delay_hunt_battle = data.get('delay_hunt_battle', [12, 15])       # Delay giữa mỗi vòng hunt/battle
			self.delay_between_cmds = data.get('delay_between_cmds', [3, 5])       # Delay giữa 2 lệnh hunt ↔ battle (tối thiểu 3s để gateway kịp phát hiện captcha)
			self.enable_delay_between_cmds = data.get('enable_delay_between_cmds', True) # Bật tắt delay giữa 2 lệnh
			self.delay_pray = data.get('delay_pray', [300, 600])                   # Khoảng cách giữa các lần pray
			self.delay_exp = data.get('delay_exp', [10, 20])                       # Khoảng cách gửi EXP text
			self.delay_phrase = data.get('delay_phrase', [180, 300])               # Khoảng cách gửi auto phrase
			self.delay_sleep_trigger = data.get('delay_sleep_trigger', [600, 1000])# Bao lâu thì trigger sleep
			self.delay_sell = data.get('delay_sell', [600, 1000])                  # Khoảng cách sell
			self.delay_change_channel = data.get('delay_change_channel', [600, 1500]) # Khoảng cách đổi kênh

			self.dmsID = None
	def check(self):
		if self.token and self.channel == 'nothing':
			ui.slowPrinting(f"{color.fail} !!! [ERROR] !!! {color.reset} Please Enter Information To Continue")
			sleep(2)
			from newdata import main
			main()
		else:
			response = get('https://discord.com/api/v9/users/@me',headers={"Authorization": self.token})
			if not response.ok:
				ui.slowPrinting(f"{color.fail} !!! [ERROR] !!! {color.reset} Invalid Token")
				sleep(2)
			else:
				self.user = response.json()
