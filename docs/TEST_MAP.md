# MoMo Test Haritası

> **Güncelleme:** 2026-07-13 | Gerçek `tests/` ağacı ile hizalandı.

Bu harita `find tests -name "test_*.py"` çıktısıyla birebir doğrulanmıştır.
Var olmayan dosyalara (ör. `test_gps.py`, `test_wifi_scanner.py`, `test_models.py`,
`channel_hopper.py`, `test_evilginx.py`) artık atıf yapılmaz.

## 📊 Test Özeti

| Kategori | Dosya Sayısı | Konum |
|----------|--------------|-------|
| Root (paket-üstü) Tests | 10 | `tests/` |
| Unit Tests | 41 | `tests/unit/` |
| Integration Tests | 3 | `tests/integration/` |
| E2E Tests | 5 | `tests/e2e/` |
| Security Tests | 3 | `tests/security/` |
| **Toplam** | **62 dosya / ~739 test** | |

---

## 🧪 Test Kategorileri

### 1. Root-Level Tests (`tests/`)

Paket geneli davranışları test eden üst düzey testler.

| Test Dosyası | Kapsam |
|--------------|--------|
| `test_bettercap_args.py` | Bettercap argüman üretimi |
| `test_cli.py` | Typer CLI komutları / argüman parsing |
| `test_config.py` | Pydantic config yükleme ve doğrulama |
| `test_core.py` | Çekirdek servis döngüsü |
| `test_oled_softfail.py` | OLED yoksa yumuşak hata (soft-fail) |
| `test_plugins.py` | Plugin temel davranışı |
| `test_plugins_config.py` | Plugin config çözümleme |
| `test_rotate_now.py` | Log rotasyonu |
| `test_storage_manager.py` | Depolama kotası yönetimi |
| `test_supervisor.py` | Supervisor auto-restart / backoff |

### 2. Unit Tests (`tests/unit/`)

Her modülün izole test edilmesi. **41 dosya.**

| Test Dosyası | Test Edilen Modül |
|--------------|-------------------|
| `test_active_wifi.py` | `apps/momo_plugins/active_wifi.py` |
| `test_aggressive_gate.py` | Agresif mod kapısı (`apps/momo_core/aggressive.py`) 🆕 |
| `test_async_repository.py` | `infrastructure/database/async_repository.py` |
| `test_autopwn.py` | `infrastructure/autopwn/` (engine, chain, session, target) |
| `test_ble_expansion.py` | `infrastructure/ble/` (GATT, beacon, HID) |
| `test_ble_scanner.py` | `infrastructure/ble/scanner.py` |
| `test_capability.py` | `core/capability.py` |
| `test_capture_manager.py` | `infrastructure/capture/capture_manager.py` |
| `test_capture_repository.py` | `infrastructure/database/repository.py` (capture) |
| `test_config_resolve.py` | `config.py` yol/çözümleme |
| `test_cracking.py` | `infrastructure/cracking/` |
| `test_cracking_api.py` | `apps/momo_web/cracking_api.py` 🆕 |
| `test_creds.py` | `infrastructure/creds/` (manager + modüller) |
| `test_creds_api.py` | `apps/momo_web/creds_api.py` 🆕 |
| `test_crypto.py` | `core/crypto.py` (Fernet at-rest şifreleme) 🆕 |
| `test_display.py` | `infrastructure/display/` |
| `test_distance_tracker.py` | `infrastructure/gps/distance.py` |
| `test_events.py` | `core/events.py` (Pub/Sub event bus) 🆕 |
| `test_eviltwin.py` | `infrastructure/eviltwin/` |
| `test_firstboot.py` | `firstboot/` (wizard) |
| `test_hardware_detector.py` | `infrastructure/hardware/hardware_detector.py` |
| `test_hardware_detector_async.py` | Hardware detector async yolu 🆕 |
| `test_john_manager.py` | `infrastructure/cracking/john_manager.py` |
| `test_karma_mana.py` | `infrastructure/karma/` |
| `test_management_network.py` | `infrastructure/management/network_manager.py` |
| `test_menu_system.py` | `infrastructure/display/menu*` |
| `test_nexus_commands.py` | `infrastructure/nexus/command_listener.py` |
| `test_plugin_loading_security.py` | Plugin yükleyici sertleştirmesi (world-writable red) 🆕 |
| `test_plugin_system.py` | `core/plugin.py` |
| `test_plugins_autoload.py` | Plugin otomatik yükleme |
| `test_radio_manager.py` | `infrastructure/wifi/radio_manager.py` |
| `test_sdr.py` | `infrastructure/sdr/` |
| `test_security_core.py` | `core/security.py` (sanitizasyon, path traversal) 🆕 |
| `test_token_resolver.py` | Web token çözümleme (`apps/momo_web`) |
| `test_wardriver_plugin.py` | `apps/momo_plugins/wardriver.py` |
| `test_web_api.py` | `apps/momo_web/api.py` + routes |
| `test_webcfg_plugin.py` | `apps/momo_plugins/webcfg.py` |
| `test_wifi_scanner_parse.py` | `infrastructure/wifi/scanner.py` parse mantığı 🆕 |
| `test_wpa3.py` | `infrastructure/wpa3/` |
| `test_wpa3_owe_transition.py` | WPA3 OWE / geçiş modu 🆕 |
| `test_wpasec_plugin.py` | `apps/momo_plugins/wpa_sec.py` |

> 🆕 = Son dönemde eklenen güvenlik/kapsam testleri.

### 3. Integration Tests (`tests/integration/`)

Modüllerin birlikte çalışmasının test edilmesi. **3 dosya.**

| Test Dosyası | Açıklama |
|--------------|----------|
| `test_ble_chain.py` | BLE scan → GATT keşif zinciri |
| `test_capture_to_crack.py` | Handshake capture → cracking akışı |
| `test_plugin_integration.py` | Plugin lifecycle + event akışı |

### 4. End-to-End Tests (`tests/e2e/`)

Tam senaryolar. **5 dosya.**

| Test Dosyası | Açıklama |
|--------------|----------|
| `test_full_dryrun.py` | CLI tam boot (dry-run) |
| `test_metrics_plugins.py` | Prometheus metrics + plugin metrikleri |
| `test_smoke.py` | Genel smoke testi |
| `test_web_bind.py` | Web server bind |
| `test_web_ui.py` | UI sayfa yükleme |

### 5. Security Tests (`tests/security/`)

Güvenlik regresyon testleri. **3 dosya.**

| Test Dosyası | Kapsam |
|--------------|--------|
| `test_security.py` | Genel güvenlik (auth, token, sanitizasyon) |
| `test_xss.py` | Web sayfalarında XSS/escape kontrolü 🆕 |
| `test_csrf.py` | CSRF / cross-origin POST reddi, SameSite cookie 🆕 |

---

## 🗺️ Modül Bazlı Test Haritası (Gerçek Yollar)

> Not: Bu ağaç gerçek dizin yapısıyla eşleşir. `momo/core/config.py` ve
> `momo/core/supervisor.py` YOKTUR — gerçek yollar `momo/config.py` ve
> `momo/tools/supervisor.py`'dir.

### Core Modüller — `momo/`

```
momo/
├── config.py            → tests/test_config.py, tests/unit/test_config_resolve.py
├── cli.py               → tests/test_cli.py
└── core/
    ├── capability.py    → tests/unit/test_capability.py
    ├── crypto.py        → tests/unit/test_crypto.py            🆕 Fernet at-rest
    ├── events.py        → tests/unit/test_events.py            🆕
    ├── plugin.py        → tests/unit/test_plugin_system.py,
    │                       tests/unit/test_plugin_loading_security.py 🆕
    └── security.py      → tests/unit/test_security_core.py,    🆕
                            tests/security/test_security.py
```

### Tools — `momo/tools/`

```
momo/tools/
├── supervisor.py        → tests/test_supervisor.py
└── storage_manager.py   → tests/test_storage_manager.py
```

### Infrastructure Modüller — `momo/infrastructure/`

```
momo/infrastructure/
├── wifi/
│   ├── scanner.py        → tests/unit/test_wifi_scanner_parse.py 🆕
│   └── radio_manager.py  → tests/unit/test_radio_manager.py
│   (channel_hopper.py YOK — kanal atlama scanner/radio_manager içinde)
├── gps/
│   ├── gpsd_client.py    → (dolaylı: e2e/dry-run)
│   └── distance.py       → tests/unit/test_distance_tracker.py
├── capture/
│   └── capture_manager.py → tests/unit/test_capture_manager.py
├── database/
│   ├── async_repository.py → tests/unit/test_async_repository.py
│   └── repository.py       → tests/unit/test_capture_repository.py
├── ble/
│   ├── scanner.py         → tests/unit/test_ble_scanner.py
│   ├── gatt_explorer.py   → tests/unit/test_ble_expansion.py
│   ├── beacon_spoofer.py  → tests/unit/test_ble_expansion.py
│   └── hid_injector.py    → tests/unit/test_ble_expansion.py
├── eviltwin/
│   ├── ap_manager.py      → tests/unit/test_eviltwin.py
│   └── captive_portal.py  → tests/unit/test_eviltwin.py
├── cracking/
│   ├── john_manager.py    → tests/unit/test_john_manager.py
│   └── wordlist_manager.py → tests/unit/test_cracking.py
│   (hashcat_manager.py YOK — v1.6.0'da Cloud'a taşındı)
├── karma/
│   ├── probe_monitor.py   → tests/unit/test_karma_mana.py
│   ├── karma_attack.py    → tests/unit/test_karma_mana.py
│   └── mana_attack.py     → tests/unit/test_karma_mana.py
├── wpa3/
│   ├── wpa3_detector.py   → tests/unit/test_wpa3.py, test_wpa3_owe_transition.py 🆕
│   └── wpa3_attack.py     → tests/unit/test_wpa3.py
├── autopwn/               🆕 (ROADMAP'te eklendi)
│   ├── engine.py          → tests/unit/test_autopwn.py
│   ├── attack_chain.py    → tests/unit/test_autopwn.py
│   ├── session.py         → tests/unit/test_autopwn.py
│   └── target.py          → tests/unit/test_autopwn.py
├── creds/                 🆕 (Responder/NTLM/HTTP/Kerberos/LDAP)
│   ├── responder.py       → tests/unit/test_creds.py
│   ├── ntlm.py            → tests/unit/test_creds.py
│   ├── http_sniffer.py    → tests/unit/test_creds.py
│   ├── kerberos.py        → tests/unit/test_creds.py
│   ├── ldap_enum.py       → tests/unit/test_creds.py
│   └── manager.py         → tests/unit/test_creds.py
├── sdr/                   → tests/unit/test_sdr.py
├── hardware/             → tests/unit/test_hardware_detector.py,
│                            tests/unit/test_hardware_detector_async.py 🆕
├── management/           → tests/unit/test_management_network.py
├── nexus/                → tests/unit/test_nexus_commands.py
└── display/              → tests/unit/test_display.py, test_menu_system.py
```

### Web API Modüller — `momo/apps/momo_web/`

```
momo/apps/momo_web/
├── api.py            → tests/unit/test_web_api.py
├── auth.py           → tests/security/test_security.py, tests/unit/test_token_resolver.py
├── cracking_api.py   → tests/unit/test_cracking_api.py   🆕
├── creds_api.py      → tests/unit/test_creds_api.py      🆕
├── pages.py/routes.py → tests/security/test_xss.py, test_csrf.py 🆕
├── capture_api.py    → (integration: test_capture_to_crack.py)
├── ble_api.py        → (integration: test_ble_chain.py)
├── eviltwin_api.py   → (dolaylı: test_eviltwin.py)
├── wpa3_api.py       → (dolaylı: test_wpa3.py)
├── karma_api.py      → (dolaylı: test_karma_mana.py)
├── wardriver_api.py  → tests/unit/test_wardriver_plugin.py
└── (evilginx_api.py YOK — v1.6.0'da kaldırıldı)
```

---

## 🎯 Kapsam Boşlukları (Gelecek Testler)

| Alan | Öncelik | Not |
|------|---------|-----|
| Performance testleri | Orta | Henüz yok (WiFi/BLE scan hızı, DB write, event throughput) |
| SSE streaming | Orta | `apps/momo_web/sse.py` doğrudan test edilmiyor |
| SQL injection / rate limit | Yüksek | `tests/security/` içinde genişletilebilir |
| Web route bazlı 4xx/5xx | Orta | Her endpoint için hata yolları |

---

## 🚀 Test Komutları

```bash
# Tüm testler
python -m pytest -q

# Kategori bazlı
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v
python -m pytest tests/e2e/ -v
python -m pytest tests/security/ -v

# Belirli modül
python -m pytest tests/unit/test_ble*.py -v

# Coverage
python -m pytest --cov=momo --cov-report=html

# Paralel
python -m pytest -n auto

# Sadece son başarısızlar
python -m pytest --lf
```

---

## 🔧 Test Araçları

| Araç | Kullanım |
|------|----------|
| pytest | Test runner |
| pytest-asyncio | Async test desteği |
| pytest-cov | Coverage raporu |
| pytest-mock | Mocking |

---

## 📝 Notlar

1. **Isolation**: Her test izole, birbirini etkilememeli.
2. **Deterministic**: Testler her zaman aynı sonucu vermeli.
3. **Fast**: Unit testler hızlı, E2E testler dry-run ile donanımsız çalışır.
4. **Güvenlik regresyonları**: `tests/security/` ve `test_*_security*.py` dosyaları
   auth fail-closed, XSS/CSRF, path traversal ve plugin yükleyici korumalarını kilitler.
</content>
</invoke>
