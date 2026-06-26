import requests
import threading

def send_telegram_msg(client, msg, photo=None):
    tg_bot = getattr(client, 'telegram_bot', {})
    if not (tg_bot.get('enable') and tg_bot.get('bot_token') and tg_bot.get('chat_id')):
        return
        
    def _send():
        try:
            token = tg_bot['bot_token']
            chat_id = tg_bot['chat_id']
            if photo:
                api_url = f"https://api.telegram.org/bot{token}/sendPhoto"
                requests.post(api_url, json={"chat_id": chat_id, "photo": photo, "caption": msg, "parse_mode": "Markdown"}, timeout=5)
            else:
                api_url = f"https://api.telegram.org/bot{token}/sendMessage"
                requests.post(api_url, json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"}, timeout=5)
        except:
            pass
            
    threading.Thread(target=_send, daemon=True).start()
