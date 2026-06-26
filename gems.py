from time import sleep, strftime, localtime
from color import color
from menu import UI
from re import findall
import re
ui= UI()

# Bảng màu gem — mỗi màu gồm 3 loại: Star, Gold, Nature
# Index 0=Red, 1=Orange, 2=Yellow, 3=Green, 4=Blue, 5=Purple, 6=White
COLOR_NAMES = ['🔴 Red', '🟠 Orange', '🟡 Yellow', '🟢 Green', '🔵 Blue', '🟣 Purple', '⚪ White']
COLOR_GEMS = [
    # (Star, Gold, Nature)
    (51, 65, 72),   # Red
    (52, 66, 73),   # Orange
    (53, 67, 74),   # Yellow
    (54, 68, 75),   # Green
    (55, 69, 76),   # Blue
    (56, 70, 77),   # Purple
    (57, 71, 78),   # White
]

class gems:
	def __init__(self, bot, client):
		self.bot = bot
		self.client = client
		self.regex = r"gem(\d):\d+>`\[(\d+)"

	def at(self):
		return f'\033[0;43m{strftime("%d %b %Y %H:%M:%S", localtime())}\033[0;21m'

	def useGems(self):
		"""Tìm bộ 3 gem đồng màu trong inventory và gắn vào.
		Ưu tiên màu thấp (Red) → màu cao (White)."""
		self.bot.typingAction(str(self.client.channel))
		sleep(3)
		prefix = getattr(self.client, 'prefix', 'owo')
		inv_cmd = f"{prefix}inv" if getattr(self.client, 'abbreviate_commands', True) else f"{prefix} inventory"
		self.bot.sendMessage(str(self.client.channel), inv_cmd)
		ui.slowPrinting(f"{self.at()}{color.okgreen} [SENT] {color.reset} {inv_cmd}")
		self.client.totalcmd += 1
		sleep(2)

		msgs = self.bot.getMessages(str(self.client.channel), num=10)
		msgs = msgs.json()
		inv_content = None
		for i in range(len(msgs)):
			if msgs[i]['author']['id'] == self.client.OwOID and 'Inventory' in msgs[i]['content']:
				inv_content = msgs[i]['content']
		if not inv_content:
			ui.slowPrinting(f"{self.at()}{color.okcyan} [INFO] {color.reset} Không đọc được Inventory")
			sleep(3)
			self.client.totalcmd -= 1
			return

		# OwO dùng Unicode superscript cho số lượng: ⁰¹²³⁴⁵⁶⁷⁸⁹
		sup_map = {'⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9'}
		
		def parse_sup(s):
			if not s:
				return 1
			num_str = ''.join(sup_map.get(c, '') for c in s)
			return int(num_str) if num_str else 1

		# Pattern: `ITEM_ID`<emoji>SUPERSCRIPT_DIGITS
		entries = re.findall(r'`(\d{2,3})`(?:<[^>]+>|[^\s`⁰¹²³⁴⁵⁶⁷⁸⁹])*([⁰¹²³⁴⁵⁶⁷⁸⁹]+)?', inv_content)

		# Lọc gem IDs (51-78) với số lượng đúng
		gem_ids = []
		for item_id_str, sup_qty in entries:
			val = int(item_id_str)
			if 50 < val < 79:
				qty = parse_sup(sup_qty)
				gem_ids.extend([val] * qty)

		ui.slowPrinting(f"{self.at()}{color.okblue} [INFO] {color.reset} Tìm thấy {len(gem_ids)} gems trong inventory")

		# Duyệt từng màu từ thấp → cao, tìm bộ 3 đầu tiên đủ cả Star + Gold + Nature
		for color_idx, (star_id, gold_id, nature_id) in enumerate(COLOR_GEMS):
			has_star = star_id in gem_ids
			has_gold = gold_id in gem_ids
			has_nature = nature_id in gem_ids

			if has_star and has_gold and has_nature:
				# Tìm được bộ đủ 3 loại đồng màu!
				use_ids = [str(star_id).zfill(3), str(gold_id).zfill(3), str(nature_id).zfill(3)]
				ui.slowPrinting(f"{self.at()}{color.okblue} [INFO] {color.reset} Dùng bộ {COLOR_NAMES[color_idx]}: {' '.join(use_ids)}")
				sleep(3)
				prefix = getattr(self.client, 'prefix', 'owo')
				use_cmd = f"{prefix}use " + ' '.join(use_ids) if getattr(self.client, 'abbreviate_commands', True) else f"{prefix} use " + ' '.join(use_ids)
				self.bot.sendMessage(str(self.client.channel), use_cmd)
				ui.slowPrinting(f"{self.at()}{color.okgreen} [SENT] {color.reset} {use_cmd}")
				self.client.totalcmd += 1
				return

		ui.slowPrinting(f"{self.at()}{color.okcyan} [INFO] {color.reset} Không có bộ gem đồng màu nào đủ 3 loại")
		self.client.gm = False
		try:
			import json, os
			settings_path = f'{os.getcwd()}/settings.json'
			with open(settings_path, 'r', encoding='utf-8') as f:
				s = json.load(f)
			s['gm'] = False
			with open(settings_path, 'w', encoding='utf-8') as f:
				json.dump(s, f, indent=4)
		except Exception:
			pass
		ui.slowPrinting(f"{self.at()}{color.warning} [WARNING] {color.reset} Đã tự động tắt tính năng Auto Gem (gm=False) vì hết gem hợp lệ!")

	def detect(self):
		"""Kiểm tra sau mỗi lần hunt — chỉ gắn gem mới khi 0 gem đang hoạt động."""
		m = self.bot.getMessages(self.client.channel, num=10)
		m = m.json()
		if type(m) is list:
			hunt_msg = None
			for i in range(len(m)):
				if m[i]['author']['id'] == self.client.OwOID and "**🌱" in m[i]['content']:
					hunt_msg = m[i]
					break
			if not hunt_msg:
				return

			# Parse gem đang gắn từ message hunt
			current_gems = findall(self.regex, hunt_msg['content'])

			# Chỉ gắn gem mới khi KHÔNG CÒN gem nào đang hoạt động
			if len(current_gems) == 0:
				ui.slowPrinting(f"{self.at()}{color.okblue} [INFO] {color.reset} Hết gem! Đang tìm bộ gem mới...")
				self.useGems()
