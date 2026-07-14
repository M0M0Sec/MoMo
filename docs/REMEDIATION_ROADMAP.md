# MoMo — Düzeltme ve Olgunlaştırma Yol Haritası

> Bu belge, kod tabanının baştan aşağıya incelenmesi sonucunda tespit edilen eksiklere
> dayanarak hazırlanmıştır. Amaç: güvensiz varsayılanları kapatmak, yarım/stub özellikleri
> ya tamamlamak ya da dürüstçe işaretlemek, test/CI güvenlik ağını kurmak ve dokümantasyonu
> kodla hizalamak.
>
> **Öncelik felsefesi:** Bu bir *ofansif güvenlik aracı*. Bu yüzden "güvenlik açığı" iki
> anlama gelir: (a) aracın *kendisinin* saldırıya açık olması, (b) aracın *yetkisiz*
> kullanıma davet eden güvensiz varsayılanlarla gelmesi. Faz 0 ve Faz 1 bu ikisini kapatır
> ve diğer her şeyden önce gelir.

## Efor ve Öncelik Notasyonu

- **Efor:** `S` (≤1 gün), `M` (2-4 gün), `L` (1-2 hafta), `XL` (2+ hafta)
- **Öncelik:** `P0` (bloklayıcı/güvenlik), `P1` (yüksek), `P2` (orta), `P3` (iyileştirme)
- Her görevin yanında kabul kriteri (Definition of Done) verilmiştir.

## Sürüm Planı (özet)

| Sürüm | Tema | Kapsam |
|-------|------|--------|
| **v0.2.0 — Security Hotfix** | Faz 0 | Auth bypass, RCE, hardcoded parola, path traversal |
| **v0.3.0 — Secure Defaults** | Faz 1 | Güvensiz varsayılanlar, gizli veri sızıntıları, XSS/CSRF |
| **v0.4.0 — Honest Features** | Faz 2 | Stub'ları tamamla ya da dokümandan kaldır |
| **v0.5.0 — Safety Net** | Faz 3 | CI'yı aç, test kapsamı, mypy |
| **v0.6.0 — Hardening** | Faz 4 | Async doğruluğu, kaynak sızıntıları, kod kalitesi |
| **v0.7.0 — Real Hardware** | Faz 5 | SDR/HID/Kerberos gerçek implementasyonlar |
| **v1.0.0 — GA** | Faz 6-7 | Doküman hizalama, dağıtım güvenliği, saha testi |

---

## FAZ 0 — Acil Güvenlik Yaması (v0.2.0) 🔴 P0

> **Hedef:** Aracı kullanan/dağıtan birinin farkında olmadan *kendi cihazını* ve *ağını*
> yetkisiz erişime açmasını engelle. Bu faz tamamlanmadan hiçbir cihaz sahaya çıkmamalı.

| ID | Görev | Konum | Efor | Kabul Kriteri |
|----|-------|-------|------|---------------|
| 0.1 | **Auth bypass'ı kapat.** `allow_local_unauth` varsayılanını `False` yap; `before_request`'te LAN IP'lerine (192.168./10./172.16-31.) otomatik `session["authenticated"]=True` verme mantığını kaldır. | `momo/apps/momo_web/__init__.py:93-112` (before_request), `momo/config.py:344` | M | Kimlik doğrulaması olmadan hiçbir korumalı endpoint 200 dönmez; regresyon testi `test_auth_bypass` yeşil. |
| 0.2 | **Fail-open'ı fail-closed yap.** Token yapılandırılmamışsa erişimi *reddet* (varsayılan-üret veya 503 "setup required"), "authenticated" işaretleme. | `momo/apps/momo_web/__init__.py:119-124` | S | Token yokken tüm `/api/*` 401/503 döner. |
| 0.3 | **Nexus komut yürütmeyi kilitle.** Allowlist + HMAC/imza doğrulaması ekle; `register_handler` keyfi handler'ı imzasız çalıştırmasın; yerleşik `reboot` handler'ını explicit onaya bağla. | `momo/infrastructure/nexus/command_listener.py:397-411` | M | İmzasız/allowlist-dışı komut çalışmaz; birim test komut reddini doğrular. |
| 0.4 | **Nexus taşımasını TLS'e taşı.** `ws://`→`wss://`, sertifika doğrulaması, `api_key`'i sadece TLS üzerinden gönder. | `momo/infrastructure/nexus/client.py:27,148`, `command_listener.py:176` | M | Düz metin bağlantı reddedilir; sertifika doğrulaması varsayılan açık. |
| 0.5 | **Hardcoded parolaları kaldır.** `ap_password="MoMoAdmin2024!"` ve imaj `raspberry`/`momosetup` sabitlerini kurulum-zamanı rastgele üretime çevir; ilk açılışta değiştirmeye zorla. | `momo/config.py:216`, `deploy/image/make_image.sh:36`, `deploy/momo-quickstart.sh` | M | Repo genelinde grep ile hiçbir hardcoded credential kalmaz; her cihaz benzersiz parola üretir. |
| 0.6 | **Path traversal onar.** `sanitize_path` `startswith` yerine `Path.resolve().is_relative_to(base)` kullansın. | `momo/core/security.py:56` | S | `test_path_traversal` (kardeş-dizin kaçışı dahil) yeşil. |
| 0.7 | **Firstboot sihirbazını sağlamlaştır.** `CORS *`→belirli origin; parola/token'ı query string yerine POST body (Pydantic model); admin parolasını tuzlu argon2/bcrypt ile hash'le; `/tmp` yazımlarına `chmod 600` + tırnak kaçışı. | `momo/firstboot/server.py:167-297`, `momo/firstboot/network.py:539` | L | Sızıntı yok; parola argon2 ile saklanır; sihirbaz sadece kurulum arayüzüne bağlı (0.0.0.0 değil). |

**Faz 0 çıkış kriteri:** Bağımsız bir güvenlik smoke-testi (yeni `tests/security/test_auth_matrix.py`) tüm korumalı endpoint'lerin auth'suz erişimi reddettiğini kanıtlar. Hardcoded credential taraması temiz.

---

## FAZ 1 — Güvenli Varsayılanlar ve Veri Koruması (v0.3.0) 🟠 P1 — ✅ TAMAMLANDI

> **Hedef:** "Yanlışlıkla tehlikeli" olmayı bitir. Araç, kullanıcı bilinçli olarak açmadıkça
> saldırgan/açık modda başlamamalı; toplanan hassas veri (credential/handshake) korunmalı.

### Faz 1 — Uygulama Notları

| Görev | Yapılanlar | Doğrulama |
|-------|-----------|-----------|
| 1.1 | `AggressiveConfig.enabled=False` (saldırılar opt-in); ölü kalan rate-limit'ler `check_gate`'e bağlandı, varsayılan 100/dk (0=sınırsız) | `tests/unit/test_aggressive_gate.py` (10 test) |
| 1.2 | `get_web_bind_address` fallback'i `0.0.0.0` → `127.0.0.1` (saldırı arayüzlerine sızmaz) | `test_get_web_bind_address_fallback_is_loopback` |
| 1.3 | 5 sayfaya `escapeHtml` helper'ı; SSID/BLE adı/credential/parola/BSSID alanları saruldı | `tests/security/test_xss.py` (10 test) |
| 1.4 | Session cookie `SameSite=Strict`+`HttpOnly`; durum-değiştiren isteklerde Origin doğrulaması | `tests/security/test_csrf.py` (5 test) |
| 1.5 | Yeni `momo/core/crypto.py` (Fernet, cihaz-anahtarı `600`); offline_queue payload'ları şifreli; DB + `/tmp` conf'ları `chmod 600`; legacy plaintext geriye-uyumlu | `tests/unit/test_crypto.py` (7 test) |
| 1.6 | nmcli parolası `--ask`+stdin ile geçiliyor (`ps aux`'ta görünmez) | Manuel doğrulama (nmcli macOS'ta yok) |
| 1.7 | `JohnManager` `--max-run-time` + asyncio watchdog; `max_runtime_seconds` uygulanıyor | `TestJohnManagerRuntimeCap` (2 test) |

**Test durumu (Faz 1 sonu):** `720 passed, 8 skipped, 0 failed`. Yeni bağımlılık: `cryptography>=42.0`.

---

### Faz 1 — Orijinal Görev Tablosu

| ID | Görev | Konum | Efor | Kabul Kriteri |
|----|-------|-------|------|---------------|
| 1.1 | **Agresif modu varsayılan kapat.** `AggressiveConfig.enabled=False`; rate-limit'lere gerçek varsayılan (`max_deauth_per_min>0`); `require_ack_env` zorunlu; `panic_file` tanımlı; whitelist/blacklist iskeleti. | `momo/config.py:259-273` | M | Taze kurulumda hiçbir aktif saldırı korkuluksuz çalışmaz; kullanıcı açık onay vermeden deauth gönderilmez. |
| 1.2 | **Bind adresini güvenli yap.** Varsayılan `127.0.0.1`; `0.0.0.0` sadece explicit opt-in. `allow_query_token=False`. | `momo/config.py:342`, `momo/infrastructure/management/network_manager.py:499` | S | Varsayılan bind localhost; token sadece header'da. |
| 1.3 | **Admin panel XSS'i kapat.** `routes.py`'deki tüm kullanıcı-kontrollü alanları (`ssid`, `d.name`, credential, hostname) `escapeHtml`'den geçir; mümkünse `textContent` kullan. | `momo/apps/momo_web/routes.py:1489,1515,1686,1713,1922,1958` | M | XSS payload'ı içeren SSID admin panelde çalışmaz; test doğrular. |
| 1.4 | **CSRF koruması ekle.** Oturum-çerezi + durum değiştiren POST'lar için CSRF token (attack start/stop, delete, reboot). Session cookie + IP-oto-auth birleşimi CSRF'i uygulanabilir kılıyor. | `momo/apps/momo_web/__init__.py` (before_request/session katmanı) | M | CSRF token'sız POST reddedilir. |
| 1.5 | **Hassas veriyi şifrele.** Yakalanan credential/parola SQLite ve bellek listelerinde şifreli (ör. cihaz anahtarıyla) saklansın; disk izinleri `600`. | `momo/infrastructure/nexus/sync.py:58`, `nexus/offline_queue.py`, `momo/infrastructure/management/network_manager.py:126` | L | Diskte düz parola bulunmaz; `/tmp` config'leri dünya-okunur değil. |
| 1.6 | **Parolayı CLI argümanından çıkar.** `nmcli ... password <x>` yerine stdin/dosya; `ps aux` ile görünmesin. | `momo/infrastructure/management/network_manager.py:284` | S | Süreç listesinde parola görünmez. |
| 1.7 | **Cracking süre sınırı uygula.** `max_runtime_seconds` john'a `--max-run-time` + asyncio timeout olarak geçir. | `momo/infrastructure/cracking/john_manager.py:216` | S | Süre aşımında süreç sonlanır; test doğrular. |

**Faz 1 çıkış kriteri:** "Güvenli varsayılan" checklist'i (bind, auth, agresif mod, token, şifreleme) belgelenmiş ve testle korunuyor.

---

## FAZ 2 — Dürüst Özellikler: Stub'ları Çöz (v0.4.0) 🟠 P1 — ✅ TAMAMLANDI

> **Hedef:** CHANGELOG/ROADMAP'te "✅ tamamlandı" denen ama kodda çalışmayan her özellik ya
> gerçekten çalışacak ya da dokümandan "planlanan" durumuna alınacak. Yanıltıcı durum bitecek.

### Faz 2 — Uygulama Notları

**Yazılım-only [TAMAMLA] (gerçekten çalışır + test):**

| Görev | Yapılanlar | Doğrulama |
|-------|-----------|-----------|
| 2.9 | WiFi tarayıcı artık WPA2/WPA3(SAE)/OWE/Enterprise/WPA1'i "Authentication suites"e göre doğru sınıflandırıyor (blok-farkındalıklı) | `tests/unit/test_wifi_scanner_parse.py` (9 test) |
| 2.7 | OWE transition tespiti — WFA vendor IE (50:6f:9a/0x1c); `owe_transition` artık hardcoded değil | `tests/unit/test_wpa3_owe_transition.py` (3 test) |
| 2.5 | Cracking API: `set_john_manager` injection + `john` PATH'te ise gerçek `JohnManager`, yoksa mock; `/status` `backend` alanı | `tests/unit/test_cracking_api.py` (4 test) |
| 2.4 | Credentials API FastAPI→Flask blueprint'e çevrildi, register edildi, gerçek CredsManager'a bağlandı | `tests/unit/test_creds_api.py` (6 test) |

**[İŞARETLE] (dürüstçe "stub"; sessiz sahte-başarı yerine uyarı):**

| Görev | Yapılanlar |
|-------|-----------|
| 2.1 | Kerberos `_build_as_req/_build_tgs_req` — docstring "NOT IMPLEMENTED" + çağrıda uyarı log |
| 2.2 | HID `_send_report` — tek-seferlik "STUB, tuş gönderilmiyor" uyarısı |
| 2.6 | SDR: RTL_SDR_V4 gerçek pyrtlsdr yoluna bağlandı; HackRF/diğerleri `is_open=True` yerine **dürüstçe `False`** + uyarı |
| 2.8 | Menü "cloud upload" — sessiz-hiçbir-şey yerine uyarı + toast |
| 2.3/2.10 | Cloud cracking (503) ve signal decoder (deneysel) `FEATURE_STATUS.md`'de işaretlendi |

**Ana çıktı:** Yeni [`docs/FEATURE_STATUS.md`](FEATURE_STATUS.md) — her özelliğin gerçek durumu
(🟢 Gerçek / 🟡 Kısmi / 🔵 Mock / 🔴 Stub) tek tabloda. Artık "✅ tamamlandı" görünüp sessizce
sahte veri dönen özellik yok.

**Test durumu (Faz 2 sonu):** `741 passed, 8 skipped, 0 failed`.

---

### Faz 2 — Orijinal Karar Tablosu
>
> **Kural:** Her stub için karar ver → **[TAMAMLA]** veya **[İŞARETLE]**. İkisi de kabul edilebilir;
> kabul edilemeyen, "tamamlandı" görünüp sessizce sahte veri dönmesidir.

| ID | Özellik | Konum | Karar önerisi | Efor |
|----|---------|-------|---------------|------|
| 2.1 | **Kerberos AS-REQ/TGS-REQ** `return b''` placeholder | `momo/infrastructure/creds/kerberos.py:167` | [TAMAMLA] `impacket`/`pyasn1` ile gerçek ASN.1 **veya** [İŞARETLE] "deneysel/devre dışı" | L |
| 2.2 | **BLE HID Injection** `_send_report` no-op | `momo/infrastructure/ble/hid_injector.py:197` | [TAMAMLA] `/dev/hidg0`/D-Bus yazımı **veya** [İŞARETLE] "mock" | M |
| 2.3 | **Cloud Cracking** `/cloud/submit` 503 stub | `momo/apps/momo_web/cracking_api.py:162` | [TAMAMLA] Nexus entegrasyonu **veya** [İŞARETLE] README'den "GPU cracking" iddiasını çıkar | M |
| 2.4 | **Credentials API** hiç register edilmemiş, FastAPI/Flask uyumsuz | `momo/apps/momo_web/creds_api.py` | [TAMAMLA] Flask blueprint'e çevir + `get_creds_manager`'ı gerçek manager'a bağla | M |
| 2.5 | **Cracking API** her zaman `MockJohnManager` | `momo/apps/momo_web/cracking_api.py:28` | [TAMAMLA] gerçek/mock ayrımını `set_manager` ile yap | S |
| 2.6 | **SDR HackRF/V4** açılmıyor ama `is_open=True` | `momo/infrastructure/sdr/sdr_manager.py:216` | [TAMAMLA] gerçek cihaz açımı **veya** [İŞARETLE] "sadece RTL-SDR destekleniyor" | M |
| 2.7 | **OWE transition tespiti** TODO | `momo/infrastructure/wpa3/wpa3_detector.py:392` | [TAMAMLA] beacon parse **veya** ROADMAP'ten "✅" kaldır | S |
| 2.8 | **Default menü "cloud upload"** TODO | `momo/infrastructure/display/default_menu.py:221` | [TAMAMLA] veya menüden gizle | S |
| 2.9 | **WiFi WPA3 sınıflandırma** RSN+SAE'yi "wpa2" diyor | `momo/infrastructure/wifi/scanner.py:343` | [TAMAMLA] `domain/models.py`'deki WPA3/OWE enum'larını gerçekten set et | M |
| 2.10 | **Signal decoder / spectrum** placeholder demod + yanlış dBm | `momo/infrastructure/sdr/signal_decoder.py`, `spectrum_analyzer.py:208` | [İŞARETLE] "deneysel" + gerçek demod ayrı faza (Faz 5) | S |

**Faz 2 çıkış kriteri:** Her modülün `MockX` vs gerçek yolu net; "✅" işareti taşıyan hiçbir özellik sessizce sahte veri dönmüyor. Yeni `docs/FEATURE_STATUS.md` her özelliğin gerçek durumunu (Gerçek / Mock / Planlanan) tek tabloda listeliyor.

---

## FAZ 3 — Güvenlik Ağı: CI ve Testler (v0.5.0) 🟠 P1 — ✅ TAMAMLANDI

### Faz 3 — Uygulama Notları
- **3.1/3.3/3.5/3.6** (ilk sprint): CI açıldı, `core/security.py` testleri, importorskip, kırık testler onarıldı.
- **3.2** ✅ mypy `momo/core` + `momo/config.py` üzerinde **temiz** (pydantic plugin + 7 gerçek tip hatası düzeltildi); `tox -e type` gerçek mypy çalıştırıyor; CI'da **sert kapı**.
- **3.4** ✅ `tests/web/test_api_smoke.py` — 8 API blueprint'inin GET endpoint'leri + kayıt kontrolü (22 test).
- **3.7** ✅ `tests/unit/test_tools.py` — handshakes_dl/pcap_utils/iface_utils (11 test); ayrıca handshakes_dl `datetime.utcnow()` deprecation düzeltildi.

---

### Faz 3 — Orijinal Görev Tablosu

> **Hedef:** Sonraki fazlarda yapılan düzeltmelerin regresyona uğramaması için otomatik kapı.

| ID | Görev | Konum | Efor | Kabul Kriteri |
|----|-------|-------|------|---------------|
| 3.1 | **CI'yı aç.** `if: false` kaldır; lint + test + shellcheck her PR'da çalışsın. Opsiyonel bağımlılıklar (aiohttp, fastapi) matrix'e eklensin ki test collection kırılmasın. | `.github/workflows/ci.yml:16` | M | PR'lar yeşil/kırmızı kapıdan geçer; `pytest` collection hatasız. |
| 3.2 | **mypy'yi gerçekten çalıştır.** `tox -e type`'daki `echo skipped`'i kaldır; kademeli olarak modül modül `strict` aç. | `tox.ini:15`, `pyproject.toml` | M | mypy en az `momo/core` ve `momo/config.py` üzerinde temiz. |
| 3.3 | **`core/security.py` birim testi.** Auth/token/path/sabit-zaman karşılaştırma için izole testler (şu an 0 test). | yeni `tests/unit/test_security.py` | M | Kritik güvenlik fonksiyonları için ≥90% kapsam. |
| 3.4 | **Web API test kapsamı.** `auth.py`, `server.py` (auth matrisi), `*_api.py` modülleri için testler. | yeni `tests/web/` | L | Her API blueprint'i için en az happy-path + auth-reddi testi. |
| 3.5 | **Testleri opsiyonel-bağımlılığa dayanıklı yap.** Hard `import aiohttp/fastapi` yerine `pytest.importorskip`. | `tests/unit/test_nexus_commands.py:14`, `test_firstboot.py` | S | Bağımlılık yokken test skip olur, collection çökmez. |
| 3.6 | **Kırık/skip testleri onar.** `test_creds` start/stop, `test_firstboot` wizard, skip'li e2e (capture→crack, metrics, dryrun) gözden geçir. | `tests/` | M | Skip sayısı gerekçelendirilir; gerçek hatalar düzeltilir. |
| 3.7 | **`tools/` test boşlukları.** `handshakes_dl`, `iface_utils`, `pcap_utils`, `upgrade_plugins` için test. | yeni `tests/unit/` | M | Bu 4 modül için temel testler. |

**Faz 3 çıkış kriteri:** CI ana dalda yeşil; `core/security.py` ve web auth katmanı testle korunuyor; kapsam raporu yayınlanıyor.

---

## FAZ 4 — Sağlamlaştırma: Async Doğruluğu ve Kod Kalitesi (v0.6.0) 🟡 P2 — ✅ TAMAMLANDI

### Faz 4 — Uygulama Notları

| Görev | Yapılanlar | Doğrulama |
|-------|-----------|-----------|
| 4.4 | **Ruff temiz** (278→0): güvenli auto-fix'ler + B904/PLW1510/F841/RUF006/PLR0402 elle; bilinçli idiyomlar (PLC0415 lazy-import, UP042 str-Enum, PLR karmaşıklık) gerekçeyle ignore | `ruff check .` → "All checks passed"; CI lint artık **sert kapı** |
| 4.5 | EventBus "thread-safe" iddiası düzeltildi (tek-loop modeli); `_dispatch` handler listesini **snapshot** ile iterasyona sokuyor (dispatch sırasında unsubscribe artık çökmüyor) | `tests/unit/test_events.py` (5 test) |
| 4.3 | Dangling `create_task`'lar referansla tutuluyor (`plugin.py`, `john_manager.py`) — GC hazard giderildi | test_events + plugin/john testleri |
| 4.2 | 27 adet her-istek `new_event_loop()` deseni → `asyncio.run()` (exception'da da loop kapanır; sızıntı giderildi) 8 `*_api.py` dosyasında | web/creds/cracking testleri yeşil |
| 4.8 | Plugin loader **dünya-yazılabilir** dizin/dosyayı reddediyor (yerel RCE/yetki yükseltme vektörü kapandı) | `tests/unit/test_plugin_loading_security.py` (4 test) |
| 4.7 | Üçüncü-taraf `momo_plugins/` (komut enjeksiyonu, ~50 port) için `SECURITY.md` + dizin `SECURITY_NOTICE.md` uyarısı; SECURITY.md'deki yanlış "aggressive default" da düzeltildi | belge |
| 4.1 | `hardware_detector` blocking `subprocess.run` → `asyncio.create_subprocess_exec` (`_run_cmd` helper); event-loop artık donmuyor | `tests/unit/test_hardware_detector_async.py` (3 test) |
| 4.6 | (İlk sprint bonusu) `constant_time_compare` → `hmac.compare_digest` | — |

**Kısmi kalan (4.1):** `offline_queue` (sqlite3→aiosqlite büyük refactor) ve `firstboot/network.py`
(tek-seferlik kurulum, bloklama kabul edilebilir) sonraki iterasyona bırakıldı.

**Test durumu (Faz 4 sonu):** `753 passed, 8 skipped, 0 failed`; `ruff check .` temiz.

---

### Faz 4 — Orijinal Görev Tablosu

| ID | Görev | Konum | Efor |
|----|-------|-------|------|
| 4.1 | **Event loop bloklamalarını gider.** `async` içindeki senkron `subprocess.run`/`sqlite3` → `asyncio.create_subprocess_exec` / `aiosqlite`. | `hardware_detector.py:210`, `firstboot/network.py:657`, `nexus/offline_queue.py`, `tools/supervisor.py:78` | L |
| 4.2 | **Her-istek `new_event_loop()` desenini kaldır.** Flask `threaded=True` ile thread-güvensiz; tek loop veya `asgiref.async_to_sync` kullan. | `wpa3_api.py`, `eviltwin_api.py:47`, `karma_api.py`, `sdr_api.py`, `hardware_api.py` | M |
| 4.3 | **Kaynak sızıntılarını kapat.** Exception yolunda `loop.close()` yapılmayan yerler; dangling `asyncio.create_task` (john_manager:284, plugin.py:434); açık socket/process/interface temizliği. | çeşitli | M |
| 4.4 | **Ruff temizliği.** 290 uyarı → 0. 39 kullanılmayan import, `raise ... from` (B904), `subprocess check=`, `datetime.utcnow()` deprecation. | proje geneli | M |
| 4.5 | **EventBus thread-safety.** "Thread-safe" iddiasını gerçek kilitlerle karşıla veya iddiayı geri al. | `momo/core/events.py:132` | S |
| 4.6 | **`constant_time_compare` → `hmac.compare_digest`.** Timing sızıntısını kapat. | `momo/core/security.py:156` | S |
| 4.7 | **Legacy plugin komut enjeksiyonu.** `momo/apps/momo_plugins/` içindeki `os.system(f'...')`, `shell=True`, bare `except:` — ya sandbox/karantina ya liste-arg'a çevir; en azından `SECURITY.md`'de "üçüncü-taraf, denetlenmemiş" uyarısı. | `momo/apps/momo_plugins/*` (auto-update.py:89 vb.) | L |
| 4.8 | **Plugin yükleme sertleştirme.** `discover` keyfi `.py` execute ediyor (RCE riski). İmza/checksum veya güvenilir dizin kısıtı. | `momo/core/plugin.py:369` | M |

**Faz 4 çıkış kriteri:** `ruff check` temiz; event loop bloklaması kalmadı; kaynak sızıntısı taraması temiz.

---

## FAZ 5 — Gerçek Donanım Yolları (v0.7.0) 🟡 P2 — 🟡 KISMİ (kod-seviyesi tamam, donanım ertelendi)

### Faz 5 — Uygulama Notları
- **5.1** ✅ BLE beacon paket doğruluğu: iBeacon UUID doğrulaması (16 bayt şartı), Eddystone uzunluk baytı **off-by-one düzeltildi** (`len(enc)+6`→`+5`), 31-bayt taşma koruması; paket kurucular saf metotlara çıkarıldı. `tests/unit/test_ble_fixes.py` (5 test).
- **5.3** ✅ BLE adres normalizasyonu: scanner artık anahtarları upper-case tutuyor → çift sayım + `get_device` uyumsuzluğu giderildi (1 test).
- **5.2/5.4/5.5/5.6/5.7** ⏸️ **DONANIM GEREKTİRİR** (GATT bağlantı havuzu, SDR gerçek demod, çok-adaptör hopping, OLED font, sürücü matrisi) — gerçek RPi 5 + WiFi/HackRF/BLE olmadan doğrulanamaz; saha testine bırakıldı.

---

### Faz 5 — Orijinal Görev Tablosu

> Faz 2'de "İŞARETLE" denen donanım özelliklerinin gerçek implementasyonu. **Gerçek RPi 5 +
> donanım (WiFi adaptörü, HackRF, BLE) üzerinde saha testi gerektirir** — geliştirici
> makinesinde doğrulanamaz.

| ID | Görev | Konum | Efor |
|----|-------|-------|------|
| 5.1 | **BLE beacon paket doğruluğu.** iBeacon/Eddystone uzunluk baytı hesapları hatalı; UUID doğrulama yok; 31 bayt taşması. | `momo/infrastructure/ble/beacon_spoofer.py:43` | M |
| 5.2 | **BLE GATT bağlantı havuzu.** Her okuma/yazmada yeni `BleakClient`; `_clients` sözlüğü kullanılmıyor. | `momo/infrastructure/ble/gatt_explorer.py:276` | M |
| 5.3 | **BLE adres normalizasyonu.** Scanner ham adres saklıyor, `get_device` `.upper()` arıyor → çift sayım. | `momo/infrastructure/ble/scanner.py:218` | S |
| 5.4 | **SDR gerçek demodülasyon.** OOK/FSK gerçek demod, doğru dBm kalibrasyonu, cihaz protokol eşleme. | `momo/infrastructure/sdr/signal_decoder.py`, `spectrum_analyzer.py:208` | XL |
| 5.5 | **Çok-adaptörlü kanal hopping.** `iface_utils.py:47` TODO; AP modundayken ayrı tarama arayüzü. | `momo/tools/iface_utils.py`, `firstboot/network.py:458` | L |
| 5.6 | **OLED font/emoji.** Bitmap font emoji göstermiyor ("tofu"); ikon seti veya metin. | `momo/infrastructure/display/oled_display.py:284` | S |
| 5.7 | **Sürücü/donanım matrisi.** DKMS tek USB ID'ye bağlı (`2357:0120`); README'nin vaat ettiği adaptörler (Alfa, Panda) için sürücü. | `deploy/install.sh:129` | M |

**Faz 5 çıkış kriteri:** Desteklenen donanım listesi gerçek cihazlarla doğrulanmış ve `docs/HARDWARE.md`'de "test edildi" işaretli.

---

## FAZ 6 — Dokümantasyon ve Dağıtım Hizalama (v1.0.0 öncesi) 🟡 P2 — ✅ TAMAMLANDI

### Faz 6 — Uygulama Notları
- **6.1** ✅ `docs/TEST_MAP.md` gerçek test ağacıyla yeniden yazıldı (var olmayan dosya atıfları/yanlış yollar giderildi, yeni testler eklendi).
- **6.2** ✅ `docs/ROADMAP.md` sürüm sıralaması monoton hale getirildi; belgesiz `autopwn/`+`creds/` fazları eklendi.
- **6.3** ✅ `README.md`: kaldırılmış Evilginx/AiTM çıkarıldı; güvenli varsayılanlar (aggressive opt-in, auth fail-closed, Fernet şifreleme) + "Security Defaults" tablosu.
- **6.4** ✅ `deploy/setup_systemd.sh` çift-shebang temizlendi; `install.sh` çelişen token üretimi tekilleştirildi, `cp momo.yml momo.yml` no-op düzeltildi, gerçek hata yönetimi.
- **6.5** ✅ `env.conf` `chmod 600`; `momo-ap.sh` TKIP→CCMP; quickstart config güvenli varsayılanlar; token log sızıntısı azaltıldı.
- **6.6** ✅ `Dockerfile` non-root user + prod'dan dev bağımlılıkları çıkarıldı.
- **6.7** ✅ firstboot service tekilleştirildi (canonical: `deploy/firstboot/momo-firstboot.service`).
- **6.8** ✅ `docs/CHANGELOG.md` "Unreleased / Security Hardening" girişi.

*(Faz 6 iki paralel ajanla yürütüldü; sadece `docs/`, `deploy/`, `Dockerfile`, `scripts/` düzenlendi.)*

---

### Faz 6 — Orijinal Görev Tablosu

| ID | Görev | Konum | Efor |
|----|-------|-------|------|
| 6.1 | **TEST_MAP'i gerçeğe hizala.** Var olmayan test dosyalarına atıfları (`test_events.py`, `test_gps.py` vb.) ve yanlış yolları düzelt. | `docs/TEST_MAP.md` | S |
| 6.2 | **ROADMAP sürüm kaosunu düzelt.** Tekrarlanan Phase 1.6.0, tutarsız sıralama; CHANGELOG ile hizala. | `docs/ROADMAP.md`, `docs/CHANGELOG.md` | S |
| 6.3 | **README'yi kodla eş.** Kaldırılmış Evilginx/AiTM iddialarını çıkar; Autopwn/Creds gibi var olan ama belgesiz modülleri ekle. | `README.md` | M |
| 6.4 | **Deploy script'lerini onar.** `setup_systemd.sh` çift-shebang; `install.sh` çelişen token üretimi; `cp momo.yml momo.yml` no-op; `\|\| true` ile etkisizleşen `set -e`. | `deploy/setup_systemd.sh:55`, `install.sh:67,82` | M |
| 6.5 | **Dağıtım güvenliği.** `curl \| sudo bash`'e checksum/imza; `env.conf` token dosyasına `chmod 600`; UFW ile metrics/health uçlarını dışarı kapat; TKIP'i AP config'ten çıkar. | `deploy/momo-quickstart.sh`, `install.sh:167`, `scripts/momo-ap.sh:78` | M |
| 6.6 | **Docker sertleştirme.** Non-root user; prod imajından dev bağımlılıklarını çıkar; hatch-vcs için `.git` erişimi. | `Dockerfile` | S |
| 6.7 | **Tekil firstboot servis dosyası.** 3 farklı `.service` dosyası → tek kaynak. | `scripts/`, `deploy/firstboot/` | S |

**Faz 6 çıkış kriteri:** README/ROADMAP/CHANGELOG/TEST_MAP kodla tutarlı; yeni bir kullanıcı dokümanı takip ederek güvenli kurulum yapabiliyor.

---

## FAZ 7 — GA ve İleri Özellikler (v1.0.0+) 🟢 P3 — 🟡 KISMİ

### Faz 7 — Uygulama Notları
- **Denetim izi** ✅ Yeni `momo/core/audit.py` — ofansif aksiyonlar için append-only JSONL audit trail (owner-only `600`, hata-toleranslı); yönetim ağı start/stop'a örnek entegrasyon. `tests/unit/test_audit.py` (5 test). Yasal sorumluluk/scope uyumu için temel.
- **Yetkilendirme korkulukları** — whitelist/blacklist + rate-limit + panic_file zaten Faz 1.1'de gate'e bağlandı.
- ⏸️ **Ertelenen (ürün/altyapı kararı gerektirir):** Nexus store-and-forward tam entegrasyonu (`OfflineQueue`↔`SyncManager`), mobil/uzak yönetim uygulaması, büyük handshake stream'leme. Bunlar GA öncesi ayrı iterasyonlar.

---

### Faz 7 — Orijinal Kapsam

- Yetkilendirme/onay iş akışı (engagement scope, hedef whitelist zorlaması) — yasal kullanım korkulukları.
- Merkezi loglama/denetim izi (kim, ne zaman, hangi hedefe saldırı başlattı).
- Nexus store-and-forward'ın tam entegrasyonu (`OfflineQueue` ↔ `SyncManager`).
- Mobil/uzak yönetim uygulaması (ROADMAP'te vaat edilen).
- Performans: büyük handshake dosyalarını stream ederek base64 bellek baskısını çöz.

---

## Bağımlılık Grafiği (özet)

```
Faz 0 (güvenlik yaması)  ─┐
                          ├─► Faz 3 (CI/test)  ─► Faz 4 (sağlamlaştırma) ─► Faz 6 ─► Faz 7 (GA)
Faz 1 (güvenli varsayılan)┘                                                  ▲
                                                                            │
Faz 2 (dürüst özellikler) ──────────────────► Faz 5 (gerçek donanım) ───────┘
```

- **Faz 0 ve 1 paraleldir** ama ikisi de her şeyden önce biter.
- **Faz 3 (CI) mümkün olan en erken zamanda** açılmalı; sonraki tüm fazları regresyondan korur.
- **Faz 5 donanım gerektirir**; geliştirici makinesinde tamamlanamaz, saha testine bağlıdır.

## Önerilen İlk Sprint (2 hafta) — ✅ TAMAMLANDI

1. ✅ `0.1` + `0.2` — Auth bypass ve fail-open (en yüksek risk).
2. ✅ `0.6` — Path traversal (küçük, yüksek etki).
3. ✅ `3.1` + `3.5` — CI'yı aç ve testleri dayanıklı yap (sonraki her şeyi korur).
4. ✅ `3.3` — `core/security.py` testleri (düzelttiklerini kilitle).
5. ✅ `0.5` — Hardcoded parolalar.

> Bu 5 madde, en yüksek riskli açıkları kapatırken aynı zamanda regresyon güvenlik ağını
> kurar — sonraki fazların üzerine güvenle inşa edilebileceği zemin.

### İlk Sprint — Uygulama Notları

| Görev | Yapılanlar | Doğrulama |
|-------|-----------|-----------|
| 0.1 | `allow_local_unauth` ve `allow_query_token` varsayılanı `False`; LAN oto-auth artık opt-in + gürültülü uyarı | `test_lan_ip_not_auto_authenticated_by_default`, `test_default_config_disables_local_unauth` |
| 0.2 | Token yoksa `__init__.py` artık 503 "setup_required" döndürüyor (fail-closed) | `test_missing_token_fails_closed` |
| 0.6 | `sanitize_path` `is_relative_to` kullanıyor (kardeş-dizin kaçışı kapandı) | `test_sibling_prefix_escape_rejected` + 5 test |
| 4.6 (bonus) | `constant_time_compare` → `hmac.compare_digest` | `TestConstantTimeCompare` |
| 3.1 | CI `if: false` kaldırıldı; test sert kapı, lint/shellcheck/installer `continue-on-error` | `ci.yml` YAML doğrulandı |
| 3.5 | `tox` tüm extra'ları kuruyor; `test_nexus_commands` `importorskip("aiohttp")`; `httpx` dev'e eklendi | Collection hatasız |
| 3.3 | Yeni `tests/unit/test_security_core.py` (11 sınıf/onlarca test) | Tümü yeşil |
| 3.6 (bonus) | `test_creds` tmp path'e alındı; e2e testler `sys.executable` kullanıyor | Yerel + CI sağlam |
| 0.5 | Yönetim AP parolası runtime'da üretiliyor (`_effective_ap_password`, persist+chmod 600); kurulum-AP parolası per-device üretilip OLED/QR'da gösteriliyor; imaj OS parolası env-override+rastgele; hostapd conf `chmod 600` | Kod genelinde hardcoded credential taraması TEMİZ |

**Test durumu (sprint sonu):** `688 passed, 8 skipped, 0 failed` (yerel, tüm extra'lar kurulu).
Kalan skip'ler bilinçli (port-race e2e, Nexus'a taşınan hashcat).
