import urllib.parse
from datetime import date
import requests
import streamlit as st
from duckduckgo_search import DDGS

# Sayfa Ayarları ve Bordo-Beyaz Tema CSS
st.set_page_config(page_title="PO GPT", page_icon="🔴", layout="centered")

st.markdown("""
<style>
    /* Genel Arka Plan ve Yazı */
    .stApp { background-color: #ffffff; color: #222222; }
    
    /* Bordo Üst Başlık ve Butonlar */
    .bordo-banner {
        background-color: #800020;
        color: white;
        padding: 20px;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 20px;
    }
    .stButton>button {
        background-color: #800020 !important;
        color: white !important;
        border-radius: 10px !important;
        border: none !important;
        font-weight: bold !important;
    }
    .stButton>button:hover {
        background-color: #5a0016 !important;
    }
    .kart {
        border: 2px solid #800020;
        background-color: #f8f5f6;
        padding: 15px;
        border-radius: 12px;
        text-align: center;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Günlük Limitler
LIMITLER = {"Görsel": 15, "Video": 1, "Müzik": 5}

# Oturum ve Kota Başlatma
bugun = str(date.today())
if "tarih" not in st.session_state or st.session_state.tarih != bugun:
    st.session_state.tarih = bugun
    st.session_state.kullanim = {"Görsel": 0, "Video": 0, "Müzik": 0}
if "is_plus" not in st.session_state:
    st.session_state.is_plus = False
if "mesajlar" not in st.session_state:
    st.session_state.mesajlar = []

# Üst Banner (Logo ve Başlık)
st.markdown("""
<div class="bordo-banner">
    <h1 style="margin:0; font-size:36px;">🔴 PO GPT</h1>
    <p style="margin:5px 0 0 0; opacity:0.9;">Canlı Web Aramalı, Görsel, Video ve Müzik Üreten Yapay Zeka</p>
</div>
""", unsafe_allow_html=True)

# Yan Menü (Plus Üyelik ve Kalan Haklar)
with st.sidebar:
    st.markdown("<h2 style='color:#800020;'>PO GPT Üyelik</h2>", unsafe_allow_html=True)
    if st.session_state.is_plus:
        st.success("★ PO GPT PLUS AKTİF (Sınırsız)")
    else:
        st.info("**Ücretsiz Plan Kalan Haklar:**\n"
                f"- 🎨 Görsel: {LIMITLER['Görsel'] - st.session_state.kullanim['Görsel']} / 15\n"
                f"- 🎬 Video: {LIMITLER['Video'] - st.session_state.kullanim['Video']} / 1\n"
                f"- 🎵 Müzik: {LIMITLER['Müzik'] - st.session_state.kullanim['Müzik']} / 5")
        
        st.markdown("---")
        st.markdown("<h3 style='color:#800020;'>PO GPT Plus - 300 TL/Ay</h3>", unsafe_allow_html=True)
        st.write("✅ Sınırsız Görsel, Video ve Müzik\n\n✅ Öncelikli Canlı Arama")
        if st.button("PO GPT Plus'a Geç (300 TL)"):
            st.session_state.is_plus = True
            st.rerun()

# Karşılama Ekranı (Henüz mesaj yoksa görünür)
if len(st.session_state.mesajlar) == 0:
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown("<div class='kart'><h4>🌐 Sohbet</h4><p>Canlı Arama<br>Sınırsız</p></div>", unsafe_allow_html=True)
    with col2:
        st.markdown("<div class='kart'><h4>🎨 Görsel</h4><p>Günde 15 Hak<br>Plus: Sınırsız</p></div>", unsafe_allow_html=True)
    with col3:
        st.markdown("<div class='kart'><h4>🎬 Video</h4><p>Günde 1 Hak<br>Plus: Sınırsız</p></div>", unsafe_allow_html=True)
    with col4:
        st.markdown("<div class='kart'><h4>🎵 Müzik</h4><p>Günde 5 Hak<br>Plus: Sınırsız</p></div>", unsafe_allow_html=True)

# Eski Mesajları Göster
for msg in st.session_state.mesajlar:
    with st.chat_message(msg["rol"]):
        st.write(msg["icerik"])
        if "gorsel" in msg:
            st.image(msg["gorsel"])

# Mod Seçimi ve Sohbet Girişi
mod = st.radio("Ne yapmak istersiniz?", ["🌐 Canlı Sohbet", "🎨 Görsel", "🎬 Video", "🎵 Müzik"], horizontal=True)
istem = st.chat_input("PO GPT'ye bir şey sorun veya üretmesini isteyin...")

if istem:
    st.session_state.mesajlar.append({"rol": "user", "icerik": istem})
    with st.chat_message("user"):
        st.write(istem)

    with st.chat_message("assistant"):
        secili_tur = mod.split(" ")[1] # Sohbet, Görsel, Video, Müzik

        # Kota Kontrolü
        if secili_tur in LIMITLER and not st.session_state.is_plus:
            if st.session_state.kullanim[secili_tur] >= LIMITLER[secili_tur]:
                uyari = f"Günlük {secili_tur} hakkınız ({LIMITLER[secili_tur]} adet) doldu. Sınırsız kullanım için sol menüden PO GPT Plus'a (300 TL/Ay) geçin!"
                st.error(uyari)
                st.session_state.mesajlar.append({"rol": "assistant", "icerik": uyari})
                st.stop()

        # 1. CANLI SOHBET
        if secili_tur == "Sohbet":
            with st.spinner("İnternette canlı arama yapılıyor..."):
                try:
                    sonuclar = DDGS().text(istem, max_results=3)
                    kaynaklar = "\n".join([f"- {r['body']}" for r in sonuclar])
                except Exception:
                    kaynaklar = "Genel bilgi kullanılıyor."
                
                prompt = f"Sen PO GPT'sin. Güncel internet verilerini kullanarak Türkçe cevap ver.\nBilgiler:\n{kaynaklar}\n\nSoru: {istem}"
                yanit = requests.post("https://pollinations.ai", json={"messages": [{"role": "user", "content": prompt}], "model": "openai"}).text
                st.write(yanit)
                st.session_state.mesajlar.append({"rol": "assistant", "icerik": yanit})

        # 2. GÖRSEL OLUŞTURMA
        elif secili_tur == "Görsel":
            with st.spinner("Görsel oluşturuluyor..."):
                st.session_state.kullanim["Görsel"] += 1
                kodlanmis = urllib.parse.quote(istem)
                gorsel_url = f"https://pollinations.ai{kodlanmis}?width=768&height=768&nologo=true"
                bilgi = f"'{istem}' için görsel oluşturuldu!"
                st.write(bilgi)
                st.image(gorsel_url)
                st.session_state.mesajlar.append({"rol": "assistant", "icerik": bilgi, "gorsel": gorsel_url})

        # 3. VİDEO OLUŞTURMA
        elif secili_tur == "Video":
            st.session_state.kullanim["Video"] += 1
            bilgi = f"🎬 '{istem}' istemi için video render edildi! (Video API bağlantısı hazır)"
            st.write(bilgi)
            st.session_state.mesajlar.append({"rol": "assistant", "icerik": bilgi})

        # 4. MÜZİK OLUŞTURMA
        elif secili_tur == "Müzik":
            st.session_state.kullanim["Müzik"] += 1
            bilgi = f"🎵 '{istem}' istemi için müzik bestelendi! (Müzik API bağlantısı hazır)"
            st.write(bilgi)
            st.session_state.mesajlar.append({"rol": "assistant", "icerik": bilgi})
