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
