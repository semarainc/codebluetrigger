# 🏥 Sistem Code Blue Trigger

> Sistem Notifikasi Darurat Code Blue untuk Puskesmas Kubu I

## TechStack
[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-green.svg)](https://pypi.org/project/PyQt5/)
[![Kivy](https://img.shields.io/badge/Kivy-2.2+-orange.svg)](https://kivy.org)

---

## 📋 Gambaran Umum

Sistem notifikasi darurat berbasis MQTT yang terdiri dari 3 komponen utama:

| Komponen               | Platform      | Teknologi  | Fungsi                                      |
| ---------------------- | ------------- | ---------- | ------------------------------------------- |
| **Aplikasi Windows**   | Windows 10/11 | PyQt5      | Menerima trigger & memutar audio pengumuman |
| **Aplikasi Android**   | Android 7+    | Kivy       | Mengirim trigger dari HP petugas            |
| **Aplikasi Web (PWA)** | Browser       | JavaScript | Alternatif trigger via browser              |

### Arsitektur Sistem

```
┌─────────────────┐     MQTT      ┌─────────────────┐
│  Aplikasi       │──────────────▶│                 │
│  Android        │               │   HiveMQ Cloud  │
│  (Publisher)    │               │   (3 Cluster)   │
└─────────────────┘               │                 │
                                  │                 │
┌─────────────────┐               │                 │
│  Aplikasi Web   │──────────────▶│                 │               
│  (PWA)          │               └────────┬────────┘
└─────────────────┘                        │
                                           ▼
                                  ┌─────────────────┐
                                  │  Aplikasi       │     Audio
                                  │  Windows        │──────────────▶ Speaker
                                  │  (Subscriber)   │              (Pusat Info)
                                  └─────────────────┘
```

---

## 📁 Struktur Proyek

```
codeblue/
├── shared/                    # Modul bersama
│   ├── config.py             # Konfigurasi MQTT multi-cluster
│   ├── constants.py          # Konstanta (zona, topik, warna)
│   └── message.py            # Skema pesan (Pydantic)
│
├── windows_app/              # Aplikasi Windows (Subscriber)
│   ├── main.py               # Titik masuk + single instance
│   ├── mqtt_client.py        # Subscriber MQTT multi-cluster
│   ├── audio_manager.py      # Antrean & pemutaran audio
│   ├── settings_manager.py   # Manajemen konfigurasi
│   ├── event_logger.py       # Pencatatan event
│   ├── ui/                   # Antarmuka PyQt5
│   │   ├── main_window.py    # Jendela utama
│   │   └── settings_dialog.py # Dialog pengaturan
│   ├── assets/               # Audio & ikon
│   │   ├── audio/            # File MP3 per zona
│   │   └── icon.png          # Ikon aplikasi
│   ├── installer/            # Installer Windows
│   │   ├── installer.py      # Wizard installer PyQt5
│   │   ├── uninstaller.py    # Uninstaller
│   │   ├── build_installer.py # Otomatisasi build
│   │   └── *.spec            # Spec PyInstaller
│   ├── codeblue_config.json  # Konfigurasi cluster
│   └── requirements.txt      # Dependensi
│
├── android_app/              # Aplikasi Android (Publisher)
│   ├── main.py               # Titik masuk aplikasi Kivy
│   ├── buildozer.spec        # Konfigurasi build
│   ├── assets/               # Font & ikon
│   └── requirements.txt      # Dependensi
│
├── web_app/                  # Progressive Web App (Publisher)
│   ├── index.html            # HTML utama
│   ├── app.js                # Logika JavaScript
│   ├── styles.css            # Styling
│   ├── manifest.json         # Manifest PWA
│   ├── sw.js                 # Service Worker
│   ├── google_apps_script.js # Endpoint autentikasi (deploy ke GAS)
│   └── icons/                # Ikon PWA
│
├── generate_audio.py         # Script generate audio TTS
└── test_publisher.py         # Utilitas pengujian
```

---

## 🎯 Zona (Lokasi)

| Zona             | File Audio                      | Deskripsi               |
| ---------------- | ------------------------------- | ----------------------- |
| IGD              | `codeblue_igd.mp3`              | Instalasi Gawat Darurat |
| Rawat Inap       | `codeblue_rawat_inap.mp3`       | Ruang rawat inap        |
| Rawat Jalan      | `codeblue_rawat_jalan.mp3`      | Poliklinik              |
| Laboratorium     | `codeblue_laboratorium.mp3`     | Laboratorium            |
| Parkir           | `codeblue_parkir.mp3`           | Area parkir             |
| Ruang Tata Usaha | `codeblue_ruang_tata_usaha.mp3` | Kantor TU               |

---

## 🔧 Instalasi & Build

### Prasyarat

```bash
# Python 3.9 atau lebih baru
python --version

# Buat virtual environment
python -m venv env
source env/bin/activate  # Linux/Mac
# atau
.\env\Scripts\activate   # Windows
```

---

### 1️⃣ Aplikasi Windows (Announcer)

#### Pengembangan

```bash
cd windows_app

# Install dependensi
pip install -r requirements.txt
# Dependensi: PyQt5, paho-mqtt, pygame, pyinstaller, pillow

# Jalankan
python main.py
```

#### Build Executable (CodeBlueAnnouncer.exe ONLY)

```bash
cd windows_app

# Buat executable tunggal
pyinstaller --clean CodeBlueAnnouncer.spec
# Output: dist/CodeBlueAnnouncer.exe
```

#### Build Installer + CodeBlueAnnouncer.exe (Hanya Windows)

```bash
cd windows_app

# Build installer lengkap
python installer/build_installer.py

# Output: installer/dist/CodeBlueInstaller.exe
# - Termasuk splash screen
# - Termasuk uninstaller
# - Elevasi UAC
# - Shortcut Desktop & Start Menu
```

#### Konfigurasi

Edit `codeblue_config.json`:

```json
{
  "clusters": [
    {
      "name": "Cluster 1",
      "broker": "broker-anda.hivemq.cloud",
      "port": 8883,
      "username": "subscriber",
      "password": "PasswordAnda!",
      "enabled": true
    }
  ],
  "auto_start": false
}
```

---

### 2️⃣ Aplikasi Android (Trigger)

#### Pengembangan

```bash
cd android_app

# Install dependensi
pip install -r requirements.txt

# Jalankan di desktop (untuk pengujian)
python main.py
```

#### Build APK (Membutuhkan Linux/WSL)

```bash
cd android_app

# Install Buildozer
pip install buildozer

# Build APK debug
buildozer -v android debug

# Output: bin/codebluetrigger-*-debug.apk
```

#### Build APK Release

```bash
# Generate keystore (hanya pertama kali)
keytool -genkey -v -keystore my-release-key.keystore -alias alias_name -keyalg RSA -keysize 2048 -validity 10000

# Build release
buildozer android release
```

#### Konfigurasi Kredensial

Edit `MQTT_CLUSTERS` di `main.py`:

```python
MQTT_CLUSTERS = [
    {
        "broker": "broker-anda.hivemq.cloud",
        "port": 8883,
        "username": "publisher",  # Akun publisher
        "password": "PasswordAnda!",
    },
    # ... tambahkan cluster lain untuk redundansi
]
```

---

### 3️⃣ Aplikasi Web (PWA)

#### Pengembangan (Localhost)

```bash
cd web_app

# Jalankan dengan web server apapun
python -m http.server 8000
# Buka http://localhost:8000
```

#### Opsi Deployment

Aplikasi Web bisa di-host di **Cloudflare Pages** atau **GitHub Pages**:

##### Opsi A: Cloudflare Pages (Direkomendasikan)

1. Push folder `web_app/` ke repositori GitHub
2. Login ke [Cloudflare Dashboard](https://dash.cloudflare.com/)
3. Pilih **Pages** → **Create a project** → **Connect to Git**
4. Pilih repositori dan branch
5. Pengaturan build:
   - Framework preset: `None`
   - Build command: _(kosongkan)_
   - Build output directory: `web_app`
6. Klik **Save and Deploy**
7. Akses via `https://nama-proyek-anda.pages.dev`

##### Opsi B: GitHub Pages

1. Push folder `web_app/` ke repositori GitHub
2. Rename `web_app/` menjadi `docs/` (atau pindahkan isinya ke root)
3. Pergi ke **Settings** → **Pages**
4. Source: `Deploy from a branch`
5. Branch: `main` / Folder: `/docs` (atau `/root`)
6. Simpan dan tunggu deploy
7. Akses via `https://username.github.io/nama-repo`

> **Catatan**: GitHub Pages membutuhkan file di root atau `/docs`. Cloudflare Pages lebih fleksibel.

#### Setup Google Apps Script (Autentikasi)

1. Buka [script.google.com](https://script.google.com)
2. Buat project baru
3. Paste isi `google_apps_script.js`
4. Edit `CONFIG`:
   ```javascript
   const CONFIG = {
       ACCESS_PASSWORD: 'password-anda-disini',
       MQTT_CLUSTERS: [
           {
               broker: 'broker-anda.hivemq.cloud',
               port: 8884,  // Port WebSocket
               username: 'publisher',
               password: 'PasswordAnda!'
           }
       ]
   };
   ```
5. Deploy sebagai Web App:
   - Execute as: Me
   - Who has access: Anyone
6. Salin URL ke `CONFIG.AUTH_ENDPOINT` di `app.js`

---

## 📡 Konfigurasi MQTT

### ⚠️ Catatan: Minimal 3 Cluster

> **Aplikasi Android dan Web membutuhkan minimal 3 cluster MQTT** untuk redundansi.
> Jika salah satu cluster down, aplikasi akan otomatis failover ke cluster berikutnya.

### Rekomendasi Hosting MQTT Gratis

| Provider         | Tier Gratis                | Cluster                      | Website                                                       |
| ---------------- | -------------------------- | ---------------------------- | ------------------------------------------------------------- |
| **HiveMQ Cloud** | 100 koneksi, 10GB/bulan    | ✅ Bisa buat 3 cluster gratis | [hivemq.com/cloud](https://www.hivemq.com/mqtt-cloud-broker/) |
| EMQX Cloud       | 1M menit sesi/bulan        | Terbatas                     | [emqx.com](https://www.emqx.com/en/cloud)                     |
| CloudMQTT        | Paket Cute Cat (5 koneksi) | ❌ Tidak cukup                | [cloudmqtt.com](https://www.cloudmqtt.com/)                   |

**Rekomendasi: HiveMQ Cloud** - Gratis, mudah setup, mendukung TLS, dan bisa buat multiple cluster dengan akun berbeda.

### Topik

```
puskesmas/codeblue/trigger
```

### Format Pesan

```json
{
  "event_id": "string-uuid",
  "type": "CODE_BLUE",
  "zone": "IGD",
  "device_id": "uuid-perangkat",
  "timestamp": 1705881234
}
```

### Setup HiveMQ Cloud

1. Buat **3 akun berbeda** di [HiveMQ Cloud](https://console.hivemq.cloud/) (gunakan email berbeda)
2. Untuk **setiap akun**, buat 1 cluster (tier gratis = 1 cluster/akun)
3. Di setiap cluster, buat 2 kredensial:
   - `akun1` / `passakun1` → untuk Aplikasi Windows
   - `akun2` / `passakun2` → untuk Aplikasi Android/Web
4. Catat URL broker untuk setiap cluster:
   - `xxx.s1.eu.hivemq.cloud`
   - `yyy.s1.eu.hivemq.cloud`
   - `zzz.s1.eu.hivemq.cloud`
5. Port:
   - `8883` - MQTT over TLS (Android/Windows)
   - `8884` - WebSocket over TLS (Web)

### Redundansi Multi-Cluster

Sistem menggunakan 3 cluster untuk redundansi:

| Cluster   | Peran    | Failover                |
| --------- | -------- | ----------------------- |
| Cluster 1 | Primer   | -                       |
| Cluster 2 | Sekunder | Jika Cluster 1 down     |
| Cluster 3 | Tersier  | Jika Cluster 1 & 2 down |

---

## 🎵 Generate File Audio

```bash
# Install gTTS
pip install gtts

# Generate semua file audio
python generate_audio.py

# Output: windows_app/assets/audio/*.mp3
```

---

## 🧪 Pengujian

### Uji Koneksi MQTT

```bash
python test_publisher.py
```

### Uji Alur Manual

1. Jalankan Aplikasi Windows
2. Cek semua 3 cluster terhubung (✓ hijau)
3. Kirim trigger dari Aplikasi Android/Web
4. Verifikasi audio diputar di Windows

---

## 📱 Tangkapan Layar

### Aplikasi Windows (Announcer)
- Integrasi system tray
- Indikator status multi-cluster
- Penampil log event
- Dialog pengaturan

### Aplikasi Android (Trigger)
- Tombol trigger merah besar
- Pemilih zona
- Status Online/Offline
- Perlindungan cooldown

### Aplikasi Web (PWA)
- Antarmuka ramah mobile
- Tema gelap
- Autentikasi password
- Dapat diinstall sebagai aplikasi

---

## 🔒 Keamanan

- Semua koneksi MQTT menggunakan TLS
- Aplikasi web menggunakan autentikasi password via Google Apps Script
- Kredensial disimpan dengan aman (tidak di repositori)
- Tidak ada data sensitif di penyimpanan sisi klien

---

## 🐛 Pemecahan Masalah

### Aplikasi Windows tidak bisa terhubung
1. Cek firewall tidak memblokir port 8883
2. Verifikasi kredensial di `codeblue_config.json`
3. Uji koneksi dengan `test_publisher.py`

### Single Instance tidak bekerja
- Aplikasi menggunakan Windows Mutex + Socket
- Jika stuck, matikan proses via Task Manager
- Port 47891 harus tersedia (available)

### Build APK Android gagal
- Pastikan menggunakan Linux/WSL
- Install Android SDK & NDK
- Cek log di `.buildozer/logs/`

### Error CORS Aplikasi Web
1. Redeploy Google Apps Script
2. Update URL di `app.js`
3. Gunakan `Content-Type: text/plain`

---

## 📄 Lisensi

MIT License

## Penggunaan

Puskesmas Kubu I Karangasem

---

## 👨‍💻 Kredit

Dikembangkan oleh **@semarainc** - Semara Incorporated

- GitHub: [github.com/semarainc](https://github.com/semarainc)
- © 2026
