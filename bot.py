import telebot
import requests
import re
import json
import time
from bs4 import BeautifulSoup
from telebot import types
from datetime import datetime, timedelta

TOKEN = "8983546242:AAHVHOfgflOeR4uZoZlbsmdVvjUIF-oiWbQ"
bot = telebot.TeleBot(TOKEN)

users = {}
ADMIN_ID = "ТВОЙ_ID_В_ТЕЛЕГРАМЕ"

def load_users():
    global users
    try:
        with open('users.json', 'r') as f:
            users = json.load(f)
    except:
        users = {}

def save_users():
    with open('users.json', 'w') as f:
        json.dump(users, f)

load_users()

class OSINTSearcher:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def search_username(self, username):
        username = username.replace('@', '').strip()
        results = {}
        
        try:
            url = f"https://t.me/{username}"
            resp = self.session.get(url, timeout=10)
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            img = soup.find('img', class_='tgme_page_photo_image')
            name = soup.find('div', class_='tgme_page_title')
            desc = soup.find('div', class_='tgme_page_description')
            
            if img: results['photo'] = img.get('src')
            if name: results['display_name'] = name.text.strip()
            if desc: results['bio'] = desc.text.strip()
            results['profile_url'] = url
        except:
            pass
        
        try:
            tdb_url = f"https://telegramdb.org/search?q={username}"
            resp = self.session.get(tdb_url, timeout=10)
            soup = BeautifulSoup(resp.text, 'html.parser')
            entries = soup.find_all('div', class_='search-result')
            if entries:
                results['databases'] = [e.text.strip()[:200] for e in entries[:5]]
        except:
            pass
        
        platforms = {
            'GitHub': f"https://github.com/{username}",
            'Twitter': f"https://twitter.com/{username}",
            'Instagram': f"https://instagram.com/{username}",
            'Reddit': f"https://reddit.com/user/{username}",
            'VK': f"https://vk.com/{username}",
            'Steam': f"https://steamcommunity.com/id/{username}",
            'YouTube': f"https://youtube.com/@{username}",
        }
        
        results['platforms'] = {}
        for platform, url in platforms.items():
            try:
                resp = self.session.head(url, timeout=5, allow_redirects=True)
                if resp.status_code == 200:
                    results['platforms'][platform] = url
            except:
                continue
        
        return results
    
    def search_phone(self, phone):
        phone = re.sub(r'[^\d]', '', phone)
        results = {}
        results['phone'] = phone
        
        if len(phone) >= 10:
            code = phone[:3] if len(phone) == 11 else phone[:3]
            operators = {
                '900': 'Tele2', '901': 'Tele2', '902': 'Tele2', '903': 'Билайн', '904': 'Билайн',
                '905': 'Билайн', '906': 'Билайн', '908': 'Билайн', '909': 'Билайн', '910': 'МТС',
                '911': 'МТС', '912': 'МТС', '913': 'МТС', '914': 'МТС', '915': 'МТС', '916': 'МТС',
                '917': 'МТС', '918': 'МТС', '919': 'МТС', '920': 'МегаФон', '921': 'МегаФон',
                '922': 'МегаФон', '923': 'МегаФон', '924': 'МегаФон', '925': 'МегаФон', '926': 'МегаФон',
                '927': 'МегаФон', '928': 'МегаФон', '929': 'МегаФон', '950': 'Tele2', '951': 'Tele2',
                '952': 'Tele2', '953': 'Tele2', '958': 'Tele2', '960': 'Билайн', '961': 'Билайн',
                '962': 'Билайн', '963': 'Билайн', '964': 'Билайн', '965': 'Билайн', '966': 'Билайн',
                '967': 'Билайн', '968': 'Билайн', '980': 'МТС', '981': 'МТС', '982': 'МТС',
                '983': 'МТС', '984': 'МТС', '985': 'МТС', '986': 'МТС', '987': 'МТС', '988': 'МТС',
                '989': 'МТС', '999': 'МегаФон/Tele2'
            }
            results['operator'] = operators.get(code, 'Не определён')
        
        try:
            url = f"https://t.me/+{phone}"
            resp = self.session.get(url, timeout=10)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                name = soup.find('div', class_='tgme_page_title')
                if name:
                    results['telegram_linked'] = name.text.strip()
                    results['telegram_name_probability'] = f"Возможное ФИО: {name.text.strip()}"
        except:
            pass
        
        try:
            wa_url = f"https://wa.me/{phone}"
            resp = self.session.get(wa_url, timeout=10)
            if resp.status_code == 200:
                results['whatsapp'] = f"WhatsApp доступен: {wa_url}"
        except:
            pass
        
        try:
            vk_url = f"https://vk.com/search?c[phone]={phone}"
            resp = self.session.get(vk_url, timeout=10)
            if resp.status_code == 200 and 'Найдено' in resp.text:
                results['vk_linked'] = f"Возможно привязан VK: {vk_url}"
        except:
            pass
        
        try:
            gc_url = f"https://www.getcontact.com/search?phone={phone}"
            resp = self.session.get(gc_url, timeout=10)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                tags = soup.find_all('div', class_='tag')
                if tags:
                    results['getcontact_tags'] = [t.text.strip() for t in tags[:5]]
        except:
            pass
        
        try:
            avito_url = f"https://www.avito.ru/all?q={phone}"
            resp = self.session.get(avito_url, timeout=10)
            if resp.status_code == 200 and 'Объявления' in resp.text:
                results['avito'] = "Возможно есть объявления на Avito"
        except:
            pass
        
        try:
            youla_url = f"https://youla.ru/all?q={phone}"
            resp = self.session.get(youla_url, timeout=10)
            if resp.status_code == 200:
                results['youla'] = "Возможно есть объявления на Юле"
        except:
            pass
        
        return results

searcher = OSINTSearcher()

def check_user_limits(user_id, username):
    user_id = str(user_id)
    now = datetime.now()
    
    if user_id == str(ADMIN_ID):
        return True, "∞ безлимит"
    
    if user_id not in users:
        users[user_id] = {
            'username': username,
            'requests': 4,
            'reset_time': (now + timedelta(hours=24)).timestamp(),
            'total_requests': 0
        }
        save_users()
        return True, f"Осталось запросов: 4"
    
    user_data = users[user_id]
    reset_time = datetime.fromtimestamp(user_data['reset_time'])
    
    if now >= reset_time:
        user_data['requests'] = 4
        user_data['reset_time'] = (now + timedelta(hours=24)).timestamp()
        save_users()
        return True, f"Запросы обновлены! Осталось: 4"
    
    if user_data['requests'] > 0:
        remaining = user_data['requests']
        return True, f"Осталось запросов: {remaining}"
    else:
        time_left = reset_time - now
        hours = int(time_left.total_seconds() // 3600)
        minutes = int((time_left.total_seconds() % 3600) // 60)
        return False, f"❌ Лимит исчерпан! Ожидайте {hours}ч {minutes}мин до новых запросов"

def use_request(user_id):
    user_id = str(user_id)
    if user_id == str(ADMIN_ID):
        return
    if user_id in users:
        users[user_id]['requests'] -= 1
        users[user_id]['total_requests'] += 1
        save_users()

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    username = message.from_user.username or "unknown"
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    btn_human = types.KeyboardButton("✅ Я человек")
    markup.add(btn_human)
    
    bot.send_message(message.chat.id,
        "🤖 Подтвердите что вы не робот\n\n"
        "Нажмите кнопку ниже:",
        reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.text == "✅ Я человек")
def verify_human(msg):
    user_id = msg.from_user.id
    username = msg.from_user.username or "unknown"
    can_search, msg_text = check_user_limits(user_id, username)
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("🔍 Поиск по юзернейму")
    btn2 = types.KeyboardButton("📱 Поиск по номеру")
    btn3 = types.KeyboardButton("📋 Соцсети по нику")
    btn4 = types.KeyboardButton("🎁 Бесплатные запросы")
    btn5 = types.KeyboardButton("📖 Помощь")
    markup.add(btn1, btn2, btn3, btn4, btn5)
    
    bot.send_message(msg.chat.id,
        "✅ Подтверждено! Добро пожаловать.\n\n"
        f"👤 Пользователь: @{username}\n"
        f"📊 {msg_text}\n\n"
        "Выберите действие:",
        reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.text == "🎁 Бесплатные запросы")
def free_requests(msg):
    user_id = str(msg.from_user.id)
    now = datetime.now()
    
    if user_id in users:
        user_data = users[user_id]
        reset_time = datetime.fromtimestamp(user_data['reset_time'])
        
        if now >= reset_time:
            user_data['requests'] = 4
            user_data['reset_time'] = (now + timedelta(hours=24)).timestamp()
            save_users()
            bot.send_message(msg.chat.id, "✅ Запросы обновлены! У вас 4 бесплатных запроса на 24 часа.")
        elif user_data['requests'] > 0:
            time_left = reset_time - now
            hours = int(time_left.total_seconds() // 3600)
            minutes = int((time_left.total_seconds() % 3600) // 60)
            bot.send_message(msg.chat.id, 
                f"📊 У вас осталось {user_data['requests']} запросов\n"
                f"⏰ Сброс через: {hours}ч {minutes}мин\n\n"
                f"После исчерпания лимита новые запросы будут доступны через 24 часа.")
        else:
            time_left = reset_time - now
            hours = int(time_left.total_seconds() // 3600)
            minutes = int((time_left.total_seconds() % 3600) // 60)
            bot.send_message(msg.chat.id, 
                f"❌ Запросы закончились!\n"
                f"⏰ Ожидайте {hours}ч {minutes}мин до новых запросов\n\n"
                f"Обратитесь к владельцу @w0rt1xe для получения безлимита.")
    else:
        users[user_id] = {
            'username': msg.from_user.username or "unknown",
            'requests': 4,
            'reset_time': (now + timedelta(hours=24)).timestamp(),
            'total_requests': 0
        }
        save_users()
        bot.send_message(msg.chat.id, "✅ Вы получили 4 бесплатных запроса на 24 часа!")

@bot.message_handler(func=lambda msg: msg.text == "🔍 Поиск по юзернейму")
def ask_username(msg):
    user_id = msg.from_user.id
    username = msg.from_user.username or "unknown"
    can_search, msg_text = check_user_limits(user_id, username)
    
    if not can_search:
        bot.send_message(msg.chat.id, msg_text)
        return
    
    sent = bot.send_message(msg.chat.id, "Введи юзернейм (без @):")
    bot.register_next_step_handler(sent, process_username)

def process_username(msg):
    user_id = msg.from_user.id
    username = msg.from_user.username or "unknown"
    can_search, msg_text = check_user_limits(user_id, username)
    
    if not can_search:
        bot.send_message(msg.chat.id, msg_text)
        return
    
    target = msg.text.strip()
    bot.send_message(msg.chat.id, "🔄 Ищу информацию...")
    results = searcher.search_username(target)
    use_request(user_id)
    
    response = f"📊 Результаты по {target}:\n\n"
    if results.get('display_name'):
        response += f"👤 Имя: {results['display_name']}\n"
    if results.get('bio'):
        response += f"📝 Био: {results['bio']}\n"
    if results.get('photo'):
        response += f"🖼 Фото: {results['photo']}\n"
    if results.get('profile_url'):
        response += f"🔗 TG: {results['profile_url']}\n"
    if results.get('databases'):
        response += "\n🗄 Базы данных:\n" + "\n".join(results['databases'])
    
    can_search, remaining = check_user_limits(user_id, username)
    response += f"\n\n📊 {remaining}"
    
    bot.send_message(msg.chat.id, response[:4000])

@bot.message_handler(func=lambda msg: msg.text == "📱 Поиск по номеру")
def ask_phone(msg):
    user_id = msg.from_user.id
    username = msg.from_user.username or "unknown"
    can_search, msg_text = check_user_limits(user_id, username)
    
    if not can_search:
        bot.send_message(msg.chat.id, msg_text)
        return
    
    sent = bot.send_message(msg.chat.id, "Введи номер (без +, например 79991234567):")
    bot.register_next_step_handler(sent, process_phone)

def process_phone(msg):
    user_id = msg.from_user.id
    username = msg.from_user.username or "unknown"
    can_search, msg_text = check_user_limits(user_id, username)
    
    if not can_search:
        bot.send_message(msg.chat.id, msg_text)
        return
    
    phone = msg.text.strip()
    bot.send_message(msg.chat.id, "🔄 Ищу информацию по всем источникам...")
    results = searcher.search_phone(phone)
    use_request(user_id)
    
    response = f"📊 Результаты по {phone}:\n\n"
    
    if results.get('operator'):
        response += f"📡 Оператор: {results['operator']}\n"
    
    if results.get('telegram_linked'):
        response += f"🔗 Telegram: {results['telegram_linked']}\n"
        if results.get('telegram_name_probability'):
            response += f"👤 {results['telegram_name_probability']}\n"
    else:
        response += "🔗 Telegram: не привязан\n"
    
    if results.get('whatsapp'):
        response += f"💬 {results['whatsapp']}\n"
    
    if results.get('vk_linked'):
        response += f"🌐 {results['vk_linked']}\n"
    
    if results.get('getcontact_tags'):
        response += f"🏷 GetContact теги: {', '.join(results['getcontact_tags'])}\n"
    
    if results.get('avito'):
        response += f"🛒 {results['avito']}\n"
    
    if results.get('youla'):
        response += f"🛍 {results['youla']}\n"
    
    response += "\n⚠ Информация собрана из открытых источников"
    
    can_search, remaining = check_user_limits(user_id, username)
    response += f"\n\n📊 {remaining}"
    
    bot.send_message(msg.chat.id, response[:4000])

@bot.message_handler(func=lambda msg: msg.text == "📋 Соцсети по нику")
def ask_social(msg):
    user_id = msg.from_user.id
    username = msg.from_user.username or "unknown"
    can_search, msg_text = check_user_limits(user_id, username)
    
    if not can_search:
        bot.send_message(msg.chat.id, msg_text)
        return
    
    sent = bot.send_message(msg.chat.id, "Введи никнейм для проверки соцсетей:")
    bot.register_next_step_handler(sent, process_social)

def process_social(msg):
    user_id = msg.from_user.id
    username = msg.from_user.username or "unknown"
    can_search, msg_text = check_user_limits(user_id, username)
    
    if not can_search:
        bot.send_message(msg.chat.id, msg_text)
        return
    
    target = msg.text.strip()
    bot.send_message(msg.chat.id, "🔄 Проверяю соцсети...")
    results = searcher.search_username(target)
    use_request(user_id)
    
    response = f"📋 Соцсети для {target}:\n\n"
    if results.get('platforms'):
        for platform, url in results['platforms'].items():
            response += f"✅ {platform}: {url}\n"
    else:
        response += "❌ Ничего не найдено\n"
    
    can_search, remaining = check_user_limits(user_id, username)
    response += f"\n📊 {remaining}"
    
    bot.send_message(msg.chat.id, response[:4000])

@bot.message_handler(func=lambda msg: msg.text == "📖 Помощь")
def help_cmd(msg):
    response = (
        "Помощь\n\n"
        "🔍 Поиск по юзернейму — инфа из Telegram и баз данных\n"
        "📱 Поиск по номеру — оператор, Telegram, WhatsApp, VK, GetContact, Avito, Юла\n"
        "📋 Соцсети по нику — поиск аккаунта на GitHub, Twitter, Instagram, Reddit, VK, Steam, YouTube\n"
        "🎁 Бесплатные запросы — 4 запроса на 24 часа\n\n"
        "После исчерпания лимита доступ к поиску блокируется на 24 часа.\n"
        "Для получения безлимита обратитесь к владельцу.\n\n"
        "Ко всем вопросам обращаться к единственному владельцу бота @w0rt1xe"
    )
    bot.send_message(msg.chat.id, response)

bot.polling(none_stop=True)