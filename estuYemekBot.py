import asyncio
import requests
import pdfplumber
import datetime
from io import BytesIO
from bs4 import BeautifulSoup
from urllib.parse import unquote
from telegram import Bot
import os 

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

TARGET_URL = "https://saglikkulturspor.eskisehir.edu.tr/tr/Icerik/Detay/yemek-menusu-2"
BASE_DOMAIN = "https://saglikkulturspor.eskisehir.edu.tr"

def get_menu_data():
    try:
        # Haftasonu kontrolü
        if datetime.datetime.now().weekday() > 4: # 5=Cmt, 6=Paz
            return None 

        print(f"Site taranıyor: {TARGET_URL}")
        response = requests.get(TARGET_URL, verify=False)
        soup = BeautifulSoup(response.content, "html.parser")

        pdf_link = None
        aylar = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]
        su_an_ay = aylar[datetime.datetime.now().month - 1]

        for a in soup.find_all('a', href=True):
            raw_href = a['href']
            decoded_href = unquote(raw_href).lower()
            if decoded_href.endswith('.pdf'):
                if su_an_ay in decoded_href:
                    pdf_link = raw_href
                    break

        if not pdf_link:
            for a in soup.find_all('a', href=True):
                if a['href'].lower().endswith('.pdf'):
                    pdf_link = a['href']
                    break

        if not pdf_link:
            return "PDF Bulunamadı."

        if not pdf_link.startswith("http"):
            full_pdf_url = BASE_DOMAIN + pdf_link
        else:
            full_pdf_url = pdf_link

        print(f"PDF Okunuyor: {full_pdf_url}")
        pdf_response = requests.get(full_pdf_url, verify=False)

        with pdfplumber.open(BytesIO(pdf_response.content)) as pdf:
            bugun = datetime.datetime.now().strftime("%d.%m.%Y")

            sonuc_metni = f"📅 <b>Tarih:</b> {bugun}\n\n"
            menu_items = []

            for page in pdf.pages:
                tables = page.extract_tables()
                for table in tables:
                    target_col_index = -1
                    # 1. Tarihin olduğu sütunu bul
                    for row_idx, row in enumerate(table):
                        for col_idx, cell in enumerate(row):
                            if cell and bugun in str(cell):
                                target_col_index = col_idx
                                gun_adi = str(cell).replace(bugun, '').strip()
                                sonuc_metni += f"<i>{gun_adi}</i>\n"
                                break
                        if target_col_index != -1:
                            break

                    # 2. O sütundaki yemekleri çek
                    if target_col_index != -1:
                        for row in table:
                            try:
                                yemek = row[target_col_index]
                                
                                # --- FİLTRELEME ---
                                if yemek and bugun not in str(yemek) and len(str(yemek)) > 2:
                                    # YENİ KURAL: Eğer yemek isminde '*' varsa atla
                                    if "*" in str(yemek):
                                        continue
                                    
                                    yemek_temiz = str(yemek).replace('\n', ' ')
                                    menu_items.append(yemek_temiz)
                                # ------------------

                            except IndexError:
                                pass
                        break # Tablo bitti, döngüden çık
                if menu_items:
                    break # Sayfa bitti, döngüden çık

            if menu_items:
                for item in menu_items:
                    if "Miktar" not in item and "Kalori" not in item:
                        clean_item = item.replace("<", "").replace(">", "")
                        sonuc_metni += f"🍽 {clean_item}\n"
                return sonuc_metni + f"\n🔗 <a href='{full_pdf_url}'>Menü Linki</a>"
            else:
                return None

    except Exception as e:
        return f"Hata: {e}"

async def main():
    # Haftasonu kontrolü
    if datetime.datetime.now().weekday() > 4:
        print("Haftasonu, işlem iptal.")
        return

    # GitHub Secret'tan gelen ID listesini al
    ids_string = os.environ.get("TELEGRAM_CHAT_ID")
    
    if not ids_string:
        print("HATA: Chat ID listesi bulunamadı.")
        return

    # Listeyi ayır
    chat_ids = ids_string.split(',')

    print("Menü çekiliyor...")
    menu_text = get_menu_data() 

    if menu_text:
        bot = Bot(token=TOKEN)
        
        # Herkese sırayla gönder
        for chat_id in chat_ids:
            clean_id = chat_id.strip()
            try:
                print(f"Mesaj gönderiliyor: {clean_id}")
                await bot.send_message(chat_id=clean_id, text="🌞 <b>Günaydın! İşte bugünün menüsü:</b>", parse_mode='HTML')
                await bot.send_message(chat_id=clean_id, text=menu_text, parse_mode='HTML', disable_web_page_preview=True)
            except Exception as e:
                print(f"HATA - Bu ID'ye gönderilemedi ({clean_id}): {e}")
                
        print("Tüm gönderimler tamamlandı.")
    else:
        print("Menü bulunamadı.")

if __name__ == "__main__":
    if not TOKEN:
        print("HATA: Token bulunamadı.")
    else:
        asyncio.run(main())
