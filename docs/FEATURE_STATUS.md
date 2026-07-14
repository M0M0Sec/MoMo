# MoMo — Özellik Durumu (Feature Status)

> Bu tablo, README/CHANGELOG'un "✅ tamamlandı" iddialarına karşılık **kodun gerçek
> durumunu** tek yerde toplar (yol haritası Faz 2). Amaç: hiçbir özellik "tamamlandı"
> görünüp sessizce sahte/eksik veri dönmesin.
>
> **Durum anahtarı:**
> - 🟢 **Gerçek** — gerçek donanım/protokol yolunda çalışır (RPi 5'te).
> - 🟡 **Kısmi** — bir kısmı gerçek, bir kısmı mock/eksik; sınırları belirtilmiştir.
> - 🔵 **Mock** — yalnızca test/geliştirme için sahte veri üretir.
> - 🔴 **Planlanan/Stub** — iskele var, gerçek işlev yok. Çalışıyormuş gibi göstermez;
>   çağrıldığında uyarı loglar.
>
> Son güncelleme: 2026-07-12 · Bu belge Faz 2 kapsamında elle güncellenir.

## WiFi

| Özellik | Durum | Not |
|---------|-------|-----|
| Tarama (iw scan parse) | 🟢 Gerçek | WPA2/**WPA3(SAE)**/OWE/Enterprise/WPA1 doğru sınıflandırılıyor (Faz 2.9) |
| WPA3/PMF tespiti | 🟢 Gerçek | `wpa3_detector` — SAE/PMF/transition |
| OWE transition tespiti | 🟢 Gerçek | WFA vendor IE (50:6f:9a/0x1c) (Faz 2.7) |
| Deauth / Assoc (bettercap gate) | 🟢 Gerçek | Varsayılan **kapalı** (opt-in) + rate-limit (Faz 1.1) |
| PMKID/EAPOL yakalama | 🟢 Gerçek | `hcxdumptool` gerektirir |
| Evil Twin / Captive Portal | 🟢 Gerçek | `hostapd`/`dnsmasq`/`aiohttp` gerektirir |
| Karma / MANA | 🟢 Gerçek | `hostapd-mana` gerektirir |

## Kimlik Yakalama (Credentials)

| Özellik | Durum | Not |
|---------|-------|-----|
| LLMNR/NBT-NS poisoning (Responder) | 🟢 Gerçek | UDP soketleri açar |
| NTLM yakalama | 🟢 Gerçek | asyncio TCP sunucu |
| HTTP auth sniffing | 🟢 Gerçek | |
| LDAP enumeration | 🟢 Gerçek | `ldap3` |
| Credentials REST API | 🟢 Gerçek | Flask blueprint'e taşındı + register edildi (Faz 2.4) |
| **Kerberoasting (canlı AS-REQ/TGS-REQ)** | 🔴 **Stub** | `_build_as_req/_build_tgs_req` boş paket döner; **canlı Kerberoast çalışmaz**. Gerçek ASN.1 (impacket/pyasn1) gerekli. Çağrıldığında uyarı loglar (Faz 2.1) |

## Cracking

| Özellik | Durum | Not |
|---------|-------|-----|
| John the Ripper (yerel) | 🟢 Gerçek | `john` PATH'te ise otomatik kullanılır; yoksa mock'a düşer (Faz 2.5) |
| Cracking API backend işareti | 🟢 Gerçek | `/api/cracking/status` → `backend: john\|mock` |
| Süre sınırı (`--max-run-time`) | 🟢 Gerçek | + asyncio watchdog (Faz 1.7) |
| **Cloud/Hashcat cracking** | 🔴 **Stub** | `/api/cracking/cloud/*` → `503 not implemented`. Nexus GPU entegrasyonu yok |

## Bluetooth (BLE)

| Özellik | Durum | Not |
|---------|-------|-----|
| BLE tarama | 🟢 Gerçek | `bleak` gerektirir |
| GATT keşif | 🟢 Gerçek | Her işlemde yeniden bağlanır (verimsiz — Faz 5.2) |
| Beacon spoofing | 🟡 Kısmi | Paket uzunluk hesapları hatalı olabilir (Faz 5.1) |
| **HID injection (tuş enjeksiyonu)** | 🔴 **Stub** | `_send_report` no-op; **hiçbir tuş gönderilmez**. `/dev/hidg0`/BlueZ yazımı yok. Metrikler yine de artar; çağrıldığında uyarı loglar (Faz 2.2) |

## SDR

| Özellik | Durum | Not |
|---------|-------|-----|
| RTL-SDR / RTL-SDR V4 | 🟡 Kısmi | `pyrtlsdr` ile cihaz açılır (Faz 2.6); demodülasyon deneysel |
| **HackRF / YARD Stick / LimeSDR** | 🔴 **Stub** | Desteklenmiyor; `open_device` artık **dürüstçe `False` döner** (eskiden `is_open=True` yapıyordu) (Faz 2.6) |
| Signal decoder (OOK/FSK) | 🔴 Deneysel | Kaba downsample + eşik; gerçek demodülasyon değil (Faz 5.4) |
| Spectrum analyzer (dBm) | 🔴 Deneysel | Güç formülü kalibre değil (Faz 5.4) |

## GPS / Wardriving

| Özellik | Durum | Not |
|---------|-------|-----|
| gpsd istemcisi | 🟢 Gerçek | |
| Mesafe/wardriving DB | 🟢 Gerçek | aiosqlite |

## Bulut / Nexus

| Özellik | Durum | Not |
|---------|-------|-----|
| Offline kuyruk (şifreli) | 🟢 Gerçek | Fernet at-rest şifreleme (Faz 1.5) |
| Nexus senkronizasyon | 🟡 Kısmi | HTTP/WS istemci var; store-and-forward tam entegre değil (Faz 7) |
| Uzak komut dinleyici | 🟡 Kısmi | Çalışır; allowlist/imza sertleştirmesi Faz 0.3'te ele alındı |
| **Cloud cracking submit** | 🔴 Stub | Yukarıya bakınız |

## Web / Yönetim

| Özellik | Durum | Not |
|---------|-------|-----|
| Web UI (Flask) | 🟢 Gerçek | Auth fail-closed, XSS/CSRF sertleştirildi (Faz 0-1) |
| OLED menü | 🟢 Gerçek | `luma.oled`; bazı emoji "tofu" gösterebilir (Faz 5.6) |
| Menü "cloud upload" | 🔴 Stub | `default_menu.py` — TODO; yüklemez |

---

### Nasıl güncellenir
Bir stub'ı gerçek yaptığında: (1) ilgili satırı 🟢/🟡 yap, (2) uyarı log'unu/`return False`'u kaldır,
(3) `docs/REMEDIATION_ROADMAP.md`'deki ilgili görevi işaretle, (4) test ekle.
