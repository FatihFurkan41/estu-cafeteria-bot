import asyncio
import csv
import datetime
import io
import os
import re
import requests
from telegram import Bot

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

SHEET_ID = os.environ.get("GOOGLE_SHEET_ID")
SHEET_CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv" if SHEET_ID else None

def get_menu_from_sheets():
    if not SHEET_CSV_URL:
        print("❌ HATA: GOOGLE_SHEET_ID ortam değişkeni tanımlı değil!")
        return None

    bugun = datetime.datetime.now().strftime("%d.%m.%Y")
    print(f"Bugünün Tarihi: {bugun}")
    print("Google Sheets tablosu kontrol ediliyor...")

    try:
        response = requests.get(SHEET_CSV_URL, timeout=10)
        response.raise_for_status()

        # CSV içeriğini UTF-8 olarak oku
        content = response.content.decode('utf-8')
        reader = csv.reader(io.StringIO(content))

        # Başlık satırını geç
        next(reader, None)

        for row in reader:
            if len(row) >= 2:
                tarih = row[0].strip()
                if tarih == bugun:
                    print("🚀 Bugünün menüsü bulundu.")
                    menu_metni = row[1].strip().replace("\\n", "\n")
                    kaloriler = [int(k) for k in re.findall(r'\((\d+)\s*kcal\)', menu_metni, re.IGNORECASE)]
                    if kaloriler:
                        menu_metni += f"\n\n🔥 <b>Toplam Kalori:</b> {sum(kaloriler)} kcal"
                    return menu_metni

        print(f"⚠️ {bugun} tarihi için tabloda kayıt bulunamadı.")
        return None

    except Exception as e:
        print(f"❌ Google Sheets okuma hatası: {e}")
        return None

async def main():
    # Hafta sonu kontrolü
    if datetime.datetime.now().weekday() > 4:
        print("Hafta sonu, işlem iptal.")
        return

    menu_mesaji = get_menu_from_sheets()

    if menu_mesaji:
        if not TOKEN or not CHAT_ID:
            print("❌ HATA: TELEGRAM_TOKEN veya TELEGRAM_CHAT_ID eksik!")
            return

        chat_ids = CHAT_ID.split(',')
        bot = Bot(token=TOKEN)

        for chat_id in chat_ids:
            clean_id = chat_id.strip()
            try:
                await bot.send_message(
                    chat_id=clean_id,
                    text=f"📅 <b>Günün Menüsü</b>\n\n{menu_mesaji}",
                    parse_mode='HTML',
                    disable_web_page_preview=True
                )
                print(f"✅ Mesaj gönderildi: {clean_id}")
            except Exception as e:
                print(f"❌ Hata ({clean_id}): {e}")
    else:
        print("😔 Gönderilecek mesaj bulunamadı.")

if __name__ == "__main__":
    asyncio.run(main())
