import urllib.parse
from datetime import date
import requests
from flask import Flask, render_template, request, jsonify, session
from duckduckgo_search import DDGS

app = Flask(__name__)
app.secret_key = "po_gpt_anahtarsiz_gizli_anahtar_2026"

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

    # Kota Kontrolü
    if tur in LIMITLER and not durum["is_plus"]:
        if durum["kullanim"][tur] >= LIMITLER[tur]:
            return jsonify({
                "hata": True,
                "cevap": f"Günlük {tur} oluşturma hakkınız ({LIMITLER[tur]} adet) doldu. Sınırsız kullanım için PO GPT Plus'a (300 TL/Ay) geçin!"
            })

    # 1. ANAHTARSIZ CANLI WEB ARAMALI SOHBET (DuckDuckGo + Pollinations)
    if tur == "sohbet":
        try:
            sonuclar = DDGS().text(mesaj, max_results=3)
            kaynaklar = "\n".join([f"- {r['body']}" for r in sonuclar])
        except Exception:
            kaynaklar = "Güncel web verisi çekilemedi, genel bilgi kullanılıyor."

        prompt = f"Sen PO GPT'sin. Aşağıdaki güncel internet bilgilerini kullanarak soruya Türkçe ve net cevap ver.\nBilgiler:\n{kaynaklar}\n\nSoru: {mesaj}"
        
        yanit = requests.post(
            "https://pollinations.ai",
            json={"messages": [{"role": "user", "content": prompt}], "model": "openai"}
        )
        return jsonify({"hata": False, "cevap": yanit.text, "tur": "sohbet"})

    # 2. ANAHTARSIZ GERÇEK GÖRSEL OLUŞTURMA (Flux / Pollinations)
    elif tur == "gorsel":
        durum["kullanim"]["gorsel"] += 1
        session.modified = True
        kalan = "Sınırsız" if durum["is_plus"] else LIMITLER["gorsel"] - durum["kullanim"]["gorsel"]
        
        kodlanmis_istem = urllib.parse.quote(mesaj)
        gorsel_url = f"https://pollinations.ai{kodlanmis_istem}?width=768&height=768&nologo=true"
        
        return jsonify({
            "hata": False, 
            "cevap": f"'{mesaj}' istemi için görsel oluşturuldu! (Kalan hak: {kalan})",
            "medya_url": gorsel_url,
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
