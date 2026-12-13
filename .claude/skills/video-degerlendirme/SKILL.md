---
name: video-degerlendirme
description: Bitmiş bir dikey Short videoyu (9:16, 30-65 sn) 10 kriterlik katı bir rubrikle 10 üzerinden puanlar; her eksik için zaman damgalı kanıt ve somut düzeltme talimatı verir. Teknik ölçümleri (çözünürlük, fps, kodek, LUFS, siyah/donuk kare, sessizlik, kesmeler, konuşma hızı) script ile yapar, görsel ve anlatı kriterlerini kareleri tek tek inceleyerek puanlar. "Videoyu değerlendir", "videoyu puanla", "10 üzerinden kaç", "video değerlendirme", "revize listesi çıkar" isteklerinde ve asansör stili videoların üret-puanla-revize et döngüsünde kullan.
---

# Video değerlendirme (10 üzerinden, katı)

Bu skill bir videoyu **yapan kişinin gözüyle değil, acımasız bir izleyicinin ve editörün gözüyle** puanlar. Amaç puanı yüksek çıkarmak değil, videoyu gerçekten 10/10'a getirecek eksikleri bulmaktır.

## Temel kurallar

- **Puan kanıta dayanır.** Her kriterde verilen puanın yanında en az bir kanıt olmalı: zaman damgası (`12.4 sn`), kare dosyası (`kareler/t012.00.jpg`) veya `olcum.json`'daki bir sayı. Kanıtı olmayan tam puan verilmez.
- **Şüphede düşük puan.** Bir kriterin tam karşılandığından emin değilsen 0.5 ver.
- **10/10 yalnızca on kriterin onu da tam (1.0) ise verilir.** 9.5 yuvarlanıp 10 yapılmaz.
- **Önceki turdan etkilenme.** Revize edilmiş bir videoyu puanlarken önceki puanı görmezden gel; videoyu sıfırdan izliyormuş gibi değerlendir. Önceki turun eksiklerinin giderilip giderilmediğini AYRICA kontrol et ama yeni eksik aramayı bırakma.
- **Ölçütü gevşetme.** Revizyon turu arttıkça eşikler değişmez. "Yeterince iyi" bir gerekçe değildir.
- **Stil kaynağı:** Video bir stil skill'iyle (ör. `asansor-stili`) üretildiyse, o skill'in `SKILL.md`'sini ve varsa stil kitabını oku; kriter 7 o kurallara göre puanlanır. Stil skill'inin kuralı bu rubrikle çelişirse stil skill'i kazanır (ör. farklı süre aralığı).

## Adımlar

1. **Ölç.** Video klasöründe:
   ```bash
   python <bu-skill>/scripts/olcum.py final.mp4 degerlendirme_tur<N>/ --kare-araligi 1 --metin
   ```
   - `--metin` için `pip install faster-whisper` gerekir (ilk çalıştırmada model iner). Kurulamıyorsa senaryo metnini (`SCRIPT.md`) ve varsa `words.json`'u kullan.
   - Script `olcum.json`, saniyede bir kare (`kareler/`, dosya adı zaman damgasıdır), ilk 3 saniyeden 6 kare (`ilk3sn/`) ve 4x3 kontak sayfaları (`kontak_*.jpg`) üretir. Kontak sayfası k, `kareler/` içindeki 12(k-1)+1 ... 12k. kareleri soldan sağa, yukarıdan aşağı sırayla gösterir; bir sorunun zamanını kesinleştirmek için o tek kareyi aç.
2. **Otomatik bulguları al.** `olcum.json` içindeki `otomatik_bulgular` listesindeki her madde ilgili kriterden puan düşürür (aşağıdaki tabloya bak).
3. **Bak.** Önce bütün kontak sayfalarını, sonra `ilk3sn/` karelerinin hepsini, sonra şüpheli her anın tek karesini Read ile aç. Sahne kesmelerinin (`sahne_kesmeleri`) her birinin önü ve arkasındaki kareye bak. Metni (`metin.json` veya senaryo) baştan sona oku.
4. **Puanla.** Aşağıdaki 10 kriterin her birine 0, 0.5 veya 1 ver.
5. **Raporla** (format en altta). Rapor video klasöründeki `degerlendirme.md`'ye tur numarasıyla EKLENİR (eski turlar silinmez).

## Rubrik

| # | Kriter | 1.0 (tam) | 0.5 | 0 |
|---|---|---|---|---|
| 1 | **Teknik** | 1080x1920, 30/60 fps, h264 + yuv420p, aac ses, süre stil aralığında (yoksa 30-65 sn); siyah veya donuk kare yok | Tek küçük sapma (ör. 0.2 sn donuk an) | Yanlış çözünürlük/oran, ses yok, birden fazla sapma |
| 2 | **Ses** | -14 ±1 LUFS, tepe < -1 dBTP; ses net, cızırtı/kırpılma yok; müzik sesi bastırmıyor; ölü sessizlik yok | Seviye ±2 LUFS içinde veya tek kısa sorun | Anlaşılmayan konuşma, kırpılma, uzun sessizlik |
| 3 | **Hook (0-3 sn)** | 0. karede hikâyenin ana nesnesi/aksiyonu var; ilk cümle bir paradoks veya merak boşluğu açıyor; ilk 3 sn'de en az 3 farklı görüntü | Merak var ama görüntü statik ya da geç başlıyor | Logo, boş sahne, yavaş giriş, "merhaba" tarzı açılış |
| 4 | **Hikâye ve senaryo** | Tek net fikir; kurulum → itiraz/çatışma → 2-3 adım tırmanış → gündelik benzetmeyle mekanizma → tek cümlelik vurucu bitiş; bilgiler doğru, gereksiz cümle yok | Yapı var ama bir halka zayıf veya bir cümle fazla | Dağınık, ne anlattığı belirsiz, yanlış bilgi |
| 5 | **Tempo ve kurgu** | Türkçede 2.4-2.9 kelime/sn; hiçbir çekim 3 sn'den uzun durağan değil; görsel değişimler söze oturuyor | Bir yerde sarkma veya aşırı hızlanma | Sürekli sarkan veya yetişilemeyen tempo |
| 6 | **Görsel kalite** | Her karede net odak noktası; ışığın kaynağı belli, gölgeler gerçek; renk paletinde sıcak-soğuk dengesi; bozulma, titreme, z-fighting, kırpılmış karakter yok | Birkaç karede küçük kusur | Göze batan artefakt, düz/ucuz ışık, okunmayan kompozisyon |
| 7 | **Stil uyumu** | Stil skill'inin TÜM kuralları karşılanıyor (her kuralı tek tek kontrol et ve listede işaretle) | 1-2 küçük kural ihlali | Videonun genelinde stilden sapma |
| 8 | **Altyazı / yazı** | Sözle kare kare senkron; yazım hatası yok; Türkçe karakterler doğru; yüzleri ve ana nesneyi kapatmıyor; üst %10 ve alt %20 güvenli alanın içinde; her karede okunur | Tek senkron kayması veya tek yazım hatası | Senkron yok, okunmuyor, yüz kapatıyor |
| 9 | **Hareket ve animasyon** | Kamera hiç tam durmuyor ama sarsmıyor; karakter hareketleri ve ağız sözle uyumlu; geçişler (whip/zoom) temiz; el-nesne temasları gerçek | Bir geçiş veya senkron kusuru | Takılma, kopukluk, ses-görüntü kayması |
| 10 | **Bitiş ve izlenebilirlik** | Son cümle tatmin edici bir vuruş; video gerektiğinde başa sarıp döngüye giriyor; sonda boş bekleme yok; baştan sona "kaydırıp geçme" anı yok | Bitiş zayıf veya tek bir sıkıcı an | Ani kesilme, uzun kapanış, sıkıcı bölümler |

**Otomatik bulguların karşılığı:** çözünürlük/fps/kodek/süre/siyah/donuk → kriter 1; LUFS/tepe/sessizlik → kriter 2; konuşma hızı → kriter 5. Kriterin otomatik bulgusu varsa o kriter 1.0 alamaz.

## Rapor formatı

```markdown
## Tur <N> — <tarih saat> — PUAN: <toplam>/10

| # | Kriter | Puan | Kanıt |
|---|---|---|---|
| 1 | Teknik | 1 | olcum.json: 1080x1920, 30 fps, h264/yuv420p, 41.2 sn |
| ... |

### Önceki turun eksikleri
- [x] <giderilen eksik>
- [ ] <hâlâ duran eksik> — kanıt

### Düzeltilecekler (öncelik sırasıyla)
1. **<kriter #>, <zaman>**: <ne yanlış> → <tam olarak ne yapılmalı: hangi dosya, hangi parametre, hangi değer>
2. ...

### Karar
<10/10 ise: "10/10 — yayına hazır." Değilse: "Revize gerekli: <kaç madde>.">
```

Düzeltme talimatları uygulanabilir olmalı: "ışığı iyileştir" değil, "3. sahnede anahtar ışık yok; pencereye SpotLight ekle, kontrast 0.57'nin üstüne çıksın" gibi.

Son satırda yalnızca puanı makine-okunur biçimde ver: `PUAN=<toplam>`
