# SmartFuzz — AGENTS.md

## Proje Özeti

SmartFuzz, SEN 2008 Software Security dersi dönem projesi için geliştirilmiş **format-aware fuzzing** aracıdır. Geçerli seed dosyalarını okuyarak bunları 6 farklı mutasyon stratejisiyle bozar, hedef programa gönderir ve oluşan crash'leri tespit edip ciddiyet seviyesine göre sınıflandırır.

## Geliştirme Ortamı

| Bileşen | Değer |
|---------|-------|
| Conda ortam adı | `smartfuzz` |
| Python sürümü | 3.12 |
| Conda yolu | `C:\Users\byzsy\anaconda3\Scripts\conda.exe` |
| Python yolu | `C:\Users\byzsy\anaconda3\envs\smartfuzz\python.exe` |
| Bağımlılıklar | `pytest` (test), `jinja2` (HTML rapor) |
| İşletim sistemi | Windows |

### Ortam Kurulumu (sıfırdan)

```bash
# Conda ortamını oluştur
C:\Users\byzsy\anaconda3\Scripts\conda.exe create -n smartfuzz python=3.12 -y

# Ortamı aktive et
conda activate smartfuzz

# Bağımlılıkları kur
pip install pytest jinja2
```

## Tüm Komutlar

### Ortamı aktive et
```bash
conda activate smartfuzz
```

### Testleri çalıştır (smartfuzz/ dizininden)
```bash
conda activate smartfuzz && cd smartfuzz && python -m pytest tests/ -v
```

### Vulnerable C hedefini derle (smartfuzz/target/ dizininden)
```bash
cd smartfuzz/target && make
```
> Not: GCC yüklü olmalı. Derleme bayrakları: `-O0 -g -fno-stack-protector -z execstack -no-pie`

### Fuzzer'ı çalıştır (smartfuzz/ dizininden)
```bash
python main.py fuzz --target target/vuln_parser.exe --seeds seeds/ --json --iterations 5000
```

### Bir crash'i tekrar oynat
```bash
python main.py replay --target target/vuln_parser.exe --testcase crashes/crash_0001.bin
```

### HTML raporunu tarayıcıda aç
```bash
start report.html
```

### Temizlik (crash dosyalarını sil)
```bash
del /Q crashes\*.bin
```

---

## Dizin Yapısı

```
C:\security-project\
├── AGENTS.md                    # Bu dosya — proje dokümantasyonu
├── docs/
│   ├── SEN 2008_ Term Project.pdf   # Proje gereksinimleri
│   ├── SEN2008_Sec3-Syllabus.pdf    # Ders müfredatı
│   ├── SmartFuzz_Report.docx        # Proje raporu (Word)
│   └── SmartFuzz_Presentation.pptx  # Sunum dosyası
└── smartfuzz/                   # Ana proje dizini
    ├── main.py                  # CLI giriş noktası
    ├── fuzzer/                  # Çekirdek modüller
    │   ├── __init__.py
    │   ├── mutators.py          # Mutasyon stratejileri
    │   ├── runner.py            # Hedef çalıştırıcı
    │   ├── engine.py            # Ana fuzzing motoru
    │   └── reporter.py          # HTML rapor üretici
    ├── target/                  # Vulnerable C hedefi
    │   ├── vuln_parser.c
    │   └── Makefile
    ├── seeds/                   # Geçerli seed dosyaları
    │   ├── valid.json           # {"name": "admin", "password": "secret123", ...}
    │   ├── minimal.json         # {"key": "value"}
    │   └── valid.txt            # "Hello World Test Input"
    ├── crashes/                 # Bulunan crash'ler buraya kaydedilir
    ├── tests/                   # pytest test dosyaları (38 test)
    │   ├── test_mutators.py     # 25 test — tüm mutasyon stratejileri
    │   ├── test_runner.py       # 10 test — TargetRunner + CrashResult
    │   ├── test_reporter.py     # 3 test — rapor üretimi
    │   └── test_engine.py       # 3 test — FuzzEngine entegrasyon
    └── pytest.ini               # pytest yapılandırması
```

---

## Dosya Detayları

### `main.py` — CLI Giriş Noktası (79 satır)

`argparse` kullanarak iki alt-komut sunar:

**`fuzz` alt-komutu:**
- `--target` (zorunlu): Hedef binary dosya yolu
- `--seeds`: Seed dizini (varsayılan: `seeds/`)
- `--iterations`: Kaç test input'u gönderilecek (varsayılan: 5000)
- `--timeout`: Her çalıştırma için saniye cinsinden zaman aşımı (varsayılan: 5.0)
- `--json`: JSON format-aware mutasyonları aktif eder
- `--arg-mode`: Input'u stdin yerine CLI argümanı olarak gönderir
- `--crash-dir`: Crash dosyalarının kaydedileceği dizin (varsayılan: `crashes/`)
- `--output`: HTML rapor çıktı yolu (varsayılan: `report.html`)

**`replay` alt-komutu:**
- `--target` (zorunlu): Hedef binary dosya yolu
- `--testcase` (zorunlu): Tekrar oynatılacak crash dosyasının yolu
- `--timeout`: Zaman aşımı süresi

**Akış:**
1. Argümanları parse eder
2. `FuzzEngine` veya `TargetRunner` nesnesi oluşturur
3. `fuzz` ise engine'i çalıştırır, rapor yolunu döndürür
4. `replay` ise crash dosyasını okuyup hedefe tekrar gönderir

---

### `fuzzer/mutators.py` — Mutasyon Stratejileri (151 satır)

Input verisini bozarak çeşitli test case'ler üretir. İki ana kategori:

**Temel Mutasyonlar (`MUTATORS_TEXT`) — 5 strateji:**

| Fonksiyon | Ne Yapar | Örnek |
|-----------|----------|-------|
| `bit_flip(data)` | Rastgele bir byte'ın bir bitini XOR'lar | `\x41` → `\x01` |
| `byte_replace(data)` | Rastgele bir byte'ı 0-255 arası değerle değiştirir | `\x00` → `\xFF` |
| `insert_bytes(data)` | Rastgele pozisyona 1-16 byte ekler | `AB` → `A\xFFB` |
| `delete_bytes(data)` | Rastgele pozisyondan 1-16 byte siler | `ABCD` → `AD` |
| `boundary_insert(data)` | Bilinen sınır değerlerini (null byte, max int, boş string) ekler | `data` → `data\xFF\xFF` |

**Format-Aware JSON Mutasyonu (`format_aware_json`) — 5 alt-strateji:**

| Fonksiyon | Ne Yapar |
|-----------|----------|
| `_json_flip_type(obj)` | String→int, int→huge string, list→null, bool→geçersiz string çevirir |
| `_json_duplicate_keys(obj)` | Aynı anahtarı iki kez içeren JSON üretir |
| `_json_deep_nest(obj)` | 50-200 seviye derin iç içe nesne oluşturur |
| `_json_null_values(obj)` | Değerlerin %50'sini null yapar |
| `_json_huge_string(obj)` | Bir alanın değerini 10.000-100.000 karakterlik string yapar |

Geçersiz JSON gelirse `bit_flip`'e fallback eder.

**`BOUNDARY_VALUES` listesi:** 17 adet sınır değeri içerir (null byte, `\xFF`, max int, NaN, Infinity, boş string, büyük buffer boyutları vb.)

**`mutate(data, is_json)` fonksiyonu:** Rastgele bir strateji seçip uygular. `is_json=True` ise format-aware stratejileri de havuza ekler.

**`load_seeds(seed_dir)` fonksiyonu:** Belirtilen dizindeki tüm dosyaları okuyup `bytes` listesi olarak döndürür.

---

### `fuzzer/runner.py` — Hedef Çalıştırıcı (97 satır)

**`CrashResult` sınıfı:**
- `input_data`: Crash'e neden olan girdi verisi
- `returncode`: Sürecin çıkış kodu (negatif = sinyal)
- `stderr`: Standart hata çıktısı
- `testcase_path`: Kaydedilen crash dosyasının yolu
- `signal_name`: Sinyal adı (SIGSEGV, SIGABRT vb.)
- `severity`: Ciddiyet sınıflandırması

**Ciddiyet Sınıflandırması (`_classify`):**
| Seviye | Sinyaller | Açıklama |
|--------|-----------|----------|
| CRITICAL | SIGSEGV (-11), SIGKILL (-9) | Bellek erişim ihlali, zorla sonlandırma |
| MEDIUM | SIGABRT (-6), SIGINT (-2) | Programın kendini sonlandırması, kesme |
| LOW | Diğer tüm return code'lar | Genel hatalar |

**`TargetRunner` sınıfı:**
- `run(input_data, crash_dir)`: Input'u hedef programa gönderir (stdin veya CLI argümanı). Exit code != 0 ise crash olarak kaydeder. Timeout olursa None döner.
- `replay(testcase_path)`: Daha önce kaydedilmiş bir crash dosyasını okuyup tekrar gönderir.
- `total_runs`: Toplam çalıştırma sayacı
- `crashes`: Bulunan tüm CrashResult nesnelerinin listesi

**Çalışma Akışı:**
1. `subprocess.run()` ile hedef programı başlatır
2. Input'u stdin veya CLI argümanı olarak gönderir
3. TimeoutExpired yakalayıp None döner (asılı kalmayı önler)
4. returncode != 0 ise: crash dizininde `crash_XXXX.bin` dosyası oluşturur
5. CrashResult nesnesi oluşturup `self.crashes` listesine ekler

---

### `fuzzer/engine.py` — Ana Fuzzing Motoru (75 satır)

**`FuzzEngine` sınıfı:**

Başlangıç parametreleri: `target`, `seed_dir`, `iterations`, `timeout`, `is_json`, `arg_mode`, `crash_dir`

**`_pick_seed()` fonksiyonu — Seed Seçim Stratejisi:**
- Eğer daha önce crash bulunduysa ve rastgele sayı < 0.3 ise → önceki bir crash'in input'unu seed olarak kullanır
- Aksi halde → orijinal seed dosyalarından birini seçer

Bu **seed recycling** mekânizması, bulunan crash'lerin varyasyonlarının daha fazla crash bulma olasılığını artırır.

**`run(verbose)` fonksiyonu — Ana Döngü:**

```
for her iteration:
    1. seed = _pick_seed()           # seed seç
    2. mutated = mutate(seed)         # mutasyon uygula
    3. result = runner.run(mutated)   # hedefe gönder
    4. crash bulunduysa → ekrana yazdır, unique set'e ekle
    5. her 500 iterasyonda → durum raporu yazdır

Sonunda:
    6. generate_report() → HTML rapor oluştur
    7. Özet yazdır (toplam input, crash sayısı, ciddiyet dağılımı, süre)
```

**Çıktı Örneği:**
```
SmartFuzz: targeting target/vuln_parser.exe
  [CRITICAL] SIGSEGV (rc=-11) size=128 @ iteration 47
  [2500/5000] runs=2500 crashes=3 elapsed=6.2s

==================================================
FUZZING COMPLETE
  Total inputs sent : 5000
  Total crashes     : 5
  Critical          : 3
  Medium            : 1
  Low               : 1
  Elapsed           : 12.4s
==================================================
```

---

### `fuzzer/reporter.py` — HTML Rapor Üretici (72 satır)

Jinja2 template motoru kullanarak karanlık temalı HTML raporu üretir.

**Raporda yer alan bilgiler:**
- **İstatistik kartları:** Toplam input sayısı, crash sayısı, geçen süre, benzersiz sinyal sayısı
- **Crash detay tablosu:** Sıra no, ciddiyet, sinyal, return code, input boyutu, testcase yolu
- **Stderr önizlemeleri:** Her crash için standart hata çıktısının ilk 500 karakteri

**Görsel tasarım:** Koyu arka plan (#1a1a2e), monospace font, renkli ciddiyet etiketleri (CRITICAL=kırmızı, MEDIUM=turuncu, LOW=mavi)

**`generate_report(runner, elapsed, output_path)` fonksiyonu:** Runner'daki crash'leri dict'e çevirir, Jinja2 template ile render eder, HTML dosyası yazar.

---

### `target/vuln_parser.c` — Kasıtlı Güvenlik Açıklı C Hedefi (69 satır)

Demo amaçlı, **bilerek güvenlik açığı barındıran** bir JSON parser'dır. İki zafiyet içerir:

**Zafiyet 1 — `vuln_copy()` fonksiyonu (satır 7-10):**
```c
char buf[64];
strcpy(buf, input);  // BUFFER OVERFLOW: 64 byte sınırı yok
```
- 64 byte'lık buffer'a `strcpy()` ile sınırsız kopyalama yapar
- 64 byte'tan uzun input gönderilirse stack-based buffer overflow oluşur
- Fuzzer bu zafiyeti `insert_bytes` veya `boundary_insert` ile kolayca tetikler

**Zafiyet 2 — `vuln_parse_json()` fonksiyonu (satır 12-49):**
```c
char name[32];
while (input[i] != '"' && j < 64) {   // 32 byte'lık buffer'a 64 byte'a kadar yazabilir
    name[j++] = input[i++];
}
```
- `name` buffer'ı 32 byte ama döngü sınırı 64 — off-by-one buffer overflow
- `value` buffer'ı da benzer şekilde 32 byte olmasına rağmen 64 karaktere kadar yazılabilir

**Derleme bayrakları (Makefile):**
- `-O0`: Optimizasyonu kapatır (buffer overflow'un çalışması için gerekli)
- `-fno-stack-protector`: Stack canary korumasını kaldırır
- `-z execstack`: Stack üzerinde kod çalıştırmaya izin verir
- `-no-pie`: Position Independent Executable'ı kapatır

---

### `tests/` — Test Dosyaları (38 test, ~292 satır)

Tüm testler `python` binary'sini hedef olarak kullanır (her ortamda mevcut olduğu için).

**`test_mutators.py` — 25 test:**
- `TestBitFlip` (3 test): Veri değişimi, boş input, tek byte
- `TestByteReplace` (3 test): Veri değişimi, uzunluk korunumu, boş input
- `TestInsertBytes` (2 test): Uzunluk artışı, boş input
- `TestDeleteBytes` (2 test): Uzunluk azalışı, tek byte
- `TestBoundaryInsert` (2 test): Uzunluk artışı, boş input
- `TestFormatAwareJson` (4 test): Geçerli JSON, geçersiz JSON fallback, boş obje, derin iç içe
- `TestMutate` (3 test): bytes dönüşümü, JSON modu, çeşitlilik
- `TestLoadSeeds` (3 test): Dosya yükleme, olmayan dizin, boş dizin

**`test_runner.py` — 10 test:**
- `TestCrashResult` (4 test): CRITICAL/MEDIUM/LOW sınıflandırma, dict dönüşümü
- `TestTargetRunner` (6 test): Normal çıkış → crash yok, hatalı çıkış → crash, crash toplama, sayaç, timeout, dosya kayıt

**`test_reporter.py` — 3 test:**
- HTML dosya üretimi, boş crash listesi, çoklu crash raporu

**`test_engine.py` — 3 test:**
- Varsayılan seed, seed dosyasından yükleme, çalıştırma + rapor üretimi

---

## smartfuzz/ Dizin Açıklamaları

`smartfuzz/` ana proje dizini içindeki her klasörün rolü:

| Dizin | Amacı | Kim Üretiyor | İçerik |
|-------|-------|-------------|--------|
| `fuzzer/` | Fuzzer'ın çekirdek kodu — tüm mantık burada | Geliştirici yazar | 4 Python modülü (mutators, runner, engine, reporter) |
| `target/` | Demo için kasıtlı güvenlik açıklı C hedefi | Geliştirici yazar, GCC derler | `vuln_parser.c` + `Makefile` → derleyince `vuln_parser.exe` oluşur |
| `seeds/` | Fuzzer'ın başlangıç noktası — geçerli input dosyaları | Geliştirici hazırlar | 3 dosya: `valid.json`, `minimal.json`, `valid.txt` |
| `crashes/` | Bulunan her crash'in input verisi buraya kaydedilir | Fuzzer otomatik oluşturur | `crash_0001.bin`, `crash_0002.bin` ... |
| `tests/` | Otomatik test dosyaları — 38 pytest testi | Geliştirici yazar | 4 test dosyası (mutators, runner, reporter, engine) |
| `.pytest_cache/` | pytest'in çalışma önbelleği | pytest otomatik oluşturur | (ignor edilir, .gitignore'da yok) |

**Akıştaki rolleri:**
```
seeds/        → BAŞLANGIÇ: fuzzer bu dosyaları okuyarak işe başlar
fuzzer/       → MOTOR: seed'leri bozar, hedefe gönderir, crash tespit eder
target/       → HEDEF: fuzzer'ın saldırdığı vulnerable program
crashes/      → SONUÇ: bulunan her crash'in kanıtı burada saklanır
tests/        → GÜVENCE: kodun doğru çalıştığını doğrular
```

---

## Proje Genel Akışı

```
                        ┌─────────────────────────────────────────────┐
                        │           KULLANICI ÇALIŞTIRIR              │
                        │  python main.py fuzz --target ... --json    │
                        └──────────────────┬──────────────────────────┘
                                           ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   seeds/     │    │  fuzzer/     │    │  target/     │    │ crashes/     │
│              │    │              │    │              │    │              │
│ valid.json   │───▶│ mutators.py  │───▶│vuln_parser   │───▶│crash_0001.bin│
│ minimal.json │    │  (boz)       │    │  (hedef)     │    │crash_0002.bin│
│ valid.txt    │    │              │    │              │    │    ...       │
└──────────────┘    │ engine.py    │    └──────┬───────┘    └──────────────┘
      ▲             │  (döngü)     │           │                    │
      │             │ runner.py    │◀──────────┘                    │
      │             │  (çalıştır)  │ returncode != 0 = crash         │
      │             │ reporter.py  │                                 ▼
      │             │  (raporla)   │                          ┌──────────────┐
      │             └──────────────┘                          │ report.html  │
      │                                                       │ (HTML rapor) │
      │  %30 seed recycling                                   └──────────────┘
      └──────────────── crashes/ dosyalarından birini tekrar seed olarak kullan
```

**Adım adım akış:**

1. **Başlangıç:** `seeds/` dizininden geçerli input dosyaları yüklenir
2. **Seed Seçimi:** Orijinal seed'lerden biri rastgele seçilir (veya %30 olasılıkla daha önceki bir crash'in input'u)
3. **Mutasyon:** Seçilen seed'e 6 stratejiden biri rastgele uygulanır (bit flip, byte replace, insert, delete, boundary, format-aware JSON)
4. **Gönderim:** Mutasyona uğramış input `target/vuln_parser.exe`'ye stdin üzerinden gönderilir
5. **Tespit:** Hedef program exit code 0 dönerse → bir şey yok, devam et. Exit code != 0 ise → **CRASH BULUNDU**
6. **Kayıt:** Crash'in input verisi `crashes/crash_XXXX.bin` olarak kaydedilir, ciddiyet sınıflandırılır (CRITICAL/MEDIUM/LOW)
7. **Döngü:** 2-6 arası toplam `--iterations` (varsayılan 5000) kez tekrarlanır
8. **Rapor:** Döngü bitince tüm crash'leri gösteren HTML raporu `report.html` olarak üretilir

---

## Temel Tasarım Kararları

1. **Seed Recycling (%30):** Daha önce crash bulan input'lar yeni seed olarak kullanılır → daha fazla varyasyon
2. **Format-Aware Mutasyon:** Saf rastgele mutasyon yerine JSON yapısını anlayan stratejiler → daha anlamlı test case'ler
3. **Ciddiyet Sınıflandırması:** Her crash CRITICAL/MEDIUM/LOW olarak etiketlenir → önceliklendirme
4. **Crash Reproduction:** Her crash `crash_XXXX.bin` olarak kaydedilir → `replay` komutuyla tekrar oynatılabilir
5. **HTML Rapor:** Jinja2 template ile görsel, taranabilir çıktı

## Teknoloji Yığını

| Katman | Teknoloji |
|--------|-----------|
| Fuzzer Motoru | Python 3.12 (stdlib + subprocess) |
| Hedef Program | C (GCC ile derlenir) |
| Test Framework | pytest |
| Raporlama | Jinja2 HTML template |
| Paket Yönetimi | Anaconda (conda) |
