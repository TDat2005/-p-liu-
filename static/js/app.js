const API = window.location.origin + '/api';
let lastLogCount = 0;
let isFirstLoad = true;

// ===== Toast System =====
function toast(msg, type = 'info', duration = 3000) {
    const container = document.getElementById('toast-container');
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => {
        el.classList.add('out');
        setTimeout(() => el.remove(), 300);
    }, duration);
}
// ===== Menu & Tab Navigation =====
const sideMenu = document.getElementById('side-menu');
const sideMenuOverlay = document.getElementById('side-menu-overlay');
const btnMenu = document.getElementById('btn-menu');
const btnCloseMenu = document.getElementById('btn-close-menu');

function openMenu() {
    if(!sideMenu) return;
    sideMenu.classList.remove('hidden');
    sideMenuOverlay.classList.remove('hidden');
    setTimeout(() => sideMenu.classList.add('open'), 10);
}

function closeMenu() {
    if(!sideMenu) return;
    sideMenu.classList.remove('open');
    setTimeout(() => {
        sideMenu.classList.add('hidden');
        sideMenuOverlay.classList.add('hidden');
    }, 300);
}

if (btnMenu) btnMenu.addEventListener('click', openMenu);
if (btnCloseMenu) btnCloseMenu.addEventListener('click', closeMenu);
if (sideMenuOverlay) sideMenuOverlay.addEventListener('click', closeMenu);

document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(`panel-${btn.dataset.tab}`).classList.add('active');
        closeMenu(); // Auto close menu on mobile when a tab is selected
    });
});

// ===== Animated Counter =====
function animateValue(el, target) {
    const current = parseInt(el.textContent) || 0;
    if (current === target) return;
    const diff = target - current;
    const steps = Math.min(Math.abs(diff), 20);
    const increment = diff / steps;
    let step = 0;
    const timer = setInterval(() => {
        step++;
        el.textContent = Math.round(current + increment * step);
        if (step >= steps) {
            el.textContent = target;
            clearInterval(timer);
        }
    }, 30);
}

// ===== Fetch Status =====
async function fetchStatus() {
    try {
        const res = await fetch(`${API}/status`);
        if (!res.ok) return;
        const d = await res.json();

        animateValue(document.getElementById('val-hunt'), d.totalhunt || 0);
        animateValue(document.getElementById('val-battle'), d.totalbattle || 0);
        animateValue(document.getElementById('val-pray'), d.totalpray || 0);
        animateValue(document.getElementById('val-texts'), d.totaltext || 0);
        animateValue(document.getElementById('val-totalcmd'), d.totalcmd || 0);
        const channelDisplay = d.channel_name || d.channel || '—';
        document.getElementById('val-channel').textContent = channelDisplay;

        const dot = document.getElementById('status-indicator');
        const powerBtn = document.getElementById('btn-toggle-power');
        const statusText = document.getElementById('bot-status-text');

        if (d.is_stopped) {
            dot.classList.add('stopped');
            powerBtn.classList.add('active');
            statusText.textContent = `Tạm dừng — ${channelDisplay}`;
            checkCaptcha();
        } else {
            dot.classList.remove('stopped');
            powerBtn.classList.remove('active');
            statusText.textContent = `Đang hoạt động — ${channelDisplay}`;
            document.getElementById('captcha-modal').classList.add('hidden');
            stopAlarm();
        }

        if (isFirstLoad && d.settings) {
            loadSettings(d.settings);
            isFirstLoad = false;
        }
    } catch (e) {}
}

function loadSettings(s) {
    // Toggles
    document.getElementById('toggle-gm').checked = s.gm === true || s.gm === 'YES';
    document.getElementById('toggle-sm').checked = s.sm === true || s.sm === 'YES';
    document.getElementById('toggle-pm').checked = s.pm === true || s.pm === 'YES';
    document.getElementById('toggle-daily').checked = s.daily === true;
    document.getElementById('toggle-auto-checklist').checked = s.auto_checklist === true;
    document.getElementById('toggle-boss').checked = s.boss_farm?.enable === true;
    document.getElementById('toggle-boss-only-x2').checked = s.boss_farm?.only_x2 === true;
    document.getElementById('toggle-solve').checked = s.solve?.enable === true;
    document.getElementById('toggle-change').checked = s.change === true;
    document.getElementById('toggle-auto-phrase').checked = s.auto_phrase === true;
    document.getElementById('toggle-auto-huntbot').checked = s.auto_huntbot?.enable === true;
    document.getElementById('toggle-abbreviate-commands').checked = s.abbreviate_commands !== false;

    const em = s.em || {};
    document.getElementById('toggle-send-owo').checked = em.owo === true;

    const enableDelay = s.enable_delay_between_cmds !== false;
    document.getElementById('toggle-delay-between-cmds').checked = enableDelay;
    document.getElementById('input-delay-between-min').disabled = !enableDelay;
    document.getElementById('input-delay-between-max').disabled = !enableDelay;

    const tgBot = s.telegram_bot || { enable: false, bot_token: '', chat_id: '' };
    document.getElementById('toggle-telegram-bot').checked = tgBot.enable === true;
    document.getElementById('input-tg-bot-token').value = tgBot.bot_token || '';
    document.getElementById('input-tg-chat-id').value = tgBot.chat_id || '';

    const ntfy = s.ntfy || { enable: false, topic: 'owo-captcha-alert' };
    document.getElementById('toggle-ntfy').checked = ntfy.enable === true;
    document.getElementById('input-ntfy-topic').value = ntfy.topic || '';

    // Auto Accept Battle & Auto Respond AI
    document.getElementById('toggle-auto-battle').checked = s.auto_accept_battle === true;
    const autoResp = s.auto_respond || {};
    document.getElementById('toggle-auto-respond').checked = autoResp.enable === true;


    // Inputs
    document.getElementById('input-token').value = s.token || '';
    document.getElementById('input-channel').value = s.channel || '';
    document.getElementById('input-prefix').value = s.prefix || 'owo';
    document.getElementById('input-pray-target').value = s.pray_target || '';
    document.getElementById('input-rep-target').value = s.rep_target || '';
    document.getElementById('input-change-channels').value = (s.change_channels || []).join('\n');
    document.getElementById('input-boss-channels').value = (s.boss_farm?.channels || []).join('\n');
    document.getElementById('input-huntbot-reminder').value = s.auto_huntbot?.reminder_channel || '';
    document.getElementById('input-capsolver-key').value = s.solve?.capsolver_api_key || '';
    
    document.getElementById('input-stop-at-count').value = s.stop_at_count || '';
    const hm = s.human_mode || { enable: false, unlimited_spam_during_day: false, daily_battles_target: 3000, night_sleep_start: 23, night_sleep_hours: 4 };
    document.getElementById('toggle-hm-enable').checked = hm.enable === true;
    document.getElementById('toggle-hm-unlimited').checked = hm.unlimited_spam_during_day === true;
    document.getElementById('input-hm-target').value = hm.daily_battles_target || 3000;
    document.getElementById('input-hm-sleep-start').value = hm.night_sleep_start || 23;
    document.getElementById('input-hm-sleep-hours').value = hm.night_sleep_hours || 4;

    if (s.sleep_range) {
        document.getElementById('input-sleep-min').value = s.sleep_range[0] || 180;
        document.getElementById('input-sleep-max').value = s.sleep_range[1] || 240;
    }

    // Custom Phrases
    const defaultPhrases = ["owo", "uwu", "lmao", "lol", "bruh", "damn", "gg", "nice", "xdd", "wtf", "no way"];
    document.getElementById('input-custom-phrases').value = (s.custom_phrases || defaultPhrases).join('\n');


    // Delay Settings
    const delayFields = [
        ['delay_hunt_battle', 'input-delay-hunt-battle-min', 'input-delay-hunt-battle-max', [12, 15]],
        ['delay_between_cmds', 'input-delay-between-min', 'input-delay-between-max', [1, 2]],
        ['delay_pray', 'input-delay-pray-min', 'input-delay-pray-max', [300, 600]],
        ['delay_phrase', 'input-delay-phrase-min', 'input-delay-phrase-max', [180, 300]],
        ['delay_change_channel', 'input-delay-change-min', 'input-delay-change-max', [600, 1500]],
    ];
    delayFields.forEach(([key, minId, maxId, defaults]) => {
        const val = s[key] || defaults;
        document.getElementById(minId).value = val[0];
        document.getElementById(maxId).value = val[1];
    });
}

// ===== Fetch Logs =====
async function fetchLogs() {
    try {
        const res = await fetch(`${API}/logs`);
        if (!res.ok) return;
        const d = await res.json();
        if (d.logs.length > lastLogCount || d.logs.length >= 200) {
            const t = document.getElementById('terminal-output');
            t.innerHTML = '';
            d.logs.forEach(log => {
                const p = document.createElement('p');
                p.textContent = log;
                if (log.includes('[ERROR]') || log.includes('BANNED') || log.includes('[ALARM]'))
                    p.className = 'log-error';
                else if (log.includes('CAPTCHA') || log.includes('[WARNING]'))
                    p.className = 'log-warn';
                else if (log.includes('[INFO]'))
                    p.className = 'log-info';
                t.appendChild(p);
            });
            t.scrollTop = t.scrollHeight;
            lastLogCount = d.logs.length;
        }
    } catch (e) {}
}
// ===== Browser Alarm System (Mobile) =====
let alarmInterval = null;
let alarmAudioCtx = null;

function playAlarmSound() {
    // Tạo tiếng còi báo động bằng Web Audio API — kêu to, không cần file
    try {
        alarmAudioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = alarmAudioCtx.createOscillator();
        const gain = alarmAudioCtx.createGain();
        osc.connect(gain);
        gain.connect(alarmAudioCtx.destination);
        gain.gain.value = 0.8;
        osc.type = 'sawtooth'; // Âm thanh chói tai như còi báo động
        // Sweep tần số lên xuống giống còi hú
        osc.frequency.setValueAtTime(800, alarmAudioCtx.currentTime);
        osc.frequency.linearRampToValueAtTime(1600, alarmAudioCtx.currentTime + 0.5);
        osc.frequency.linearRampToValueAtTime(800, alarmAudioCtx.currentTime + 1);
        osc.start();
        osc.stop(alarmAudioCtx.currentTime + 1);
    } catch (e) {}
}

function vibratePhone() {
    // Rung điện thoại — pattern: rung 500ms, nghỉ 200ms, rung 500ms
    if (navigator.vibrate) {
        navigator.vibrate([500, 200, 500, 200, 500]);
    }
}

function startAlarm() {
    if (alarmInterval) return; // Đã đang kêu rồi
    playAlarmSound();
    vibratePhone();
    // Lặp lại mỗi 2 giây cho đến khi tắt
    alarmInterval = setInterval(() => {
        playAlarmSound();
        vibratePhone();
    }, 2000);
}

function stopAlarm() {
    if (alarmInterval) {
        clearInterval(alarmInterval);
        alarmInterval = null;
    }
    if (alarmAudioCtx) {
        alarmAudioCtx.close().catch(() => {});
        alarmAudioCtx = null;
    }
    if (navigator.vibrate) navigator.vibrate(0); // Dừng rung
}

// Test Alarm button
document.getElementById('btn-test-alarm').addEventListener('click', () => {
    toast('🔔 Đang test alarm 3 giây...', 'info');
    playAlarmSound();
    vibratePhone();
    // Kêu 3 giây rồi tự tắt
    const testInterval = setInterval(() => { playAlarmSound(); vibratePhone(); }, 2000);
    setTimeout(() => { clearInterval(testInterval); stopAlarm(); }, 3000);
});

// Reset Stats button
document.getElementById('btn-reset-stats').addEventListener('click', async () => {
    if (!confirm('Bạn có chắc chắn muốn xóa toàn bộ số đếm (Hunt, Battle...) về 0?')) return;
    try {
        const res = await fetch(`${API}/reset_stats`, { method: 'POST' });
        const d = await res.json();
        toast(d.message || d.error, d.success ? 'success' : 'error');
        if (d.success) fetchStatus();
    } catch (e) {
        toast('Lỗi kết nối', 'error');
    }
});

function checkCaptcha() {
    const text = document.getElementById('terminal-output').innerText;
    if (text.includes('CAPTCHA') && !text.includes('Captcha Solved')) {
        document.getElementById('captcha-modal').classList.remove('hidden');
        startAlarm(); // Kêu + rung liên tục
    }
}

// ===== OwO Checklist =====
document.getElementById('btn-refresh-checklist').addEventListener('click', async () => {
    const btn = document.getElementById('btn-refresh-checklist');
    btn.disabled = true;
    btn.textContent = '⏳ Đang tải...';
    try {
        const res = await fetch(`${API}/cmd/checklist`, { method: 'POST' });
        const d = await res.json();
        if (d.success && d.checklist) {
            const cl = d.checklist;
            const items = [
                { key: 'daily', label: 'Daily' },
                { key: 'vote', label: 'Vote' },
                { key: 'cookie', label: 'Cookie' },
                { key: 'quest', label: 'Quest' },
                { key: 'lootboxes', label: 'Lootboxes' },
                { key: 'crates', label: 'Weapon Crates' },
                { key: 'rewards', label: 'Checklist Rewards' },
            ];
            const listEl = document.getElementById('checklist-list');
            listEl.innerHTML = '';
            items.forEach(item => {
                const done = cl[item.key];
                const div = document.createElement('div');
                div.className = `checklist-item ${done ? 'done' : 'pending'}`;
                div.innerHTML = `<span class="cl-icon">${done ? '✅' : '⬜'}</span><span class="cl-text">${item.label}</span>`;
                listEl.appendChild(div);
            });
            const timerEl = document.getElementById('checklist-timer');
            if (cl.timer) {
                timerEl.textContent = `⏱️ Reset trong: ${cl.timer}`;
            } else {
                timerEl.textContent = `✅ Đã cập nhật lúc ${new Date().toLocaleTimeString('vi-VN')}`;
            }
            toast('Checklist đã cập nhật!', 'success');
        } else {
            toast(d.error || 'Không đọc được checklist', 'error');
        }
    } catch (e) { toast('Lỗi kết nối', 'error'); }
    btn.disabled = false;
    btn.textContent = '🔄 Refresh';
});

// ===== Settings Update Helper =====
async function saveSetting(key, value) {
    try {
        const res = await fetch(`${API}/settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ [key]: value })
        });
        if (res.ok) return true;
    } catch (e) {}
    return false;
}

// ===== Toggle Event Listeners =====
const simpleToggles = [
    ['toggle-gm', 'gm', 'Gems Mode'],
    ['toggle-sm', 'sm', 'Sleep Mode'],
    ['toggle-pm', 'pm', 'Pray Mode'],
    ['toggle-daily', 'daily', 'Daily Mode'],
    ['toggle-auto-checklist', 'auto_checklist', 'Auto Checklist'],
    ['toggle-change', 'change', 'Change Channel'],
    ['toggle-auto-phrase', 'auto_phrase', 'Auto Phrase'],
    ['toggle-delay-between-cmds', 'enable_delay_between_cmds', 'Delay Hunt/Battle'],
    ['toggle-auto-battle', 'auto_accept_battle', 'Auto Accept Battle'],
    ['toggle-abbreviate-commands', 'abbreviate_commands', 'Viết Tắt Lệnh']
];
simpleToggles.forEach(([id, key, label]) => {
    document.getElementById(id).addEventListener('change', async (e) => {
        if (await saveSetting(key, e.target.checked)) {
            toast(`${label}: ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
            if (id === 'toggle-delay-between-cmds') {
                const isChecked = e.target.checked;
                document.getElementById('input-delay-between-min').disabled = !isChecked;
                document.getElementById('input-delay-between-max').disabled = !isChecked;
            }
        }
        else toast(`Lỗi khi cập nhật ${label}`, 'error');
    });
});

// Nested toggles (sell.enable, solve.enable, em.text, em.owo)

document.getElementById('toggle-solve').addEventListener('change', async (e) => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const solve = d.settings.solve || {};
    solve.enable = e.target.checked;
    if (await saveSetting('solve', solve)) toast(`Solve Captcha: ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
});

document.getElementById('toggle-boss').addEventListener('change', async (e) => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const boss = d.settings.boss_farm || {};
    boss.enable = e.target.checked;
    if (await saveSetting('boss_farm', boss)) toast(`Boss Farm: ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
});

document.getElementById('toggle-boss-only-x2').addEventListener('change', async (e) => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const boss = d.settings.boss_farm || {};
    boss.only_x2 = e.target.checked;
    if (await saveSetting('boss_farm', boss)) toast(`Chỉ đánh Boss x2: ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
});

document.getElementById('btn-save-boss-channels').addEventListener('click', async () => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const boss = d.settings.boss_farm || {};
    const val = document.getElementById('input-boss-channels').value;
    boss.channels = val.split('\n').map(s => s.trim()).filter(s => s.length > 0);
    if (await saveSetting('boss_farm', boss)) toast(`Đã lưu ${boss.channels.length} kênh đánh Boss!`, 'success');
    else toast('Lỗi khi lưu', 'error');
});

document.getElementById('toggle-auto-huntbot').addEventListener('change', async (e) => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const ahb = d.settings.auto_huntbot || {};
    ahb.enable = e.target.checked;
    if (await saveSetting('auto_huntbot', ahb)) toast(`Auto HuntBot: ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
});

document.getElementById('btn-save-huntbot-reminder').addEventListener('click', async () => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const ahb = d.settings.auto_huntbot || {};
    ahb.reminder_channel = document.getElementById('input-huntbot-reminder').value.trim();
    if (await saveSetting('auto_huntbot', ahb)) toast('Kênh Reminder HuntBot đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});

// Send OwO toggle (nested under em.owo)
document.getElementById('toggle-send-owo').addEventListener('change', async (e) => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const em = d.settings.em || {};
    em.owo = e.target.checked;
    if (await saveSetting('em', em)) toast(`Send "OwO": ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
});

// ===== Telegram Bot Alert =====
document.getElementById('toggle-telegram-bot').addEventListener('change', async (e) => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const tg = d.settings.telegram_bot || {};
    tg.enable = e.target.checked;
    if (await saveSetting('telegram_bot', tg)) toast(`Telegram Bot: ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
});
document.getElementById('btn-toggle-tg-token').addEventListener('click', () => {
    const inp = document.getElementById('input-tg-bot-token');
    inp.type = inp.type === 'password' ? 'text' : 'password';
});
document.getElementById('btn-save-tg-bot-token').addEventListener('click', async () => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const tg = d.settings.telegram_bot || {};
    tg.bot_token = document.getElementById('input-tg-bot-token').value.trim();
    if (await saveSetting('telegram_bot', tg)) toast('Bot Token đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});
document.getElementById('btn-get-chat-id').addEventListener('click', async () => {
    const btn = document.getElementById('btn-get-chat-id');
    btn.disabled = true;
    btn.textContent = '⏳';
    try {
        const res = await fetch(`${API}/get_telegram_chat_id`, { method: 'POST' });
        const d = await res.json();
        if (d.success) {
            document.getElementById('input-tg-chat-id').value = d.chat_id;
            toast(d.message, 'success', 5000);
        } else {
            toast(d.error, 'error', 5000);
        }
    } catch (e) {
        toast('Lỗi kết nối server!', 'error');
    }
    btn.disabled = false;
    btn.textContent = '🔍';
});
document.getElementById('btn-test-telegram-bot').addEventListener('click', async () => {
    const btn = document.getElementById('btn-test-telegram-bot');
    btn.disabled = true;
    btn.textContent = '⏳ Đang gửi...';
    try {
        const res = await fetch(`${API}/test_telegram_bot`, { method: 'POST' });
        const d = await res.json();
        if (d.success) toast(d.message, 'success', 5000);
        else toast(d.error, 'error', 6000);
    } catch (e) {
        toast('Lỗi kết nối server!', 'error');
    }
    btn.disabled = false;
    btn.textContent = '📨 Test Gửi Tin Nhắn';
});

// ===== Auto Respond AI Toggle (nested) =====
document.getElementById('toggle-auto-respond').addEventListener('change', async (e) => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const ar = d.settings.auto_respond || {};
    ar.enable = e.target.checked;
    if (await saveSetting('auto_respond', ar)) toast(`Auto Respond AI: ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
});

// ===== Ntfy Push Alert =====
document.getElementById('toggle-ntfy').addEventListener('change', async (e) => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const ntfy = d.settings.ntfy || {};
    ntfy.enable = e.target.checked;
    if (await saveSetting('ntfy', ntfy)) toast(`Ntfy Alert: ${e.target.checked ? 'BẬT' : 'TẮT'}`, 'success');
});
document.getElementById('btn-save-ntfy-topic').addEventListener('click', async () => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const ntfy = d.settings.ntfy || {};
    ntfy.topic = document.getElementById('input-ntfy-topic').value.trim();
    if (await saveSetting('ntfy', ntfy)) toast('Ntfy Topic đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});
document.getElementById('btn-test-ntfy').addEventListener('click', async () => {
    const btn = document.getElementById('btn-test-ntfy');
    btn.disabled = true;
    btn.textContent = '⏳ Đang gửi...';
    try {
        const res = await fetch(`${API}/test_ntfy`, { method: 'POST' });
        const d = await res.json();
        if (d.success) toast(d.message, 'success', 5000);
        else toast(d.error, 'error', 6000);
    } catch (e) {
        toast('Lỗi kết nối server!', 'error');
    }
    btn.disabled = false;
    btn.textContent = '📢 Test Push Notification';
});


// ===== Token =====
document.getElementById('btn-toggle-token-vis').addEventListener('click', () => {
    const inp = document.getElementById('input-token');
    inp.type = inp.type === 'password' ? 'text' : 'password';
});
document.getElementById('btn-validate-token').addEventListener('click', async () => {
    const token = document.getElementById('input-token').value.trim();
    if (!token) return toast('Vui lòng nhập token', 'error');
    toast('Đang xác thực...', 'info');
    try {
        const res = await fetch(`${API}/validate_token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token })
        });
        const d = await res.json();
        const result = document.getElementById('token-result');
        if (d.valid) {
            document.getElementById('token-avatar').src = d.user.avatar_url || '';
            document.getElementById('token-username').textContent = d.user.username;
            document.getElementById('token-userid').textContent = `ID: ${d.user.id}`;
            result.classList.remove('hidden');
            toast('Token hợp lệ!', 'success');
        } else {
            result.classList.add('hidden');
            toast(d.error || 'Token không hợp lệ', 'error');
        }
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});
document.getElementById('btn-save-token').addEventListener('click', async () => {
    const token = document.getElementById('input-token').value.trim();
    if (!token) return toast('Vui lòng nhập token', 'error');
    try {
        const res = await fetch(`${API}/update_token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token })
        });
        const d = await res.json();
        if (d.success) toast('Token đã lưu! Restart bot để áp dụng.', 'success');
        else toast(d.error, 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});

// ===== Channel =====
document.getElementById('btn-save-channel').addEventListener('click', async () => {
    const ch = document.getElementById('input-channel').value.trim();
    if (!ch) return toast('Vui lòng nhập Channel ID', 'error');
    try {
        const res = await fetch(`${API}/update_channel`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ channel: ch })
        });
        const d = await res.json();
        if (d.success) toast('Channel ID đã cập nhật!', 'success');
        else toast(d.error, 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});

// ===== Custom Phrases Library =====
document.getElementById('btn-save-phrases').addEventListener('click', async () => {
    const val = document.getElementById('input-custom-phrases').value;
    const phrases = val.split('\n').map(s => s.trim()).filter(s => s.length > 0);
    if (phrases.length === 0) return toast('Thư viện không được để trống!', 'error');
    if (await saveSetting('custom_phrases', phrases)) toast('Thư viện Auto Phrase đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});

// ===== Prefix =====
document.getElementById('btn-save-prefix').addEventListener('click', async () => {
    const val = document.getElementById('input-prefix').value.trim();
    if (!val) return toast('Prefix không được để trống!', 'error');
    if (!/^[a-zA-Z]+$/.test(val)) return toast('Prefix chỉ được chứa chữ cái!', 'error');
    if (await saveSetting('prefix', val)) toast('Prefix đã lưu thành công!', 'success');
    else toast('Lỗi khi lưu prefix', 'error');
});

// ===== Pray Target =====
document.getElementById('btn-save-pray').addEventListener('click', async () => {
    const val = document.getElementById('input-pray-target').value.trim();
    if (await saveSetting('pray_target', val)) toast('Pray target đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});

// ===== Rep Target =====
document.getElementById('btn-save-rep').addEventListener('click', async () => {
    const val = document.getElementById('input-rep-target').value.trim();
    if (await saveSetting('rep_target', val)) toast('Rep target đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});

// ===== Stop at Count =====
document.getElementById('btn-save-stop-at-count').addEventListener('click', async () => {
    let val = document.getElementById('input-stop-at-count').value.trim();
    if (val.toLowerCase() === 'false' || val === '') val = false;
    else val = parseInt(val);
    if (await saveSetting('stop_at_count', val)) toast('Dừng tự động đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});

// ===== Human Mode =====
document.getElementById('btn-save-human-mode').addEventListener('click', async () => {
    const hm = {
        enable: document.getElementById('toggle-hm-enable').checked,
        unlimited_spam_during_day: document.getElementById('toggle-hm-unlimited').checked,
        daily_battles_target: parseInt(document.getElementById('input-hm-target').value) || 3000,
        night_sleep_start: parseInt(document.getElementById('input-hm-sleep-start').value) || 23,
        night_sleep_hours: parseInt(document.getElementById('input-hm-sleep-hours').value) || 4
    };
    if (await saveSetting('human_mode', hm)) toast('Human Mode đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});

// ===== Change Channels List =====
document.getElementById('btn-save-change-channels').addEventListener('click', async () => {
    const val = document.getElementById('input-change-channels').value;
    const channels = val.split('\n').map(s => s.trim()).filter(s => s.length > 0);
    if (await saveSetting('change_channels', channels)) toast(`Đã lưu ${channels.length} channel!`, 'success');
    else toast('Lỗi khi lưu', 'error');
});

// ===== Sleep Range =====
document.getElementById('btn-save-sleep').addEventListener('click', async () => {
    const min = parseFloat(document.getElementById('input-sleep-min').value) || 180;
    const max = parseFloat(document.getElementById('input-sleep-max').value) || 240;
    if (min >= max) return toast('Min phải nhỏ hơn Max!', 'error');
    if (await saveSetting('sleep_range', [min, max])) toast('Sleep range đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});


// ===== CapSolver Key =====
document.getElementById('btn-toggle-capsolver-vis').addEventListener('click', () => {
    const inp = document.getElementById('input-capsolver-key');
    inp.type = inp.type === 'password' ? 'text' : 'password';
});
document.getElementById('btn-save-capsolver').addEventListener('click', async () => {
    const res = await fetch(`${API}/status`);
    const d = await res.json();
    const solve = d.settings.solve || {};
    solve.capsolver_api_key = document.getElementById('input-capsolver-key').value.trim();
    if (await saveSetting('solve', solve)) toast('CapSolver key đã lưu!', 'success');
    else toast('Lỗi khi lưu', 'error');
});



// ===== Delay Settings =====
document.getElementById('btn-save-delays').addEventListener('click', async () => {
    const delayFields = [
        ['delay_hunt_battle', 'input-delay-hunt-battle-min', 'input-delay-hunt-battle-max'],
        ['delay_between_cmds', 'input-delay-between-min', 'input-delay-between-max'],
        ['delay_pray', 'input-delay-pray-min', 'input-delay-pray-max'],
        ['delay_phrase', 'input-delay-phrase-min', 'input-delay-phrase-max'],
        ['delay_change_channel', 'input-delay-change-min', 'input-delay-change-max'],
    ];

    const payload = {};
    let hasError = false;
    delayFields.forEach(([key, minId, maxId]) => {
        const min = parseFloat(document.getElementById(minId).value) || 0;
        const max = parseFloat(document.getElementById(maxId).value) || 0;
        if (min > max) {
            toast(`${key}: Min phải ≤ Max!`, 'error');
            hasError = true;
            return;
        }
        if (min < 0) {
            toast(`${key}: Không được âm!`, 'error');
            hasError = true;
            return;
        }
        payload[key] = [min, max];
    });

    if (hasError) return;

    try {
        const res = await fetch(`${API}/settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (res.ok) toast('Đã lưu tất cả delay! Áp dụng ngay.', 'success');
        else toast('Lỗi khi lưu delay', 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});



// ===== Gem ID Selector =====
const gemIdCheckboxes = document.querySelectorAll('.gem-id-cb');
const gemCountBadge = document.getElementById('gem-selected-count');

function updateGemCount() {
    const count = document.querySelectorAll('.gem-id-cb:checked').length;
    gemCountBadge.textContent = `${count} đã chọn`;
}
gemIdCheckboxes.forEach(cb => cb.addEventListener('change', updateGemCount));

document.getElementById('btn-select-all-gems').addEventListener('click', () => {
    gemIdCheckboxes.forEach(cb => cb.checked = true);
    updateGemCount();
});
document.getElementById('btn-clear-gems').addEventListener('click', () => {
    gemIdCheckboxes.forEach(cb => cb.checked = false);
    updateGemCount();
});
document.getElementById('btn-use-selected-gems').addEventListener('click', async () => {
    const selected = [];
    document.querySelectorAll('.gem-id-cb:checked').forEach(cb => {
        selected.push(cb.closest('.gem-id-card').dataset.gemid);
    });
    if (selected.length === 0) return toast('Chưa chọn gem nào!', 'error');
    try {
        const res = await fetch(`${API}/cmd/use_specific`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ gem_ids: selected })
        });
        const d = await res.json();
        toast(d.message || d.error, d.success ? 'success' : 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});

// ===== Quick Actions (send commands live) =====
document.getElementById('btn-use-gems').addEventListener('click', async () => {
    try {
        const res = await fetch(`${API}/cmd/use_gems`, { method: 'POST' });
        const d = await res.json();
        toast(d.message || d.error, d.success ? 'success' : 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});
document.getElementById('btn-open-lootbox').addEventListener('click', async () => {
    try {
        const res = await fetch(`${API}/cmd/lootbox`, { method: 'POST' });
        const d = await res.json();
        toast(d.message || d.error, d.success ? 'success' : 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});
document.getElementById('btn-open-crate').addEventListener('click', async () => {
    try {
        const res = await fetch(`${API}/cmd/crate`, { method: 'POST' });
        const d = await res.json();
        toast(d.message || d.error, d.success ? 'success' : 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});
document.getElementById('btn-sell-all').addEventListener('click', async () => {
    try {
        const res = await fetch(`${API}/cmd/sell`, { method: 'POST' });
        const d = await res.json();
        toast(d.message || d.error, d.success ? 'success' : 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});
document.getElementById('btn-huntbot')?.addEventListener('click', async () => {
    try {
        const res = await fetch(`${API}/cmd/huntbot`, { method: 'POST' });
        const d = await res.json();
        toast(d.message || d.error, d.success ? 'success' : 'error');
    } catch (e) { toast('Lỗi kết nối', 'error'); }
});
document.getElementById('btn-check-inv').addEventListener('click', async () => {
    toast('Đang tải dữ liệu từ Discord...', 'info');
    try {
        const res = await fetch(`${API}/cmd/inventory`, { method: 'POST' });
        const d = await res.json();
        if (d.success) {
            const counts = {};
            d.raw.forEach(id => { counts[id] = (counts[id] || 0) + 1; });
            
            document.querySelectorAll('.gem-id-card').forEach(card => {
                const id = card.getAttribute('data-gemid');
                let badge = card.querySelector('.gem-badge');
                if (counts[id] > 0) {
                    if (!badge) {
                        badge = document.createElement('span');
                        badge.className = 'gem-badge';
                        card.querySelector('.gem-id-inner').appendChild(badge);
                    }
                    badge.innerText = 'x' + counts[id];
                } else {
                    if (badge) badge.remove();
                }
            });
            toast('Đã cập nhật số lượng ngọc!', 'success');
        } else {
            toast(d.error, 'error');
        }
    } catch (e) {
        toast('Lỗi kết nối', 'error');
    }
});

// ===== Power / Restart =====
document.getElementById('btn-toggle-power').addEventListener('click', async () => {
    try {
        await fetch(`${API}/toggle_stop`, { method: 'POST' });
        fetchStatus();
    } catch (e) {}
});
document.getElementById('btn-restart').addEventListener('click', async () => {
    if (!confirm('Khởi động lại bot?')) return;
    try {
        await fetch(`${API}/restart`, { method: 'POST' });
        toast('Bot đang khởi động lại...', 'info', 5000);
        
        // Hiển thị overlay reconnecting
        const overlay = document.createElement('div');
        overlay.id = 'reconnect-overlay';
        overlay.innerHTML = `
            <div style="position:fixed;inset:0;background:rgba(0,0,0,0.85);z-index:9999;display:flex;flex-direction:column;align-items:center;justify-content:center;color:white;font-family:inherit;">
                <div style="font-size:2rem;margin-bottom:1rem;animation:spin 1s linear infinite;">⟳</div>
                <div style="font-size:1.1rem;font-weight:600;">Đang khởi động lại...</div>
                <div style="font-size:0.85rem;opacity:0.7;margin-top:0.5rem;" id="reconnect-status">Chờ server phản hồi...</div>
            </div>
            <style>@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}</style>
        `;
        document.body.appendChild(overlay);
        
        // Chờ 2 giây cho process cũ tắt
        await new Promise(r => setTimeout(r, 2500));
        
        // Poll /api/ping cho đến khi server mới sống lại (tối đa 60 giây)
        let attempts = 0;
        const maxAttempts = 30;
        const pollInterval = 2000;
        
        const pollPing = async () => {
            attempts++;
            const statusEl = document.getElementById('reconnect-status');
            if (statusEl) statusEl.textContent = `Đang kết nối lại... (${attempts}/${maxAttempts})`;
            
            try {
                const controller = new AbortController();
                const timeoutId = setTimeout(() => controller.abort(), 3000);
                const res = await fetch(`${API}/ping`, { signal: controller.signal });
                clearTimeout(timeoutId);
                if (res.ok) {
                    // Server đã sống lại! Reload trang
                    if (statusEl) statusEl.textContent = '✅ Đã kết nối! Đang tải lại...';
                    setTimeout(() => window.location.reload(), 500);
                    return;
                }
            } catch (e) {}
            
            if (attempts < maxAttempts) {
                setTimeout(pollPing, pollInterval);
            } else {
                // Timeout — cho phép user tự reload
                if (statusEl) statusEl.innerHTML = '❌ Không thể kết nối. <a href="javascript:location.reload()" style="color:#4fc3f7;text-decoration:underline;">Thử lại</a>';
            }
        };
        
        pollPing();
    } catch (e) {}
});
document.getElementById('btn-close-modal').addEventListener('click', () => {
    document.getElementById('captcha-modal').classList.add('hidden');
    stopAlarm();
});
document.getElementById('btn-clear-console').addEventListener('click', () => {
    document.getElementById('terminal-output').innerHTML = '';
    lastLogCount = 0;
});

// ===== Polling =====
setInterval(fetchStatus, 2000);
setInterval(fetchLogs, 1500);
fetchStatus();
fetchLogs();
