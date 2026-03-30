import os
import datetime
import requests
from bs4 import BeautifulSoup
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, MessageHandler, Filters, CallbackContext

# ==================== CONFIG ====================
TOKEN = os.environ['TOKEN']  # biến môi trường cho token bot
ADMIN_IDS = [123456789]  # danh sách admin (Telegram user_id), Joe thay bằng user_id của bạn
COMMON_RATE = 70  # % ăn chung mặc định

# ==================== STORAGE ====================
staffs = set()  # nhân viên đã được phép
admins = set(ADMIN_IDS)  # admin
admin_log = []  # lưu lịch sử hành động admin
app_data = []  # lưu báo cáo nhân viên

# ==================== HELPERS ====================
def is_valid_name(name):
    return len(name.strip().split()) >= 2

def fetch_results(region='nam'):
    # Lấy kết quả từ Minh Ngọc
    if region == 'nam':
        url = 'https://www.minhngoc.net/ket-qua-xo-so/mien-nam.html'
    else:
        url = 'https://www.minhngoc.net/xo-so-truc-tiep/mien-bac.html'
    r = requests.get(url)
    soup = BeautifulSoup(r.text, 'html.parser')
    numbers = [span.text.strip() for span in soup.find_all('span', class_='number')]
    return numbers

def is_accepting(region='nam'):
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7)))  # giờ VN
    if region == 'nam':
        close_time = now.replace(hour=16, minute=15, second=0, microsecond=0)
    else:
        close_time = now.replace(hour=17, minute=45, second=0, microsecond=0)
    return now <= close_time, close_time

def calculate_results():
    for entry in app_data:
        if entry['win'] == 0 and entry['lose'] > 0:
            results = fetch_results(entry['region'])
            if entry['number'] in results:
                entry['win'] = entry['amount'] * COMMON_RATE
                entry['lose'] = 0

# ==================== ADMIN FUNCTIONS ====================
def add_staff(update: Update, context: CallbackContext):
    if update.effective_user.id not in admins:
        update.message.reply_text('⚠️ Bạn không có quyền sử dụng lệnh này.')
        return
    name = ' '.join(context.args)
    if not is_valid_name(name):
        update.message.reply_text('⚠️ Nhập tên nhân viên ít nhất 2 chữ.')
        return
    staffs.add(name)
    admin_log.append(f'{datetime.datetime.now()}: Admin {update.effective_user.id} thêm nhân viên {name}')
    update.message.reply_text(f'✅ Nhân viên {name} đã được thêm.')

def add_admin(update: Update, context: CallbackContext):
    if update.effective_user.id not in admins:
        update.message.reply_text('⚠️ Bạn không có quyền sử dụng lệnh này.')
        return
    try:
        new_admin_id = int(context.args[0])
        admins.add(new_admin_id)
        admin_log.append(f'{datetime.datetime.now()}: Admin {update.effective_user.id} thêm admin {new_admin_id}')
        update.message.reply_text(f'✅ Admin {new_admin_id} đã được thêm.')
    except:
        update.message.reply_text('⚠️ Cú pháp sai. Ví dụ: /addadmin 123456789')

def set_rate(update: Update, context: CallbackContext):
    if update.effective_user.id not in admins:
        update.message.reply_text('⚠️ Bạn không có quyền sử dụng lệnh này.')
        return
    try:
        global COMMON_RATE
        new_rate = int(context.args[0])
        COMMON_RATE = new_rate
        admin_log.append(f'{datetime.datetime.now()}: Admin {update.effective_user.id} thay đổi COMMON_RATE thành {COMMON_RATE}')
        update.message.reply_text(f'✅ COMMON_RATE đã thay đổi thành {COMMON_RATE}%')
    except:
        update.message.reply_text('⚠️ Cú pháp sai. Ví dụ: /setrate 80')

def view_admin_log(update: Update, context: CallbackContext):
    if update.effective_user.id not in admins:
        update.message.reply_text('⚠️ Bạn không có quyền xem lịch sử admin.')
        return
    if not admin_log:
        update.message.reply_text('Không có hành động admin nào.')
        return
    update.message.reply_text('\n'.join(admin_log[-20:]))  # hiển thị 20 hành động gần nhất

# ==================== EMPLOYEE FUNCTIONS ====================
def start(update: Update, context: CallbackContext):
    uid = update.effective_user.id
    if uid in admins:
        keyboard = [
            [InlineKeyboardButton('Add Staff', callback_data='add_staff'), InlineKeyboardButton('Add Admin', callback_data='add_admin')],
            [InlineKeyboardButton('Set Rate', callback_data='set_rate'), InlineKeyboardButton('Admin Log', callback_data='admin_log')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        update.message.reply_text('Chào mừng Admin Số 24h! Chọn chức năng:', reply_markup=reply_markup)
    else:
        update.message.reply_text('Chào mừng đến bot Số 24h! Nhân viên nhập tên ít nhất 2 chữ để bắt đầu.')

# Các chức năng báo cáo của nhân viên

def handle_report(update: Update, context: CallbackContext):
    text = update.message.text.strip()
    uid = update.effective_user.id
    if uid not in admins and update.effective_user.username not in staffs:
        update.message.reply_text('⚠️ Bạn chưa được admin cho phép gửi báo cáo.')
        return

    # Giữ logic chọn miền, đài, validate giờ và format như trước đây
    # ... (giữ nguyên code xử lý báo cáo, tính thắng thua, lưu app_data, cảnh báo format/giờ)

# ==================== MAIN ====================
updater = Updater(TOKEN)
dp = updater.dispatcher

# Admin commands
dp.add_handler(CommandHandler('addstaff', add_staff))
dp.add_handler(CommandHandler('addadmin', add_admin))
dp.add_handler(CommandHandler('setrate', set_rate))
dp.add_handler(CommandHandler('adminlog', view_admin_log))

# Start command
dp.add_handler(CommandHandler('start', start))

# Nhân viên gửi báo cáo
dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_report))

updater.start_polling()
updater.idle()
