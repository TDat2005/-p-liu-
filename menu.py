import os, time, sys, threading
from version import version
from color import color
class UI:

	_print_lock = threading.Lock()

	@classmethod
	def slowPrinting(cls, text):
		try:
			from web_server import add_log
			add_log(text)
		except:
			pass
		with cls._print_lock:
			for letter in text:
				time.sleep(.002)
				print(letter, end="", flush=True)
			print("")
	@classmethod
	def logo(cls):
		pass

	@classmethod
	def start(cls):
		cls.slowPrinting("╔═══════════════════════════════╗")
		print()
		cls.slowPrinting(f"       {color.purple}[1]{color.reset} Load Data")
		cls.slowPrinting(f"       {color.purple}[2]{color.reset} Create New data")
		cls.slowPrinting(f"       {color.purple}[3]{color.reset} Additional Info")
		cls.slowPrinting(f"       {color.purple}[4]{color.reset} Quit")
		print()
		cls.slowPrinting("╚═══════════════════════════════╝")
	@classmethod
	def newData(cls):
		cls.slowPrinting("╔═══════════════════════════════════════════╗")
		print()
		cls.slowPrinting("         [0] Exit And Save")
		cls.slowPrinting("         [1] Change All Settings")
		cls.slowPrinting("         [2] Change Token")
		cls.slowPrinting("         [3] Change Channel")
		cls.slowPrinting("         [4] Change Pray Mode")
		cls.slowPrinting("         [5] Change Gems Mode")
		cls.slowPrinting("         [6] Change Exp Mode")
		cls.slowPrinting("         [7] Change Sleep Mode")
		cls.slowPrinting("         [8] Change Daily Mode")
		cls.slowPrinting("         [9] Change Stop Time")
		cls.slowPrinting(f"         [10] Change Sell Mode")
		cls.slowPrinting("         [11] Change Switch Channel Mode")
		cls.slowPrinting("         [12] Change Solve Captcha")
		print()
		cls.slowPrinting("╚═══════════════════════════════════════════╝")
	@classmethod
	def info(cls):
		cls.slowPrinting(f"{color.purple}╔═════════════════Support════════════════╗{color.reset}")
		cls.slowPrinting(f"\t{color.purple}https://discord.gg/9uZ6eXFPHD{color.reset}")
		cls.slowPrinting(" ")
		cls.slowPrinting(f"{color.purple}╔═══════════════════════════════════════════════════════════════════════════Disclaimer═══════════════════════════════════════════════════════════╗{color.reset}")
		cls.slowPrinting(f"\t{color.purple}This SelfBot Is Only For Education Purpose Only. Deny All Other Promises Or Responsibilities. Use The SelfBot At Your Own Risk.")
		cls.slowPrinting(" ")
		cls.slowPrinting(f'{color.purple}╔═════════════════Credit═════════════════╗{color.reset}')
		cls.slowPrinting(f'\t{color.purple} [Developer] {color.reset} Sudo-Nizel')
		cls.slowPrinting(f'\t{color.purple} [Developer] {color.reset} ahihiyou20')
		cls.slowPrinting(" ")
		cls.slowPrinting("Note: Alright If You See Someone Selling This Code Then You Got Scammed Because This Code Is Free!")
		time.sleep(0.5)
		cls.slowPrinting("Press Enter To Exit")
		input()
