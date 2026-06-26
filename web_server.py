from flask import Flask, jsonify, request, send_from_directory, render_template, Response
from flask_cors import CORS
import json
import os
import threading
import logging
from collections import deque
import requests as http_requests

app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)

# Tắt log mặc định của Flask để console không bị rối
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

def check_auth(username, password):
    return username == 'admin' and password == '123456'

def authenticate():
    return Response(
    'Vui lòng đăng nhập để truy cập Web Console.\n'
    'Tài khoản: admin | Mật khẩu: 123456', 401,
    {'WWW-Authenticate': 'Basic realm="Login Required"'})

@app.before_request
def require_auth():
    # Only protect endpoints if not testing locally, or always protect
    auth = request.authorization
    if not auth or not check_auth(auth.username, auth.password):
        return authenticate()

# Lưu trữ log gần đây (tối đa 200 dòng)
log_buffer = deque(maxlen=200)
bot_client_ref = None
bot_instance_ref = None  # discum bot instance
gems_ref = None  # gems instance

def add_log(message):
    """Hàm này sẽ được gọi từ main.py để thêm log"""
    import re
    clean_msg = re.sub(r'\033\[[0-9;]*m', '', message)
    log_buffer.append(clean_msg)

def set_bot_client(client):
    global bot_client_ref
    bot_client_ref = client

def set_bot_instance(bot, gems_obj=None):
    """Lưu reference tới discum bot và gems object để quick actions dùng"""
    global bot_instance_ref, gems_ref
    bot_instance_ref = bot
    gems_ref = gems_obj

def _read_settings():
    try:
        with open('settings.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}

def _write_settings(settings):
    with open('settings.json', 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=4)

@app.route("/")
def index():
    return render_template("index.html")

channel_name_cache = {}

def get_channel_name(channel_id, token):
    if not channel_id or not token or channel_id == 'nothing': return str(channel_id)
    if channel_id in channel_name_cache: return channel_name_cache[channel_id]
    try:
        import requests
        r = requests.get(f"https://discord.com/api/v9/channels/{channel_id}", headers={"Authorization": token}, timeout=3)
        if r.status_code == 200:
            name = r.json().get('name')
            if name:
                channel_name_cache[channel_id] = f"#{name}"
                return channel_name_cache[channel_id]
    except:
        pass
    return str(channel_id)

@app.route("/api/status", methods=["GET"])
def get_status():
    if bot_client_ref is None:
        return jsonify({"error": "Bot not ready"}), 503
        
    settings = _read_settings()
        
    return jsonify({
        "totalcmd": bot_client_ref.totalcmd,
        "totaltext": bot_client_ref.totaltext,
        "totalhunt": getattr(bot_client_ref, 'totalhunt', 0),
        "totalbattle": getattr(bot_client_ref, 'totalbattle', 0),
        "totalpray": getattr(bot_client_ref, 'totalpray', 0),
        "is_stopped": bot_client_ref.stopped,
        "channel": bot_client_ref.channel,
        "channel_name": get_channel_name(bot_client_ref.channel, bot_client_ref.token),
        "settings": settings
    })

@app.route("/api/logs", methods=["GET"])
def get_logs():
    return jsonify({"logs": list(log_buffer)})

@app.route("/api/settings", methods=["POST"])
def update_settings():
    if bot_client_ref is None:
        return jsonify({"error": "Bot not ready"}), 503
        
    data = request.json
    try:
        settings = _read_settings()
            
        # Cập nhật cài đặt
        for key, value in data.items():
            settings[key] = value
            # Đồng bộ với client đang chạy
            if hasattr(bot_client_ref, key):
                setattr(bot_client_ref, key, value)
                    
        _write_settings(settings)
            
        return jsonify({"success": True, "settings": settings})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/validate_token", methods=["POST"])
def validate_token():
    """Validate a Discord token by calling Discord API"""
    data = request.json
    token = data.get('token', '').strip()
    if not token:
        return jsonify({"valid": False, "error": "Token trống"}), 400
    
    try:
        r = http_requests.get(
            'https://discord.com/api/v9/users/@me',
            headers={"Authorization": token},
            timeout=10
        )
        if r.ok:
            user = r.json()
            avatar_url = None
            if user.get('avatar'):
                avatar_url = f"https://cdn.discordapp.com/avatars/{user['id']}/{user['avatar']}.png?size=128"
            return jsonify({
                "valid": True,
                "user": {
                    "id": user.get('id'),
                    "username": user.get('username'),
                    "discriminator": user.get('discriminator', '0'),
                    "avatar_url": avatar_url,
                    "global_name": user.get('global_name', '')
                }
            })
        else:
            return jsonify({"valid": False, "error": "Token không hợp lệ"}), 200
    except Exception as e:
        return jsonify({"valid": False, "error": str(e)}), 500

@app.route("/api/update_token", methods=["POST"])
def update_token():
    """Update token in settings.json (requires bot restart)"""
    data = request.json
    token = data.get('token', '').strip()
    if not token:
        return jsonify({"success": False, "error": "Token trống"}), 400
    
    try:
        settings = _read_settings()
        settings['token'] = token
        _write_settings(settings)
        return jsonify({"success": True, "message": "Token đã được cập nhật. Vui lòng restart bot."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/update_channel", methods=["POST"])
def update_channel():
    """Update channel ID"""
    data = request.json
    channel = data.get('channel', '').strip()
    if not channel:
        return jsonify({"success": False, "error": "Channel ID trống"}), 400
    
    try:
        settings = _read_settings()
        settings['channel'] = channel
        _write_settings(settings)
        
        # Đồng bộ live với bot đang chạy
        if bot_client_ref:
            bot_client_ref.channel = channel
        
        return jsonify({"success": True, "message": "Channel ID đã được cập nhật."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/gems_config", methods=["POST"])
def update_gems_config():
    """Update gem types configuration"""
    data = request.json
    gem_types = data.get('gem_types', [1, 3, 4])
    
    try:
        # Gem types are stored in gems.py as self.gemtypes
        # We sync via settings.json
        settings = _read_settings()
        settings['gem_types'] = gem_types
        _write_settings(settings)
        
        return jsonify({"success": True, "gem_types": gem_types})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/toggle_stop", methods=["POST"])
def toggle_stop():
    if bot_client_ref is None:
        return jsonify({"error": "Bot not ready"}), 503
    
    bot_client_ref.stopped = not bot_client_ref.stopped
    return jsonify({"success": True, "stopped": bot_client_ref.stopped})

@app.route("/api/ping", methods=["GET"])
def ping():
    """Health check — frontend dùng để biết server đã sống lại chưa"""
    return jsonify({"pong": True})

@app.route("/api/test_telegram_bot", methods=["POST"])
def test_telegram_bot():
    """Test Telegram Bot API - gửi tin nhắn test"""
    try:
        settings = _read_settings()
        tg = settings.get('telegram_bot', {})
        bot_token = tg.get('bot_token', '').strip()
        chat_id = tg.get('chat_id', '').strip()
        
        if not bot_token:
            return jsonify({"success": False, "error": "Chưa nhập Bot Token!"}), 400
        if not chat_id:
            return jsonify({"success": False, "error": "Chưa có Chat ID! Bấm nút 🔍 Lấy Chat ID trước."}), 400
        
        api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        msg = "🔔 *Test thành công!*\n\n✅ Bot OwO Dashboard đã kết nối Telegram.\nKhi có Captcha, bạn sẽ nhận được tin nhắn liên tục tại đây!"
        
        res = http_requests.post(api_url, json={
            "chat_id": chat_id,
            "text": msg,
            "parse_mode": "Markdown"
        }, timeout=10)
        
        data = res.json()
        if data.get('ok'):
            return jsonify({"success": True, "message": "✅ Đã gửi tin nhắn test! Kiểm tra Telegram."})
        else:
            desc = data.get('description', 'Lỗi không xác định')
            if 'chat not found' in desc.lower():
                return jsonify({"success": False, "error": f"Chat ID sai! Hãy bấm 🔍 Lấy Chat ID."}), 400
            elif 'unauthorized' in desc.lower():
                return jsonify({"success": False, "error": "Bot Token không hợp lệ!"}), 400
            return jsonify({"success": False, "error": f"Lỗi: {desc}"}), 400
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/get_telegram_chat_id", methods=["POST"])
def get_telegram_chat_id():
    """Tự động lấy Chat ID từ tin nhắn gần nhất gửi đến bot"""
    try:
        settings = _read_settings()
        tg = settings.get('telegram_bot', {})
        bot_token = tg.get('bot_token', '').strip()
        
        if not bot_token:
            return jsonify({"success": False, "error": "Chưa nhập Bot Token!"}), 400
        
        api_url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
        res = http_requests.get(api_url, timeout=10)
        data = res.json()
        
        if not data.get('ok'):
            return jsonify({"success": False, "error": "Bot Token không hợp lệ!"}), 400
        
        results = data.get('result', [])
        if not results:
            return jsonify({"success": False, "error": "Chưa có tin nhắn! Hãy mở chat với bot và gửi /start trước."}), 400
        
        # Lấy chat_id từ tin nhắn gần nhất
        last_msg = results[-1]
        chat = last_msg.get('message', {}).get('chat', {})
        chat_id = str(chat.get('id', ''))
        chat_name = chat.get('first_name', '') or chat.get('username', '')
        
        if chat_id:
            # Tự động lưu vào settings
            tg['chat_id'] = chat_id
            settings['telegram_bot'] = tg
            _write_settings(settings)
            
            # Sync với client đang chạy
            if bot_client_ref and hasattr(bot_client_ref, 'telegram_bot'):
                bot_client_ref.telegram_bot['chat_id'] = chat_id
            
            return jsonify({"success": True, "chat_id": chat_id, "chat_name": chat_name, 
                          "message": f"✅ Đã tìm thấy Chat ID: {chat_id} ({chat_name})"})
        
        return jsonify({"success": False, "error": "Không tìm thấy Chat ID!"}), 400
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/test_ntfy", methods=["POST"])
def test_ntfy():
    """Test Ntfy.sh push notification"""
    try:
        settings = _read_settings()
        ntfy = settings.get('ntfy', {})
        topic = ntfy.get('topic', '').strip()
        server = ntfy.get('server', 'https://ntfy.sh').strip().rstrip('/')
        
        if not topic:
            return jsonify({"success": False, "error": "Chưa nhập Topic!"}), 400
        
        ntfy_url = f"{server}/{topic}"
        res = http_requests.post(ntfy_url,
            data="Test thanh cong! Bot OwO Dashboard da ket noi Ntfy. Khi co Captcha ban se nhan thong bao khan cap!".encode('utf-8'),
            headers={
                "Title": "Test OwO Bot Alert - Ket noi OK",
                "Priority": "urgent",
                "Tags": "warning,white_check_mark",
            }, timeout=10)
        
        if res.ok:
            return jsonify({"success": True, "message": f"✅ Đã gửi thông báo test tới topic: {topic}"})
        else:
            return jsonify({"success": False, "error": f"Lỗi: HTTP {res.status_code}"}), 400
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/restart", methods=["POST"])
def restart_bot():
    import os, sys
    def restart_task():
        import time
        time.sleep(0.5)
        try:
            os.execv(sys.executable, [sys.executable] + sys.argv)
        except Exception as e:
            os._exit(1)
    
    threading.Thread(target=restart_task, daemon=True).start()
    return jsonify({"success": True})

# ===== Checklist — gửi owo checklist và parse kết quả =====

@app.route("/api/cmd/checklist", methods=["POST"])
def cmd_checklist():
    """Gửi owo checklist và parse kết quả"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    try:
        import time, re
        channel = bot_client_ref.channel
        prefix = getattr(bot_client_ref, 'prefix', 'owo')
        checklist_cmd = f"{prefix}cl" if getattr(bot_client_ref, 'abbreviate_commands', True) else f"{prefix} checklist"
        bot_instance_ref.sendMessage(channel, checklist_cmd)
        add_log(f"[INFO] Quick Action: {checklist_cmd}")
        time.sleep(3)
        
        # Đọc messages và tìm response checklist từ OwO
        msgs = bot_instance_ref.getMessages(channel, num=10).json()
        owo_id = bot_client_ref.OwOID
        checklist_data = {
            "daily": False,
            "vote": False,
            "cookie": False,
            "quest": False,
            "lootboxes": False,
            "crates": False,
            "rewards": False,
            "timer": ""
        }
        
        for msg in msgs:
            if msg['author']['id'] != owo_id:
                continue
            
            content = msg.get('content', '')
            
            # Thu thập TẤT CẢ text từ embeds: title, description, fields, footer
            embed_lines = []
            if msg.get('embeds'):
                for embed in msg['embeds']:
                    if embed.get('title'):
                        embed_lines.append(embed['title'])
                    if embed.get('description'):
                        embed_lines.append(embed['description'])
                    # Quan trọng: fields chứa từng mục checklist
                    for field in embed.get('fields', []):
                        field_text = (field.get('name', '') + ' ' + field.get('value', '')).strip()
                        if field_text:
                            embed_lines.append(field_text)
                    if embed.get('footer', {}).get('text'):
                        embed_lines.append(embed['footer']['text'])
            
            full_text = content + '\n' + '\n'.join(embed_lines)
            full_lower = full_text.lower()
            
            # Chỉ xử lý message liên quan đến checklist
            if 'checklist' not in full_lower and 'daily' not in full_lower:
                continue
            
            # Helper: kiểm tra 1 dòng có phải "đã hoàn thành" không
            # OwO dùng: ☑, ✅, ~~strikethrough~~, "claimed", "found all"
            def is_done(line):
                return any(marker in line for marker in ['☑', '✅', '~~']) or \
                       'claimed' in line.lower() or 'found all' in line.lower() or \
                       'used your cookie' in line.lower()
            
            # Parse từng dòng riêng biệt để tránh nhầm lẫn giữa các mục
            all_lines = full_text.split('\n')
            for line in all_lines:
                ll = line.lower().strip()
                if not ll:
                    continue
                
                # Daily
                if 'daily' in ll and ('vote' not in ll or 'daily' in ll.split('vote')[0]):
                    if 'daily' in ll and 'vote' not in ll:
                        checklist_data['daily'] = is_done(line)
                
                # Vote — parse riêng từng dòng chứa "vote"
                if 'vote' in ll and 'daily' not in ll:
                    checklist_data['vote'] = is_done(line)
                
                # Cookie
                if 'cookie' in ll:
                    checklist_data['cookie'] = is_done(line)
                
                # Quest
                if 'quest' in ll and 'checklist' not in ll:
                    checklist_data['quest'] = is_done(line)
                
                # Lootbox
                if 'lootbox' in ll:
                    checklist_data['lootboxes'] = is_done(line)
                
                # Weapon crate
                if 'weapon' in ll or ('crate' in ll and 'checklist' not in ll):
                    checklist_data['crates'] = is_done(line)
                
                # Checklist rewards
                if 'checklist reward' in ll or ('reward' in ll and 'checklist' in ll):
                    checklist_data['rewards'] = is_done(line)
            
            # Parse timer từ toàn bộ text
            timer_match = re.search(r'[Rr]esets?\s+in\s+([\dhHmMsS\s]+)', full_text)
            if timer_match:
                checklist_data['timer'] = timer_match.group(1).strip()
            
            # Debug log để dễ troubleshoot
            add_log(f"[DEBUG] Checklist raw: {full_text[:300]}")
            add_log(f"[DEBUG] Checklist parsed: {checklist_data}")
            break
        
        return jsonify({"success": True, "checklist": checklist_data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ===== Quick Actions — Gửi lệnh trực tiếp qua bot =====

@app.route("/api/cmd/use_specific", methods=["POST"])
def cmd_use_specific():
    """Use specific gem IDs selected by user"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    data = request.json
    gem_ids = data.get('gem_ids', [])
    if not gem_ids:
        return jsonify({"success": False, "error": "Chưa chọn gem nào"}), 400
    try:
        channel = bot_client_ref.channel
        ids_str = ' '.join(str(g) for g in gem_ids)
        prefix = getattr(bot_client_ref, 'prefix', 'owo')
        cmd = f"{prefix}use {ids_str}" if getattr(bot_client_ref, 'abbreviate_commands', True) else f"{prefix} use {ids_str}"
        def send_cmd():
            bot_instance_ref.sendMessage(channel, cmd)
            add_log(f"[INFO] Quick Action: {cmd}")
        threading.Thread(target=send_cmd, daemon=True).start()
        return jsonify({"success": True, "message": f"Đã gửi: {cmd}"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/cmd/use_gems", methods=["POST"])
def cmd_use_gems():
    """Trigger use gems ngay lập tức"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    try:
        if gems_ref:
            threading.Thread(target=gems_ref.useGems, daemon=True).start()
            add_log("[INFO] Quick Action: Đang sử dụng gems...")
            return jsonify({"success": True, "message": "Đang sử dụng gems..."})
        return jsonify({"success": False, "error": "Gems module chưa sẵn sàng"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/cmd/lootbox", methods=["POST"])
def cmd_lootbox():
    """Mở tất cả lootbox ngay lập tức"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    try:
        channel = bot_client_ref.channel
        def send_cmd():
            import time
            prefix = getattr(bot_client_ref, 'prefix', 'owo')
            cmd = f"{prefix}lb all" if getattr(bot_client_ref, 'abbreviate_commands', True) else f"{prefix} lootbox all"
            bot_instance_ref.sendMessage(channel, cmd)
            add_log(f"[INFO] Quick Action: {cmd}")
        threading.Thread(target=send_cmd, daemon=True).start()
        return jsonify({"success": True, "message": "Đang mở lootbox..."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/cmd/crate", methods=["POST"])
def cmd_crate():
    """Mở tất cả weapon crates ngay lập tức"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    try:
        channel = bot_client_ref.channel
        def send_cmd():
            import time
            prefix = getattr(bot_client_ref, 'prefix', 'owo')
            cmd = f"{prefix}wc all" if getattr(bot_client_ref, 'abbreviate_commands', True) else f"{prefix} crate all"
            bot_instance_ref.sendMessage(channel, cmd)
            add_log(f"[INFO] Quick Action: {cmd}")
        threading.Thread(target=send_cmd, daemon=True).start()
        return jsonify({"success": True, "message": "Đang mở weapon crates..."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/cmd/inventory", methods=["POST"])
def cmd_inventory():
    """Check inventory và trả về danh sách gems"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    try:
        import time
        import re
        channel = bot_client_ref.channel
        prefix = getattr(bot_client_ref, 'prefix', 'owo')
        inv_cmd = f"{prefix}inv" if getattr(bot_client_ref, 'abbreviate_commands', True) else f"{prefix} inventory"
        bot_instance_ref.sendMessage(channel, inv_cmd)
        add_log(f"[INFO] Quick Action: {inv_cmd}")
        
        time.sleep(2.5) # Chờ bot OwO phản hồi
        
        msgs = bot_instance_ref.getMessages(channel, num=10).json()
        inv_content = None
        for msg in msgs:
            if msg.get('author', {}).get('id') == bot_client_ref.OwOID and 'Inventory' in msg.get('content', ''):
                inv_content = msg['content']
                break
                
        if not inv_content:
            return jsonify({"success": False, "error": "Không tìm thấy phản hồi Inventory"}), 404
        
        # OwO dùng Unicode superscript cho số lượng: ⁰¹²³⁴⁵⁶⁷⁸⁹
        superscript_map = {'⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9'}
        
        def parse_superscript(s):
            """Chuyển chuỗi superscript thành số nguyên"""
            if not s:
                return 1
            num_str = ''.join(superscript_map.get(c, '') for c in s)
            return int(num_str) if num_str else 1
        
        # Pattern: `ITEM_ID` rồi emoji content rồi superscript digits
        # VD: `051`<:cgem1:492572122120585240>¹⁰⁶
        entries = re.findall(r'`(\d{2,3})`(?:<[^>]+>|[^\s`⁰¹²³⁴⁵⁶⁷⁸⁹])*([⁰¹²³⁴⁵⁶⁷⁸⁹]+)?', inv_content)
        
        # Build inventory với số lượng đúng
        inv = []
        for item_id, sup_qty in entries:
            qty = parse_superscript(sup_qty)
            inv.extend([item_id] * qty)
        
        add_log(f"[DEBUG] Parsed {len(entries)} items, total {len(inv)} pieces. Sample: {entries[:5]}")
            
        if not inv:
            return jsonify({"success": False, "error": "Inventory trống"}), 404
            
        # Phân loại gems
        gem_counts = {
            "hunting": {"051": 0, "052": 0, "053": 0, "054": 0, "055": 0, "056": 0, "057": 0},
            "empowered": {"065": 0, "066": 0, "067": 0, "068": 0, "069": 0, "070": 0, "071": 0},
            "lucky": {"072": 0, "073": 0, "074": 0, "075": 0, "076": 0, "077": 0, "078": 0},
            "other": []
        }
        
        for item_id in inv:
            val = int(item_id)
            if 50 < val < 58:
                gem_counts["hunting"][item_id] += 1
            elif 64 < val < 72:
                gem_counts["empowered"][item_id] += 1
            elif 71 < val < 79:
                gem_counts["lucky"][item_id] += 1
            else:
                gem_counts["other"].append(item_id)
                
        return jsonify({
            "success": True, 
            "message": "Đã lấy Inventory thành công!",
            "gems": gem_counts,
            "raw": inv
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/cmd/daily", methods=["POST"])
def cmd_daily():
    """Claim daily ngay lập tức"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    try:
        channel = bot_client_ref.channel
        def send_cmd():
            prefix = getattr(bot_client_ref, 'prefix', 'owo')
            daily_cmd = f"{prefix}daily" if getattr(bot_client_ref, 'abbreviate_commands', True) else f"{prefix} daily"
            bot_instance_ref.sendMessage(channel, daily_cmd)
            add_log(f"[INFO] Quick Action: {daily_cmd}")
        threading.Thread(target=send_cmd, daemon=True).start()
        return jsonify({"success": True, "message": "Đã gửi owo daily!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/cmd/sell", methods=["POST"])
def cmd_sell():
    """Sell all animals ngay lập tức"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    try:
        channel = bot_client_ref.channel
        def send_cmd():
            prefix = getattr(bot_client_ref, 'prefix', 'owo')
            sell_cmd = f"{prefix}sell all" if getattr(bot_client_ref, 'abbreviate_commands', True) else f"{prefix} sell all"
            bot_instance_ref.sendMessage(channel, sell_cmd)
            add_log(f"[INFO] Quick Action: {sell_cmd}")
        threading.Thread(target=send_cmd, daemon=True).start()
        return jsonify({"success": True, "message": "Đã gửi owo sell all!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/cmd/huntbot", methods=["POST"])
def cmd_huntbot():
    """Gửi lệnh ohb 24h ngay lập tức"""
    if not bot_instance_ref or not bot_client_ref:
        return jsonify({"success": False, "error": "Bot chưa sẵn sàng"}), 503
    try:
        channel = bot_client_ref.channel
        def send_cmd():
            huntbot_cmd = f"ohb 24h"
            bot_instance_ref.sendMessage(channel, huntbot_cmd)
            add_log(f"[INFO] Quick Action: {huntbot_cmd}")
        threading.Thread(target=send_cmd, daemon=True).start()
        return jsonify({"success": True, "message": "Đã thả HuntBot (24h)!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/reset_stats", methods=["POST"])
def reset_stats():
    global bot_client_ref
    try:
        import os
        import json
        
        # Reset current session stats
        if bot_client_ref:
            bot_client_ref.totalhunt = 0
            bot_client_ref.totalbattle = 0
            bot_client_ref.totalpray = 0
            bot_client_ref.totaltext = 0
            bot_client_ref.totalcmd = 0
            # Reset human mode tracking
            bot_client_ref._hm_day = ''
            bot_client_ref._hm_start_battle = 0

        # Reset saved stats
        stats_path = os.path.join(os.getcwd(), 'stats.json')
        with open(stats_path, 'w', encoding='utf-8') as f:
            json.dump({
                "totalcmd": 0, "totaltext": 0, "totalhunt": 0, "totalbattle": 0, "totalpray": 0
            }, f)
        return jsonify({"success": True, "message": "Đã reset toàn bộ số đếm!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

def run_server(port=5000):
    from werkzeug.serving import make_server
    import socket
    # Tạo server với SO_REUSEADDR để port được giải phóng ngay khi process cũ chết
    server = make_server('0.0.0.0', port, app, threaded=True)
    server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.serve_forever()

def start_web_server():
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    return server_thread
