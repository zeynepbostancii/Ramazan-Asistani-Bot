import logging
import json
import os
import requests
import asyncio
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# --- AYARLAR ---
TOKEN = os.getenv("TELEGRAM_TOKEN", "BURAYA_TOKEN_GELECEK")

DB_FILE = "namaz_pro_data.json"

# Kullanıcı ID'leri
USER_LOCATIONS = {
    "1250164879": "Karabuk",   # User 1 (Admin)
    "1013495469": "Trabzon"    # User 2
}

NAMAZLAR = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
NAMAZ_TR = {"Fajr": "Sabah", "Dhuhr": "Öğle", "Asr": "İkindi", "Maghrib": "Akşam", "Isha": "Yatsı"}

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# --- GÜNLÜK İÇERİK LİSTESİ ---
DAILY_CONTENT = [
    {"ayet": "Ey iman edenler! Allah için hakkı ayakta tutan...", "hadis": "Doğruluk iyiliğe, iyilik cennete götürür. (Buhari)"},
    {"ayet": "Yeryüzünde böbürlenerek yürüme...", "hadis": "Kalbinde zerre kadar kibir bulunan kimse cennete giremez. (Müslim)"},
    {"ayet": "Sevdiğiniz şeylerden Allah yolunda harcamadıkça...", "hadis": "Yarım hurma ile de olsa ateşten korunun. (Buhari)"},
    {"ayet": "Rabbin, kendisinden başkasına kulluk etmemenizi...", "hadis": "Rabbin hoşnutluğu anne babanın hoşnutluğundadır. (Tirmizi)"},
    {"ayet": "İnsanları arkadan çekiştirenlerin vay haline!", "hadis": "Ya hayır söyle ya da sus. (Buhari)"},
    {"ayet": "O, hanginizin daha güzel amel yapacağını sınamak için...", "hadis": "Akıllı kişi nefsine hakim olandır. (Tirmizi)"},
    {"ayet": "Hiç bilenlerle bilmeyenler bir olur mu?", "hadis": "İlim öğrenmek için yola çıkan Allah yolundadır. (Tirmizi)"},
    {"ayet": "Size bir selam verildiği zaman...", "hadis": "İman etmedikçe cennete giremezsiniz. (Müslim)"},
    {"ayet": "Ey iman edenler! Oruç sizden öncekilere farz kılındı...", "hadis": "İslam beş temel üzerine kurulmuştur. (Buhari)"},
    {"ayet": "Ramazan ayı Kuranın indirildiği aydır.", "hadis": "Kim inanarak oruç tutarsa günahları bağışlanır. (Buhari)"},
    {"ayet": "Kullarım sana beni sorduğunda, ben çok yakınım.", "hadis": "Oruçlu için iki sevinç vardır. (Müslim)"},
    {"ayet": "Sabır ve namaz ile Allah'tan yardım isteyin.", "hadis": "Namaz dinin direğidir. (Beyhaki)"},
    {"ayet": "Şüphesiz namaz müminlere farz kılınmıştır.", "hadis": "Cennetin anahtarı namazdır. (Tirmizi)"},
    {"ayet": "Muhakkak ki namaz kötülükten alıkoyar.", "hadis": "Kulun Rabbine en yakın olduğu an secde anıdır. (Müslim)"},
    {"ayet": "Rabbinize yalvara yakara dua edin.", "hadis": "Dua ibadetin özüdür. (Tirmizi)"},
    {"ayet": "Allah sabredenlerle beraberdir.", "hadis": "Oruç sabrın yarısıdır. (İbn Mace)"},
    {"ayet": "Kim zerre miktarı hayır yapmışsa onu görür.", "hadis": "Tebessüm etmek sadakadır. (Tirmizi)"},
    {"ayet": "Kalpler ancak Allah’ı anmakla huzur bulur.", "hadis": "Kolaylaştırınız, zorlaştırmayınız. (Buhari)"},
    {"ayet": "Şüphesiz güçlükle beraber bir kolaylık vardır.", "hadis": "Mümin aynı delikten iki defa ısırılmaz. (Buhari)"},
    {"ayet": "İyilikle kötülük bir olmaz.", "hadis": "En hayırlınız ahlakı en güzel olandır. (Buhari)"},
    {"ayet": "Yiyin, için fakat israf etmeyin.", "hadis": "Mideden daha kötü bir kap doldurulmamıştır. (Tirmizi)"},
    {"ayet": "Rabbim! Beni namazı devamlı kılanlardan eyle.", "hadis": "Sabah namazının sünneti dünyadan hayırlıdır. (Müslim)"},
    {"ayet": "Müminler ancak kardeştirler.", "hadis": "Kendisi için istediğini kardeşi için istemeyen iman etmiş olmaz. (Buhari)"},
    {"ayet": "Öfkelerini yutanlar ve insanları affedenler...", "hadis": "Güçlü kimse öfke anında kendine hakim olandır. (Buhari)"},
    {"ayet": "Allah iyilik yapmayı emreder.", "hadis": "Veren el alan elden üstündür. (Buhari)"},
    {"ayet": "İnsanın kaderini çabasına bağlı kıldık.", "hadis": "İki nimetin kıymeti bilinmez: Sağlık ve boş vakit. (Buhari)"},
    {"ayet": "Allah'ı seviyorsanız bana uyun.", "hadis": "Kişi sevdikleriyle beraberdir. (Buhari)"},
    {"ayet": "Gece kalkıp namaz kılmak daha etkilidir.", "hadis": "En şereflileriniz gece ibadetine kalkanlardır. (Beyhaki)"},
    {"ayet": "Biz Kuranı Kadir Gecesi'nde indirdik.", "hadis": "Kadir Gecesi'ni son on günde arayınız. (Buhari)"},
    {"ayet": "Kadir Gecesi bin aydan hayırlıdır.", "hadis": "Kadir Gecesi ibadet edenin günahları bağışlanır. (Buhari)"},
    {"ayet": "Bana dua edin, kabul edeyim.", "hadis": "Allah’ım! Sen affedicisin, beni affet. (Tirmizi)"},
    {"ayet": "Allah tövbe edenleri sever.", "hadis": "Temizlik imanın yarısıdır. (Müslim)"},
    {"ayet": "Sadakaları gizleyerek vermek hayırlıdır.", "hadis": "Sadaka malı eksiltmez. (Müslim)"},
    {"ayet": "Anne ve babasına iyilik etmesini emrettik.", "hadis": "Cennet annelerin ayakları altındadır. (Nesai)"},
    {"ayet": "Kuran okunduğu zaman onu dinleyin.", "hadis": "En hayırlınız Kuranı öğrenen ve öğretendir. (Buhari)"},
    {"ayet": "Bize dünyada da ahirette de iyilik ver.", "hadis": "Allah güzeldir, güzeli sever. (Müslim)"},
    {"ayet": "Kim zerre kadar hayır işlerse onu görür.", "hadis": "Merhamet etmeyene merhamet olunmaz. (Buhari)"},
    {"ayet": "Bugün size dininizi tamamladım.", "hadis": "Ramazan ve Şevval'den 6 gün tutan yılı oruçlu geçirmiş gibidir. (Müslim)"}
]

# --- VERİTABANI ---
def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, 'r') as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# --- NAMAZ VAKTİ API ---
def get_prayer_times(city):
    url = f"http://api.aladhan.com/v1/timingsByCity?city={city}&country=Turkey&method=13"
    try:
        response = requests.get(url).json()
        timings = response['data']['timings']
        return timings
    except Exception as e:
        logging.error(f"API Hatası: {e}")
        return None

# --- YARDIMCI FONKSİYONLAR ---
def get_today_str():
    return datetime.now().strftime("%Y-%m-%d")

# --- KOMUTLAR ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = str(user.id)
    db = load_db()
    
    # Kullanıcı oluşturma
    if user_id not in db:
        db[user_id] = {
            "name": user.first_name, 
            "kaza_borcu": {n: 0 for n in NAMAZ_TR.values()},
            "cuz_durumu": 0,
            "teravih_durumu": 0,
            "history": {},
            "streak": 0,
            "last_active": ""
        }
        save_db(db)
    
    # Hata önleyici kontroller
    if "streak" not in db[user_id]: db[user_id]["streak"] = 0
    if "last_active" not in db[user_id]: db[user_id]["last_active"] = ""
    save_db(db)
    
    sehir = USER_LOCATIONS.get(user_id, "Şehir Tanımsız")
    
    day_index = datetime.now().timetuple().tm_yday % len(DAILY_CONTENT)
    content = DAILY_CONTENT[day_index]

    await update.message.reply_text(
        f"Merhaba {user.first_name}! Sistem hazır. 🚀\n"
        f"Senin konumun: **{sehir}** olarak ayarlı.\n\n"
        f"📖 **Günün Ayeti:** _{content['ayet']}_\n"
        f"💬 **Günün Hadisi:** _{content['hadis']}_\n\n"
        f"🔥 **Seri Durumu:** {db[user_id]['streak']} Gün"
    )

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📖 Cüz Okudum", callback_data='cuz_okundu')],
        [InlineKeyboardButton("🕌 Teravih Kıldım", callback_data='teravih_kilindi')],
        [InlineKeyboardButton("📊 Kaza Borçlarım", callback_data='borc_sorgula')],
        [InlineKeyboardButton("✅ Namaz Kontrol", callback_data='namaz_kontrol')],
        [InlineKeyboardButton("🏆 Liderlik Tablosu", callback_data='liderlik_tablosu')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.message:
        await update.message.reply_text("İbadet Takip Ekranı:", reply_markup=reply_markup)
    else:
        await update.callback_query.message.reply_text("İbadet Takip Ekranı:", reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = str(query.from_user.id)
    data = query.data
    db = load_db()
    today = get_today_str()

    if user_id not in db:
        await query.answer("Önce /start demelisin.")
        return

    if data == "cuz_okundu":
        db[user_id]["cuz_durumu"] += 1
        save_db(db)
        await query.answer("Cüz kaydedildi!")
        await query.edit_message_text(f"📖 Bugün bir cüz daha okudun. Toplam: {db[user_id]['cuz_durumu']}")

    elif data == "teravih_kilindi":
        db[user_id]["teravih_durumu"] += 1
        save_db(db)
        await query.answer("Teravih kaydedildi!")
        await query.edit_message_text(f"🕌 Teravih namazı işlendi. Allah kabul etsin.")

    elif data == "borc_sorgula":
        borclar = db[user_id]["kaza_borcu"]
        msg = "⚠️ **KAZA BORÇLARIN** ⚠️\n"
        total = 0
        for namaz, sayi in borclar.items():
            if sayi > 0:
                msg += f"- {namaz}: {sayi}\n"
                total += sayi
        if total == 0:
            msg = "Harika! Hiç kaza borcun yok. 🌟"
        
        keyboard = [[InlineKeyboardButton("🔙 Menüye Dön", callback_data='ana_menu_don')]]
        await query.edit_message_text(msg, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))

    elif data == "namaz_kontrol":
        tuslar = []
        for eng, tr in NAMAZ_TR.items():
             tuslar.append([InlineKeyboardButton(f"{tr} Kıldım", callback_data=f"kilindi_{eng}")])
        await query.edit_message_text("Hangi vakti kıldın?", reply_markup=InlineKeyboardMarkup(tuslar))

    elif data.startswith("kilindi_"):
        vakit_eng = data.split("_")[1]
        vakit_tr = NAMAZ_TR[vakit_eng]
        
        if today not in db[user_id]["history"]:
            db[user_id]["history"][today] = []
        
        if vakit_eng not in db[user_id]["history"][today]:
            db[user_id]["history"][today].append(vakit_eng)
            
            streak_msg = ""
            if db[user_id].get("last_active") != today:
                db[user_id]["streak"] = db[user_id].get("streak", 0) + 1
                db[user_id]["last_active"] = today
                streak_msg = f"\n🔥 Seri: {db[user_id]['streak']} Gün!"
            
            save_db(db)
            await query.answer("Kaydedildi!")
            await query.edit_message_text(f"✅ {vakit_tr} namazı başarıyla kaydedildi.{streak_msg}")
        else:
            await query.answer("Zaten kaydetmiştin.")

    elif data == "liderlik_tablosu":
        sorted_users = sorted(db.values(), key=lambda x: (x.get('streak', 0), x.get('teravih_durumu', 0), x.get('cuz_durumu', 0)), reverse=True)
        
        text = "🏆 **Ramazan Liderlik Tablosu** 🏆\n\n"
        for i, u in enumerate(sorted_users):
            medal = "🥇" if i == 0 else "🥈" if i == 1 else "🥉"
            text += (f"{medal} **{u['name']}**\n"
                     f"   🔥 Seri: {u.get('streak', 0)} | 🕌 Teravih: {u.get('teravih_durumu', 0)}\n"
                     f"   📖 Cüz: {u.get('cuz_durumu', 0)}\n\n")
        
        keyboard = [[InlineKeyboardButton("🔙 Menüye Dön", callback_data='ana_menu_don')]]
        await query.edit_message_text(text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))
        
    elif data == "ana_menu_don":
        await menu(update, context)

# --- ZAMANLAYICI ---
async def schedule_daily_prayers(context: ContextTypes.DEFAULT_TYPE):
    today = get_today_str()
    print(f"--- {today} Planlaması Yapılıyor ---")
    
    for user_id, city in USER_LOCATIONS.items():
        try:
            times = get_prayer_times(city)
            if not times: continue
            
            chat_id = int(user_id)
            now = datetime.now()
            vakitler_dt = {}
            
            for v in NAMAZLAR:
                time_str = times[v]
                dt = datetime.strptime(f"{today} {time_str}", "%Y-%m-%d %H:%M")
                vakitler_dt[v] = dt

            prayer_list = list(vakitler_dt.keys())
            
            for i, vakit in enumerate(prayer_list):
                vakit_time = vakitler_dt[vakit]
                next_vakit_time = vakitler_dt[prayer_list[i+1]] if i < len(prayer_list)-1 else None
                
                remind_time = vakit_time + timedelta(minutes=15)
                if remind_time > now:
                    context.job_queue.run_once(remind_user_callback, remind_time, data={"uid": user_id, "vakit": vakit, "type": "first_check"}, chat_id=chat_id)

                if next_vakit_time:
                    warning_time = next_vakit_time - timedelta(minutes=15)
                    if warning_time > now:
                        context.job_queue.run_once(remind_user_callback, warning_time, data={"uid": user_id, "vakit": vakit, "type": "last_warning"}, chat_id=chat_id)
                    
                    context.job_queue.run_once(kaza_check_callback, next_vakit_time, data={"uid": user_id, "vakit": vakit}, chat_id=chat_id)

        except Exception as e:
            logging.error(f"Hata: {e}")

async def remind_user_callback(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    data = job.data
    user_id = data["uid"]
    vakit = data["vakit"]
    tur = data["type"]
    vakit_tr = NAMAZ_TR[vakit]
    
    db = load_db()
    today = get_today_str()
    
    if user_id not in db: return
    if today in db[user_id]["history"] and vakit in db[user_id]["history"][today]: return

    keyboard = [[InlineKeyboardButton(f"✅ {vakit_tr} Kıldım", callback_data=f"kilindi_{vakit}")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if tur == "first_check":
        await context.bot.send_message(user_id, f"🕰️ {vakit_tr} vakti geçti. Kıldın mı?", reply_markup=reply_markup)
    elif tur == "last_warning":
        await context.bot.send_message(user_id, f"⚠️ Sonraki vakte 15dk kaldı! {vakit_tr} kılınmadıysa hemen kıl.", reply_markup=reply_markup)

async def kaza_check_callback(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    data = job.data
    user_id = data["uid"]
    vakit = data["vakit"]
    vakit_tr = NAMAZ_TR[vakit]
    
    db = load_db()
    today = get_today_str()
    
    if user_id not in db: return

    if today not in db[user_id]["history"] or vakit not in db[user_id]["history"][today]:
        db[user_id]["kaza_borcu"][vakit_tr] += 1
        save_db(db)
        await context.bot.send_message(user_id, f"❌ {vakit_tr} vakti çıktı. **Kaza Borçlarına** eklendi.")

# --- ANA FONKSİYON ---
def main():
    # TOKEN okuma işlemi environment variable'dan yapılırsa daha güvenli olur
    application = Application.builder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("menu", menu))
    application.add_handler(CallbackQueryHandler(button_handler))
    
    application.job_queue.run_daily(schedule_daily_prayers, time=datetime.strptime("00:01", "%H:%M").time())
    application.job_queue.run_once(schedule_daily_prayers, 1)

    print("✅ Ramazan Asistanı Botu Hazır! Çalışıyor...")
    application.run_polling()

if __name__ == "__main__":
    main()
