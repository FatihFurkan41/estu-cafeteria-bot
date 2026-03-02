import asyncio
import datetime
import json
import os
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
JSON_FILE = "menu_database.json" # Senin manuel güncelleyeceğin dosya

# --- ANA PROGRAM ---
async def main():
    # Hafta sonu kontrolü (İstersen bunu kaldırabilirsin, ama genelde hafta sonu yemek olmaz)
    if datetime.datetime.now().weekday() > 4:
        print("Hafta sonu, işlem iptal.")
        return

    # Bugünün tarihini al (Format: 02.03.2026)
    bugun = datetime.datetime.now().strftime("%d.%m.%Y")
    print(f"Bugünün Tarihi: {bugun}")
    
    menu_mesaji = None

    # 1. ADIM: JSON dosyasını oku
    if os.path.exists(JSON_FILE):
        print(f"📂 {JSON_FILE} kontrol ediliyor...")
        try:
            with open(JSON_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # Bugünün verisi JSON'da var mı?
                if bugun in data:
                    print("🚀 Bugünün menüsü bulundu.")
                    menu_mesaji = data[bugun]
                else:
                    print(f"⚠️ {bugun} tarihi için JSON dosyasında veri bulunamadı.")
        except Exception as e:
            print(f"❌ Dosya okuma hatası: {e}")
    else:
        print(f"❌ {JSON_FILE} dosyası bulunamadı! Lütfen dosyayı oluşturun.")

    # 2. ADIM: Gönderim
    if menu_mesaji:
        if not TOKEN or not CHAT_ID:
            print("❌ HATA: TELEGRAM_TOKEN veya TELEGRAM_CHAT_ID eksik!")
            return

        chat_ids = CHAT_ID.split(',')
        bot = Bot(token=TOKEN)
        
        for chat_id in chat_ids:
            clean_id = chat_id.strip()
            try:
                # Menü mesajını gönder
                await bot.send_message(
                    chat_id=clean_id, 
                    text=menu_mesaji, 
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
