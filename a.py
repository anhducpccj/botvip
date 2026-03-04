#!/usr/bin/env python3
import json
import os
import requests
import sys
import subprocess
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import random
import string

# 🔑 THAY TOKEN BOT THẬT CỦA BẠN
BOT_TOKEN = "8541402352:AAEoJploUqXriIIKYsWs1sa9SdYdmH5NADk"

# DOMAIN WEB CỦA BẠN (trang hiển thị key theo query ?key=)
WEB_BASE_URL = "https://anhducpc.byethost3.com/key"  # Link cơ sở

# API RÚT GỌN LINK4M.CO (đã gắn key bạn cung cấp)
LINK4M_API_KEY = "67e6bf7c10106250256cb43f"
LINK4M_API_URL = "https://link4m.co/api-shorten/v2"

# FILE LƯU KEY ĐÃ KÍCH HOẠT
ACTIVE_KEYS_FILE = "active_keys.json"
VIP_FILE = "vip_users.json"
DAILY_KEYS_FILE = "daily_keys.json"  # File lưu key theo ngày + user
ADMIN_ID = "6466960858"  # THAY BẰNG ID THẬT CỦA BẠN

BOT_ACTIVE = True
RUNNING_TASKS = {}  # phone -> {"process": process, "user_id": user_id}

# ================== UTILITIES ================== #
def load_active_keys():
    if os.path.exists(ACTIVE_KEYS_FILE):
        with open(ACTIVE_KEYS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_active_keys(data):
    with open(ACTIVE_KEYS_FILE, "w") as f:
        json.dump(data, f, indent=2)

def load_vip():
    if os.path.exists(VIP_FILE):
        with open(VIP_FILE, "r") as f:
            return json.load(f)
    return []

def save_vip(data):
    with open(VIP_FILE, "w") as f:
        json.dump(data, f, indent=2)

def load_daily_keys():
    if os.path.exists(DAILY_KEYS_FILE):
        with open(DAILY_KEYS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_daily_keys(data):
    with open(DAILY_KEYS_FILE, "w") as f:
        json.dump(data, f, indent=2)

def generate_key():
    """Tạo key ngắn: DUCPC + 6 ký tự random"""
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"DUCPC-{random_part}"

def get_today_date():
    return datetime.now().strftime("%Y-%m-%d")

def shorten_url(long_url):
    """Rút gọn link bằng API link4m.co"""
    try:
        params = {
            "api": LINK4M_API_KEY,
            "url": long_url
        }
        response = requests.get(LINK4M_API_URL, params=params, timeout=5)
        if response.status_code == 200:
            result = response.json()
            if result.get("status") == "success":
                return result.get("shortenedUrl", long_url)
            else:
                print(f"[!] Lỗi rút gọn: {result.get('message')}")
                return long_url
        else:
            print(f"[!] API link4m lỗi: {response.status_code}")
            return long_url
    except Exception as e:
        print(f"[!] Lỗi gọi API rút gọn: {e}")
        return long_url

# ================== COMMANDS ================== #
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ANHDUCPBOT GÕ /HELP ĐỂ XEM DANH SÁCH LỆNH.")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    text = (
        "💣 DANH SÁCH LỆNH NGƯỜI DÙNG\n\n"
        "/HELP --- HIỂN THỊ CÁC LỆNH\n"
        "/LAYKEY --- LẤY KEY DÙNG CÁC LỆNH\n"
        "/KEY [MÃ_KEY] --- NHẬP KEY ĐÃ LẤY\n"
        "/SMS [SĐT] [SỐ_LẦN] --- TẤN CÔNG SMS THƯỜNG\n"
        "/SMSVIP [SĐT] [SỐ_LẦN] --- CHỈ DÀNH CHO VIP\n"
        "/STOP [SĐT] --- DỪNG TẤN CÔNG SỐ ĐIỆN THOẠI (CHỈ NGƯỜI ĐÃ CHẠY)\n"
        "/ID --- HIỂN THỊ ID TELEGRAM CỦA BẠN\n"
        "/CHECKVIP --- KIỂM TRA BẠN CÓ PHẢI VIP HAY KHÔNG"
    )
    if user_id == ADMIN_ID:
        text += ("\n\n🔐 DANH SÁCH LỆNH ADMIN\n"
                 "/ADDVIP [ID_USER] --- THÊM THÀNH VIÊN VIP\n"
                 "/KICK [ID_USER] --- XÓA THÀNH VIÊN VIP\n"
                 "/KT --- KIỂM TRA DANH SÁCH VIP\n"
                 "/ON --- BẬT BOT\n"
                 "/OFF --- TẮT BOT\n"
                 "/RS --- KHỞI ĐỘNG LẠI BOT")
    await update.message.reply_text(text)

async def laykey(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    today = get_today_date()
    daily_keys = load_daily_keys()

    # Kiểm tra user đã lấy key hôm nay chưa
    if user_id in daily_keys and daily_keys[user_id]["date"] == today:
        key = daily_keys[user_id]["key"]
        long_url = f"{WEB_BASE_URL}?key={key}"
        short_link = shorten_url(long_url)
        await update.message.reply_text(
            f"🔑 Bạn đã lấy key hôm nay rồi!\n"
            f"Key: `{key}`\n"
            f"Link rút gọn: {short_link}\n\n"
            f"Click link để xem và copy key!\n"
            f"Key dùng được trong ngày hôm nay.",
            parse_mode="Markdown",
            disable_web_page_preview=True
        )
        return

    # Tạo key mới
    new_key = generate_key()

    # Lưu key theo ngày + user
    daily_keys[user_id] = {"date": today, "key": new_key}
    save_daily_keys(daily_keys)

    long_url = f"{WEB_BASE_URL}?key={new_key}"
    short_link = shorten_url(long_url)

    await update.message.reply_text(
        f"🔑 KEY CỦA BẠN HÔM NAY:\n"
        f"`{new_key}`\n"
        f"Link rút gọn: {short_link}\n\n"
        f"Click link để xem và copy key!\n"
        f"Key chỉ dùng được trong ngày hôm nay.",
        parse_mode="Markdown",
        disable_web_page_preview=True
    )

async def id_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    await update.message.reply_text(f"🆔 ĐÂY LÀ ID GỬI CHO ADMIN ĐỂ DC VÀO VIP: {user_id}")

async def addvip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ BẠN KHÔNG CÓ QUYỀN DÙNG LỆNH NÀY LỆNH CỦA ADMIN.")
        return

    args = context.args
    if not args:
        await update.message.reply_text("⚠️ NHẬP ID USER CẦN ADD VIP. VÍ DỤ: /ADDVIP 123456")
        return

    vip_users = load_vip()
    target_id = args[0]

    if target_id not in vip_users:
        vip_users.append(target_id)
        save_vip(vip_users)
        await update.message.reply_text(f"✔️ ĐÃ THÊM {target_id} VÀO DANH SÁCH VIP.")
    else:
        await update.message.reply_text("⚠️ USER NÀY ĐÃ LÀ VIP.")

async def checkvip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    vip_users = load_vip()
    if user_id in vip_users:
        await update.message.reply_text(" BẠN ĐÃ LÀ VIP.")
    else:
        await update.message.reply_text("⚠️ BẠN KHÔNG PHẢI LÀ THÀNH VIÊN VIP MUỐN VIP KO CẦN NHẬP KEY LIÊN HỆ ADMIN!!!.")

async def kickvip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ BẠN KHÔNG CÓ QUYỀN DÙNG LỆNH NÀY.")
        return

    args = context.args
    if not args:
        await update.message.reply_text("⚠️ NHẬP ID USER CẦN XÓA VIP. VÍ DỤ: /KICK 123456")
        return

    vip_users = load_vip()
    target_id = args[0]

    if target_id in vip_users:
        vip_users.remove(target_id)
        save_vip(vip_users)
        await update.message.reply_text(f"📵 ĐÃ XÓA {target_id} KHỎI DANH SÁCH VIP.")
    else:
        await update.message.reply_text("⚠️ USER NÀY KHÔNG PHẢI VIP.")

async def kt_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ BẠN KO CÓ QUYỀN CHO LỆNH NÀY LỆNH NÀY CHỈ ADMIN ĐƯỢC DÙNG.")
        return

    vip_users = load_vip()
    if not vip_users:
        await update.message.reply_text("⚠️ CHƯA CÓ AI DC LÀM VIP.")
    else:
        vip_list = "\n".join(vip_users)
        await update.message.reply_text(f"⭐ DANH SÁCH VIP:\n{vip_list}")

async def on_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_ACTIVE
    user_id = str(update.effective_user.id)
    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ BẠN KHÔNG CÓ QUYỀN LỆNH NÀY CHỈ ADMIN NHÉ.")
        return
    BOT_ACTIVE = True
    await update.message.reply_text("🔛 BOT ĐÃ ĐƯỢC BẬT.")

async def off_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_ACTIVE
    user_id = str(update.effective_user.id)
    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ BẠN KO CÓ QUYỀN CHO LỆNH NÀY LỆNH NÀY CHỈ ADMIN ĐƯỢC DÙNG.")
        return
    BOT_ACTIVE = False
    await update.message.reply_text("⭕ BOT ĐÃ TẮT. CÁC LỆNH SẼ KHÔNG HOẠT ĐỘNG.")

async def rs_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ BẠN KO CÓ QUYỀN CHO LỆNH NÀY LỆNH NÀY CHỈ ADMIN MỚI DC PHÉP.")
        return
    await update.message.reply_text("🔄 ĐANG KHỞI ĐỘNG LẠI BOT...")
    os.execv(sys.executable, [sys.executable] + sys.argv)

async def key_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not BOT_ACTIVE:
        await update.message.reply_text("❌ BOT ĐANG TẮT. LIÊN HỆ ADMIN.")
        return

    user_id = str(update.effective_user.id)
    args = context.args
    if not args:
        await update.message.reply_text("⚠️ NHẬP KEY ĐI. VÍ DỤ /KEY DUCPC-ABC123")
        return

    input_key = args[0]
    today = get_today_date()
    daily_keys = load_daily_keys()

    # Kiểm tra key có phải key hôm nay của user không
    if user_id in daily_keys and daily_keys[user_id]["date"] == today and daily_keys[user_id]["key"] == input_key:
        active = load_active_keys()
        active[input_key] = {"user_id": user_id, "time": datetime.now().isoformat()}
        save_active_keys(active)
        await update.message.reply_text("🆗 KEY HỢP LỆ! BẠN ĐÃ CÓ THỂ DÙNG /SMS TRONG NGÀY HÔM NAY!")
        return

    await update.message.reply_text("❌ KEY KHÔNG ĐÚNG HOẶC ĐÃ HẾT HẠN. GÕ /LAYKEY ĐỂ LẤY KEY MỚI.")

async def sms_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not BOT_ACTIVE:
        await update.message.reply_text("❌ BOT ĐANG TẮT. LIÊN HỆ ADMIN.")
        return
    await handle_sms(update, context, vip=False)

async def smsvip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not BOT_ACTIVE:
        await update.message.reply_text("❌ BOT ĐANG TẮT. LIÊN HỆ ADMIN.")
        return
    user_id = str(update.effective_user.id)
    vip_users = load_vip()
    if user_id not in vip_users:
        await update.message.reply_text("❌ LỆNH /SMSVIP CHỈ DÀNH CHO THÀNH VIÊN VIP.")
        return
    await handle_sms(update, context, vip=True)

async def stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    args = context.args
    if not args:
        await update.message.reply_text("⚠️ NHẬP SỐ ĐIỆN THOẠI CẦN DỪNG. VÍ DỤ: /STOP 0987654321")
        return

    phone = args[0]
    if phone in RUNNING_TASKS:
        task_info = RUNNING_TASKS[phone]
        if task_info["user_id"] != user_id:
            await update.message.reply_text("❌ BẠN KHÔNG CÓ QUYỀN DỪNG TÁC VỤ NÀY.")
            return
        process = task_info["process"]
        process.terminate()
        del RUNNING_TASKS[phone]
        await update.message.reply_text(f"🛡 ĐÃ DỪNG TẤN CÔNG SỐ {phone}.")
    else:
        await update.message.reply_text("⚠️ KHÔNG CÓ LỆNH SPAM NÀO CHO SỐ NÀY.")

async def handle_sms(update: Update, context: ContextTypes.DEFAULT_TYPE, vip=False):
    user_id = str(update.effective_user.id)

    vip_users = load_vip()
    if vip:
        valid = user_id in vip_users
    else:
        valid = False
        active = load_active_keys()
        today = get_today_date()
        daily_keys = load_daily_keys()
        if user_id in daily_keys and daily_keys[user_id]["date"] == today:
            key = daily_keys[user_id]["key"]
            if key in active and active[key]["user_id"] == user_id:
                start_time = datetime.fromisoformat(active[key]["time"])
                if datetime.now() - start_time < timedelta(days=1):
                    valid = True

    if not valid:
        await update.message.reply_text("❌ BẠN CHƯA CÓ QUYỀN DÙNG LỆNH NÀY. HÃY LẤY KEY BẰNG /LAYKEY HOẶC LIÊN HỆ ADMIN VIP.")
        return

    args = context.args
    if len(args) < 2:
        await update.message.reply_text("⚠️ SAI CÚ PHÁP. ĐÚNG LÀ /SMS <SDT> <SỐ_LẦN>")
        return

    phone, count = args[0], args[1]
    script = "smsvip.py" if vip else "sms.py"

    try:
        # CHỈNH THÀNH PYTHON3 NHƯ YÊU CẦU
        process = subprocess.Popen(["python3", script, phone, count])
        RUNNING_TASKS[phone] = {"process": process, "user_id": user_id}
        await update.message.reply_text(f"💣 ĐANG TẤN CÔNG SMS CHẾ MẸ SỐ {phone}, {count} LẦN. DÙNG /STOP {phone} ĐỂ DỪNG.")
    except Exception as e:
        await update.message.reply_text(f"❌ LỖI KHÔNG THỂ TẤN CÔNG DO API ĐANG NÂNG CẤP: {e}")

# ================== MAIN ================== #
def main():
    bot_app = (
        Application.builder()
        .token(BOT_TOKEN)
        .job_queue(None)
        .build()
    )

    bot_app.add_handler(CommandHandler("start", start))
    bot_app.add_handler(CommandHandler("help", help_command))
    bot_app.add_handler(CommandHandler("laykey", laykey))
    bot_app.add_handler(CommandHandler("key", key_command))
    bot_app.add_handler(CommandHandler("sms", sms_command))
    bot_app.add_handler(CommandHandler("smsvip", smsvip_command))
    bot_app.add_handler(CommandHandler("stop", stop_command))
    bot_app.add_handler(CommandHandler("id", id_command))
    bot_app.add_handler(CommandHandler("addvip", addvip_command))
    bot_app.add_handler(CommandHandler("checkvip", checkvip_command))
    bot_app.add_handler(CommandHandler("kick", kickvip_command))
    bot_app.add_handler(CommandHandler("kt", kt_command))
    bot_app.add_handler(CommandHandler("on", on_command))
    bot_app.add_handler(CommandHandler("off", off_command))
    bot_app.add_handler(CommandHandler("rs", rs_command))

    print("🤖 BOT ĐANG CHẠY...")
    bot_app.run_polling()

if __name__ == "__main__":
    main()
