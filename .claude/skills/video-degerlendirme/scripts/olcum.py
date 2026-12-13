#!/usr/bin/env python3
"""Bir videonun ölçülebilir yanlarını çıkarır: teknik bilgiler, ses seviyesi,
siyah / donuk kareler, sessizlikler, sahne kesmeleri, kareler ve kontak
sayfaları. İsteğe bağlı olarak (faster-whisper kuruluysa) konuşmayı yazıya döker.

Kullanım:
    python olcum.py VIDEO.mp4 CIKTI_KLASORU [--kare-araligi 1.0] [--metin]

Çıktı:
    CIKTI_KLASORU/olcum.json        tüm sayılar ve otomatik bulgular
    CIKTI_KLASORU/kareler/*.jpg     her N saniyede bir kare (zaman damgalı ad)
    CIKTI_KLASORU/ilk3sn/*.jpg      ilk 3 saniyeden 6 kare (hook kontrolü)
    CIKTI_KLASORU/kontak_*.jpg      4x3 kontak sayfaları
    CIKTI_KLASORU/metin.json        (--metin ile) kelime zamanlı döküm
"""
import argparse
import json
import os
import re
import subprocess
import sys


def calistir(komut):
    return subprocess.run(komut, capture_output=True, text=True)


def ffprobe(video):
    r = calistir(["ffprobe", "-v", "error", "-print_format", "json",
                  "-show_format", "-show_streams", video])
    if r.returncode != 0:
        sys.exit(f"ffprobe okuyamadı: {r.stderr.strip()}")
    return json.loads(r.stdout)


def kesir(s):
    try:
        a, b = s.split("/")
        return float(a) / float(b) if float(b) else 0.0
    except Exception:
        return float(s or 0)


def ses_seviyesi(video):
    r = calistir(["ffmpeg", "-hide_banner", "-nostats", "-i", video,
                  "-af", "ebur128=peak=true", "-f", "null", "-"])
    txt = r.stderr
    ozet = txt[txt.rfind("Summary:"):] if "Summary:" in txt else ""
    def bul(desen):
        m = re.search(desen, ozet)
        return float(m.group(1)) if m else None
    return {
        "entegre_lufs": bul(r"I:\s+(-?[\d.]+) LUFS"),
        "lra_lu": bul(r"LRA:\s+(-?[\d.]+) LU"),
        "gercek_tepe_dbtp": bul(r"Peak:\s+(-?[\d.]+) dBFS"),
    }


def araliklar(stderr, bas, son):
    out, acik = [], None
    for satir in stderr.splitlines():
        m = re.search(bas + r"[:\s]+(-?[\d.]+)", satir)
        if m:
            acik = float(m.group(1))
        m = re.search(son + r"[:\s]+(-?[\d.]+)", satir)
        if m and acik is not None:
            out.append([round(acik, 2), round(float(m.group(1)), 2)])
            acik = None
    return out


def siyah_kareler(video):
    r = calistir(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-vf",
                  "blackdetect=d=0.1:pix_th=0.06", "-an", "-f", "null", "-"])
    return araliklar(r.stderr, "black_start", "black_end")


def donuk_kareler(video):
    r = calistir(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-vf",
                  "freezedetect=n=0.002:d=0.6", "-an", "-f", "null", "-"])
    return araliklar(r.stderr, "freeze_start", "freeze_end")


def sessizlikler(video):
    r = calistir(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-af",
                  "silencedetect=noise=-40dB:d=0.6", "-vn", "-f", "null", "-"])
    return araliklar(r.stderr, "silence_start", "silence_end")


def sahne_kesmeleri(video):
    r = calistir(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-vf",
                  "select='gt(scene,0.35)',showinfo", "-an", "-f", "null", "-"])
    return [round(float(m), 2) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def kareleri_cikar(video, klasor, sure, aralik):
    os.makedirs(os.path.join(klasor, "kareler"), exist_ok=True)
    os.makedirs(os.path.join(klasor, "ilk3sn"), exist_ok=True)
    dosyalar = []
    t = 0.0
    while t < sure:
        ad = os.path.join(klasor, "kareler", f"t{t:06.2f}.jpg")
        calistir(["ffmpeg", "-hide_banner", "-y", "-ss", f"{t:.3f}", "-i", video,
                  "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", ad])
        if os.path.exists(ad):
            dosyalar.append(ad)
        t += aralik
    for t in [0.0, 0.5, 1.0, 1.5, 2.2, 2.9]:
        if t < sure:
            calistir(["ffmpeg", "-hide_banner", "-y", "-ss", f"{t:.3f}", "-i", video,
                      "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3",
                      os.path.join(klasor, "ilk3sn", f"t{t:04.1f}.jpg")])
    # 4x3 kontak sayfaları (her sayfa 12 kare)
    for i in range(0, len(dosyalar), 12):
        grup = dosyalar[i:i + 12]
        liste = os.path.join(klasor, f"_liste_{i}.txt")
        with open(liste, "w") as f:
            for d in grup:
                f.write(f"file '{os.path.abspath(d)}'\n")
        calistir(["ffmpeg", "-hide_banner", "-y", "-f", "concat", "-safe", "0",
                  "-i", liste, "-vf", "scale=270:-2,tile=4x3", "-frames:v", "1",
                  os.path.join(klasor, f"kontak_{i // 12 + 1:02d}.jpg")])
        os.remove(liste)
    return len(dosyalar)


def metne_dok(video, klasor):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {"hata": "faster-whisper kurulu değil (pip install faster-whisper)"}
    model = WhisperModel("small", device="cpu", compute_type="int8")
    parcalar, bilgi = model.transcribe(video, word_timestamps=True)
    kelimeler, metin = [], []
    for p in parcalar:
        metin.append(p.text.strip())
        for w in p.words or []:
            kelimeler.append({"k": w.word.strip(), "bas": round(w.start, 2),
                              "son": round(w.end, 2)})
    sonuc = {"dil": bilgi.language, "metin": " ".join(metin), "kelimeler": kelimeler}
    with open(os.path.join(klasor, "metin.json"), "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=1)
    return {"dil": sonuc["dil"], "kelime_sayisi": len(kelimeler), "metin": sonuc["metin"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("klasor")
    ap.add_argument("--kare-araligi", type=float, default=1.0)
    ap.add_argument("--metin", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.klasor, exist_ok=True)

    bilgi = ffprobe(a.video)
    v = next((s for s in bilgi["streams"] if s["codec_type"] == "video"), None)
    s = next((s for s in bilgi["streams"] if s["codec_type"] == "audio"), None)
    sure = float(bilgi["format"].get("duration", 0))
    teknik = {
        "sure_sn": round(sure, 2),
        "boyut_mb": round(int(bilgi["format"].get("size", 0)) / 1e6, 2),
        "genislik": v and v.get("width"),
        "yukseklik": v and v.get("height"),
        "fps": v and round(kesir(v.get("avg_frame_rate", "0")), 2),
        "video_codec": v and v.get("codec_name"),
        "piksel_format": v and v.get("pix_fmt"),
        "video_bitrate_kbps": v and v.get("bit_rate") and round(int(v["bit_rate"]) / 1000),
        "ses_var": s is not None,
        "ses_codec": s and s.get("codec_name"),
        "ses_ornekleme": s and s.get("sample_rate"),
    }
    olc = {
        "video": os.path.abspath(a.video),
        "teknik": teknik,
        "ses": ses_seviyesi(a.video) if s else None,
        "siyah_araliklar": siyah_kareler(a.video),
        "donuk_araliklar": donuk_kareler(a.video),
        "sessiz_araliklar": sessizlikler(a.video) if s else [],
        "sahne_kesmeleri": sahne_kesmeleri(a.video),
    }
    olc["kare_sayisi"] = kareleri_cikar(a.video, a.klasor, sure, a.kare_araligi)
    if a.metin and s:
        olc["metin"] = metne_dok(a.video, a.klasor)

    # Otomatik bulgular: rubrikteki ölçülebilir eşikler
    b = []
    t = teknik
    if (t["genislik"], t["yukseklik"]) != (1080, 1920):
        b.append(f"Çözünürlük {t['genislik']}x{t['yukseklik']}; 1080x1920 olmalı.")
    if t["fps"] and not (29.5 <= t["fps"] <= 60.5):
        b.append(f"FPS {t['fps']}; 30 veya 60 olmalı.")
    if t["video_codec"] != "h264" or t["piksel_format"] != "yuv420p":
        b.append(f"Kodek {t['video_codec']}/{t['piksel_format']}; h264/yuv420p olmalı.")
    if not t["ses_var"]:
        b.append("Ses kanalı yok.")
    elif t["ses_codec"] != "aac":
        b.append(f"Ses kodeği {t['ses_codec']}; aac olmalı.")
    if not (30 <= sure <= 65):
        b.append(f"Süre {sure:.1f} sn; 30-65 sn aralığında olmalı.")
    ses = olc["ses"] or {}
    if ses.get("entegre_lufs") is not None and not (-15.0 <= ses["entegre_lufs"] <= -13.0):
        b.append(f"Ses seviyesi {ses['entegre_lufs']} LUFS; -14 ±1 olmalı.")
    if ses.get("gercek_tepe_dbtp") is not None and ses["gercek_tepe_dbtp"] > -1.0:
        b.append(f"Tepe {ses['gercek_tepe_dbtp']} dBTP; -1'in altında olmalı (kırpılma riski).")
    for x in olc["siyah_araliklar"]:
        b.append(f"Siyah kare: {x[0]}-{x[1]} sn.")
    for x in olc["donuk_araliklar"]:
        b.append(f"Donuk görüntü (kamera/hareket durmuş): {x[0]}-{x[1]} sn.")
    for x in olc["sessiz_araliklar"]:
        if x[0] > 0.3 and x[1] < sure - 0.3:
            b.append(f"Ölü sessizlik: {x[0]}-{x[1]} sn.")
    if "metin" in olc and "kelime_sayisi" in olc["metin"] and sure:
        hiz = olc["metin"]["kelime_sayisi"] / sure
        olc["konusma_hizi_kelime_sn"] = round(hiz, 2)
        if olc["metin"].get("dil") == "tr" and not (2.2 <= hiz <= 3.1):
            b.append(f"Konuşma hızı {hiz:.2f} kelime/sn; Türkçe için 2.4-2.9 hedef.")
    olc["otomatik_bulgular"] = b

    with open(os.path.join(a.klasor, "olcum.json"), "w", encoding="utf-8") as f:
        json.dump(olc, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: olc[k] for k in ("teknik", "ses", "otomatik_bulgular")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
