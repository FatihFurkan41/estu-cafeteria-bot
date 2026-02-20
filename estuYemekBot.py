import asyncio
import requests
import pdfplumber
import datetime
import json
import os
from io import BytesIO
from bs4 import BeautifulSoup
from urllib.parse import unquote
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
JSON_FILE = "menu_database.json" # Verilerin tutulacağı dosya

TARGET_URL = "https://saglikkulturspor.eskisehir.edu.tr/tr/Icerik/Detay/yemek-menusu-2"
BASE_DOMAIN = "https://saglikkulturspor.eskisehir.edu.tr"

# --- YENİ ÖZELLİK: TÜM AYI ÇEKİP KAYDETME ---
def fetch_and_update_database():
    try:
        print("🌍 İnternete bağlanılıyor ve tüm ayın menüsü çekiliyor...")
        response = requests.get(TARGET_URL, verify=False)
        soup = BeautifulSoup(response.content, "html.parser")

        pdf_link = None
        aylar = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]
        su_an_ay = aylar[datetime.datetime.now().month - 1]

        # Link bulma
        for a in soup.find_all('a', href=True):
            raw_href = a['href']
            decoded_href = unquote(raw_href).lower()
            if decoded_href.endswith('.pdf') and su_an_ay in decoded_href:
                pdf_link = raw_href
                break
        
        if not pdf_link:
            # Yedek yöntem
            for a in soup.find_all('a', href=True):
                if a['href'].lower().endswith('.pdf'):
                    pdf_link = a['href']
                    break
        
        if not pdf_link:
            print("❌ PDF Linki bulunamadı.")
            return False

        full_pdf_url = BASE_DOMAIN + pdf_link if not pdf_link.startswith("http") else pdf_link
        print(f"📥 PDF İndiriliyor: {full_pdf_url}")
        
        pdf_response = requests.get(full_pdf_url, verify=False)
        
        # --- VERİ İŞLEME VE SÖZLÜĞE ATMA ---
        yeni_veri = {} # {"21.11.2025": "Yemek Listesi...", "22.11.2025": "..."}
        
        with pdfplumber.open(BytesIO(pdf_response.content)) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables()
                for table in tables:
                    # Tabloyu dikey tarama (Column-based scanning)
                    # Her sütunu kontrol et, tarih formatı (GG.AA.YYYY) var mı bak
                    for col_idx in range(len(table[0])): # Sütun sayısı kadar dön
                        tarih_bulundu = None
                        gunluk_yemekler = []
                        
                        for row in table:
                            try:
                                cell = row[col_idx]
                                if not cell: continue
                                cell_str = str(cell).replace('\n', ' ')
                                
                                # Tarih bulma (Basit regex benzeri kontrol)
                                # Hücrede 2025 (yıl) ve nokta var mı?
                                if "202" in cell_str and "." in cell_str:
                                    # Tarihi temizle: "03.11.2025 Pazartesi" -> "03.11.2025"
                                    parcalar = cell_str.split()
                                    for parca in parcalar:
                                        if parca.count('.') == 2 and len(parca) >= 8:
                                            tarih_bulundu = parca
                                            break
                                    continue # Tarihi bulduk, alt satıra geç

                                # Yemekleri toplama (Eğer tarih bulunduysa)
                                if tarih_bulundu:
                                    # Filtreler: Boş değil, kısa değil, Miktar/Kalori değil, * yok
                                    if len(cell_str) > 2 and "Miktar" not in cell_str and "Kalori" not in cell_str:
                                        if "*" not in cell_str:
                                            clean_item = cell_str.replace("<", "").replace(">", "")
                                            gunluk_yemekler.append(clean_item)
                            except IndexError:
                                pass
                        
                        # Sütun bitti, eğer tarih ve yemek bulduysak kaydet
                        if tarih_bulundu and gunluk_yemekler:
                            # Veriyi formatla
                            menu_text = f"📅 <b>Tarih:</b> {tarih_bulundu}\n<b>Öğlen Yemeği</b>\n\n"
                            for y in gunluk_yemekler:
                                menu_text += f"🍽 {y}\n"
                            menu_text += f"\n🔗 <a href='{full_pdf_url}'>Menü Linki</a>"
                            
                            yeni_veri[tarih_bulundu] = menu_text

        # --- JSON DOSYASINA KAYDETME ---
        if yeni_veri:
            print(f"✅ Toplam {len(yeni_veri)} günlük veri ayıklandı.")
            with open(JSON_FILE, 'w', encoding='utf-8') as f:
                json.dump(yeni_veri, f, ensure_ascii=False, indent=4)
            
            # --- GITHUB'A GERİ YÜKLEME (GIT PUSH) ---
            # GitHub Actions içindeysek bu komutlar çalışır
            if os.getenv('GITHUB_ACTIONS'):
                print("💾 Veritabanı GitHub'a yedekleniyor...")
                os.system('git config --global user.email "action@github.com"')
                os.system('git config --global user.name "Yemek Botu"')
                os.system(f'git add {JSON_FILE}')
                os.system('git commit -m "Otomatik veritabanı güncellemesi"')
                os.system('git push')
            
            return True
        else:
            print("⚠️ PDF'ten anlamlı veri çıkarılamadı.")
            return False

    except Exception as e:
        print(f"Hata oluştu: {e}")
        return False

# --- ANA PROGRAM ---
async def main():
    # Haftasonu kontrolü
    if datetime.datetime.now().weekday() > 4:
        print("Haftasonu, işlem iptal.")
        return

    bugun = datetime.datetime.now().strftime("%d.%m.%Y")
    print(f"Bugünün Tarihi: {bugun}")
    
    menu_mesaji = None

    # 1. ADIM: Önce yerel JSON dosyasına bak
    if os.path.exists(JSON_FILE):
        print("📂 Yerel veritabanı bulundu, kontrol ediliyor...")
        try:
            with open(JSON_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if bugun in data:
                    print("🚀 HARİKA! Bugünün menüsü veritabanında var.")
                    menu_mesaji = data[bugun]
        except Exception:
            print("Dosya bozuk olabilir.")

    # 2. ADIM: Eğer JSON'da yoksa veya dosya yoksa siteye git
    if not menu_mesaji:
        print("🔍 Menü veritabanında bulunamadı. Siteye gidiliyor...")
        basarili = fetch_and_update_database()
        
        # Güncelleme sonrası tekrar oku
        if basarili:
            with open(JSON_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if bugun in data:
                    menu_mesaji = data[bugun]

    # 3. ADIM: Gönderim
    if menu_mesaji:
        ids_string = os.environ.get("TELEGRAM_CHAT_ID")
        if ids_string and TOKEN:
            chat_ids = ids_string.split(',')
            bot = Bot(token=TOKEN)
            
            for chat_id in chat_ids:
                clean_id = chat_id.strip()
                try:
                    await bot.send_message(chat_id=clean_id, text=menu_mesaji, parse_mode='HTML', disable_web_page_preview=True)
                    print(f"Mesaj gönderildi: {clean_id}")
                except Exception as e:
                    print(f"Hata ({clean_id}): {e}")
    else:
        print("😔 Bugünün menüsü ne dosyada ne sitede bulunamadı.")

if __name__ == "__main__":
    asyncio.run(main())

