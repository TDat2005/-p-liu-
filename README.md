# 🐾 Discord OwO Selfbot & Web Dashboard (Pro Edition)

Một Selfbot tối tân tự động cày Cowoncy cho game OwO trên Discord. Tích hợp bảng điều khiển Web Dashboard trực quan, trí tuệ nhân tạo (AI), hệ thống thông báo Telegram, và cơ chế claim tự động thông minh giúp bạn treo máy rảnh tay mà cực kỳ an toàn.

---

## 🌟 Tính Năng Nổi Bật

- **🌐 Web Dashboard Hiện Đại:** Theo dõi số liệu (Hunt, Battle, Pray...), thay đổi cài đặt, và gửi lệnh thủ công trực tiếp từ giao diện Web một cách trực quan.
- **🤖 Tự Động Hoá Hoàn Toàn:** Tự động gửi lệnh Hunt, Battle, Pray, mở Crate/Lootbox, mua/bán thú. Cơ chế sleep/delay ngẫu nhiên chống ban hiệu quả.
- **🧠 Trí Tuệ Nhân Tạo (AI Auto-Reply):** Tích hợp AI (Gemini 2.0 Flash / Pollinations AI) để tự động nhận diện và phản hồi khi có người dùng khác hoặc bot nhắn tin/tag bạn, giúp tài khoản trông giống người thật 100%.
- **📱 Hệ Thống Thông Báo Telegram:** Tự động gửi tin nhắn báo động về Telegram cá nhân của bạn khi:
  - Bị dính Captcha (cần giải khẩn cấp).
  - Có người nhắn tin (kèm câu trả lời của AI).
  - Báo cáo nhiệm vụ hàng ngày (Quest Log), tiến độ Weekly, Checklist...
- **🗓️ Thông Minh với Checklist / Weekly / Quest / Vote:**
  - **OCL (Daily):** Tự động check và đếm tiến độ. Khi hoàn thành toàn bộ sẽ tự động bấm Claim và dừng check cho đến 14:00 ngày hôm sau.
  - **Weekly:** Tính toán mã tuần (reset vào 14:00 chiều Thứ Hai). Tự check tiến độ sau khi Vote, tự claim khi đạt 100%.
  - **Quest:** Tự động gửi nội dung Quest Log về Telegram siêu đẹp, giúp bạn dễ theo dõi.
  - **Vote:** Tự động hẹn giờ nhắc nhở Vote mỗi 12 tiếng.
- **👹 Tự Động Quản Lý Vé Boss:** Thu thập số lượng vé Boss (Boss Tickets) chính xác thông qua dữ liệu thật từ OwO (Components V2), không bao giờ dùng lố vé hay lỗi.
- **💎 Gems Mode thông minh:** Tự động sử dụng ngọc (Gems) dựa trên cài đặt.
- **🧩 Auto Solve Captcha (Tùy chọn):** Hỗ trợ cấu hình Yes-Captcha/2Captcha. Hoặc bạn có thể tự giải qua cảnh báo Telegram.

---

## 🚀 Hướng Dẫn Cài Đặt (Windows / PC)

1. Cài đặt [Python](https://www.python.org/downloads/) (ưu tiên bản 3.9 trở lên).
2. Tải mã nguồn của dự án (Clone hoặc Download ZIP) và giải nén.
3. Mở Command Prompt (cmd) hoặc PowerShell tại thư mục dự án, chạy lệnh:
   ```bash
   pip install -r requirements.txt
   ```
4. Chạy file `run.bat` (hoặc mở Terminal gõ `python main.py`).
5. Sau khi thấy bảng Console báo Web Server đang chạy, mở trình duyệt (Chrome/Edge/Cốc Cốc) và truy cập:
   👉 **http://localhost:5000**
6. Tại giao diện Web Dashboard, vào tab **Cài Đặt** để:
   - Dán `Discord Token` (của tài khoản bạn) và `Channel ID` (kênh bạn muốn farm).
   - Dán `Gemini API Key` (Lấy từ Google AI Studio) để kích hoạt AI Auto-Reply.
   - Dán `Telegram Bot Token` và `Chat ID` (Lấy từ @BotFather và @userinfobot) để nhận thông báo từ xa.
7. Nhấn **Lưu cấu hình** và khởi động lại bot.

---

## 📱 Hướng Dẫn Cài Đặt (Android / Termux)

1. Tải và cài đặt ứng dụng **Termux** (Nên tải từ F-Droid, không dùng bản trên CH Play).
2. Chạy lần lượt các lệnh sau trong Termux:
   ```bash
   pkg update -y && pkg upgrade -y
   pkg install python git -y
   git clone https://github.com/ahihiyou20/discord-selfbot-owo-bot.git
   cd discord-selfbot-owo-bot
   pip install -r requirements.txt
   python main.py
   ```
3. Sau khi bot chạy thành công, hãy vuốt màn hình về Home (để ứng dụng Termux chạy ngầm).
4. Mở Google Chrome trên điện thoại, truy cập: 👉 **http://localhost:5000**
5. Setup Token, ID, Gemini Key, Telegram Bot tại giao diện web như trên PC và bắt đầu cày!

---

## 💡 Giải Thích Cơ Chế Mới (Components V2)

OwO Bot đã nâng cấp giao diện tin nhắn lên dạng Components V2 (nút bấm ẩn trong code). Bản Bot này đã được viết lại hoàn toàn logic lõi để đọc và tương tác trực tiếp với hệ thống mới này:
- Không còn lỗi click nút hụt.
- Không còn spam lệnh `ocl` vô tội vạ.
- Đếm chính xác số dấu `✅` cho Daily/Weekly để bấm Claim.

---

## ⚠️ Lưu Ý Quan Trọng
- **Sử dụng Selfbot vi phạm Điều khoản dịch vụ của Discord (ToS)** cũng như luật của bot OwO. Dù bot có chức năng AI và Sleep chống ban rất tốt, nhưng hãy sử dụng cẩn thận và **tự chịu rủi ro** nếu tài khoản bị khóa (ban).
- Khuyến cáo nên bắt đầu farm trên tài khoản đã có sẵn một đội thú (battle team) cơ bản để tối ưu hiệu suất.
- Tuyệt đối KHÔNG chia sẻ file `settings.json` của bạn cho người khác vì nó chứa Token Discord và Token API cá nhân.

---

## 🤝 Đóng Góp & Hỗ Trợ
Dự án được duy trì và nâng cấp liên tục để theo kịp các đợt update của OwO Bot. Nếu bạn tìm thấy lỗi, xin vui lòng tạo [Issues](https://github.com/ahihiyou20/discord-selfbot-owo-bot/issues). Cảm ơn bạn!
