import os
from datetime import date
from flask import Flask, render_template, request, jsonify, session
from google import genai
from tavily import TavilyClient
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "po_gpt_varsayilan_gizli_anahtar_2026")

ai_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

# Ücretsiz Kullanıcı Günlük Limitleri
LIMITLER = {
    "gorsel": 15,
    "video": 1,
    "muzik": 5
}

def kullanici_durumu_getir():
    bugun = str(date.today())
    if "tarih" not in session or session["tarih"] != bugun:
        session["tarih"] = bugun
        session["kullanim"] = {"gorsel": 0, "video": 0, "muzik": 0}
    if "is_plus" not in session:
        session["is_plus"] = False
    return session

@app.route("/")
def ana_sayfa():
    durum = kullanici_durumu_getir()
    return render_template("index.html", is_plus=durum["is_plus"], kullanim=durum["kullanim"], limitler=LIMITLER)

@app.route("/api/sor", methods=["POST"])
def sor():
    durum = kullanici_durumu_getir()
    veri = request.json
    mesaj = veri.get("mesaj", "")
    tur = veri.get("tur", "sohbet")

    # Kota Kontrolü (Plus değilse)
    if tur in LIMITLER and not durum["is_plus"]:
        if durum["kullanim"][tur] >= LIMITLER[tur]:
            return jsonify({
                "hata": True,
                "cevap": f"Günlük {tur} oluşturma hakkınız ({LIMITLER[tur]} adet) doldu. Sınırsız kullanım için PO GPT Plus'a (300 TL/Ay) geçin!"
            })

    # 1. CANLI WEB ARAMALI SOHBET
    if tur == "sohbet":
        arama = tavily.search(query=mesaj, search_depth="basic", max_results=3)
        kaynaklar = "\n".join([f"- {r['content']} (Kaynak: {r['url']})" for r in arama['results']])
        
        prompt = f"Sen PO GPT'sin. Güncel internet verilerini kullanarak Türkçe cevap ver.\nWeb Verileri:\n{kaynaklar}\n\nSoru: {mesaj}"
        yanit = ai_client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return jsonify({"hata": False, "cevap": yanit.text, "tur": "sohbet"})

    # 2. GÖRSEL OLUŞTURMA
    elif tur == "gorsel":
        durum["kullanim"]["gorsel"] += 1
        session.modified = True
        kalan = "Sınırsız" if durum["is_plus"] else LIMITLER["gorsel"] - durum["kullanim"]["gorsel"]
        return jsonify({
            "hata": False, 
            "cevap": f"'{mesaj}' istemi için görsel oluşturuldu! (Kalan hak: {kalan})",
            "medya_url": "https://placehold.co",
            "tur": "gorsel"
        })

    # 3. VİDEO OLUŞTURMA
    elif tur == "video":
        durum["kullanim"]["video"] += 1
        session.modified = True
        kalan = "Sınırsız" if durum["is_plus"] else LIMITLER["video"] - durum["kullanim"]["video"]
        return jsonify({
            "hata": False, 
            "cevap": f"'{mesaj}' istemi için video render edildi! (Kalan hak: {kalan})",
            "tur": "video"
        })

    # 4. MÜZİK OLUŞTURMA
    elif tur == "muzik":
        durum["kullanim"]["muzik"] += 1
        session.modified = True
        kalan = "Sınırsız" if durum["is_plus"] else LIMITLER["muzik"] - durum["kullanim"]["muzik"]
        return jsonify({
            "hata": False, 
            "cevap": f"'{mesaj}' istemi için müzik bestelendi! (Kalan hak: {kalan})",
            "tur": "muzik"
        })

@app.route("/api/plus-satin-al", methods=["POST"])
def plus_satin_al():
    session["is_plus"] = True
    session.modified = True
    return jsonify({"durum": "basarili", "mesaj": "PO GPT Plus üyeliğiniz (300 TL/Ay) aktif edildi! Tüm limitler kaldırıldı."})

if __name__ == "__main__":
    app.run(debug=True)
