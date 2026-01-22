# Code Blue Web App (PWA)

Progressive Web App untuk trigger Code Blue, dengan autentikasi via Google Apps Script.

## Deployment ke Cloudflare Pages

### 1. Setup Google Apps Script

1. Buka [Google Apps Script](https://script.google.com)
2. Buat project baru
3. Copy isi file `google_apps_script.js` ke editor
4. Edit konfigurasi:
   - `ACCESS_PASSWORD` - sandi akses puskesmas
   - `MQTT_CREDENTIALS` - credentials HiveMQ Anda
5. Deploy:
   - Klik **Deploy** > **New deployment**
   - Type: **Web app**
   - Execute as: **Me**
   - Who has access: **Anyone**
6. Copy URL deployment

### 2. Konfigurasi Web App

Edit file `app.js`, ganti `AUTH_ENDPOINT`:
```javascript
const CONFIG = {
    AUTH_ENDPOINT: 'https://script.google.com/macros/s/YOUR_SCRIPT_ID/exec',
    // ...
};
```

### 3. Generate Icons

Buat icons PNG dari `icons/icon.svg`:
- icon-72.png (72x72)
- icon-96.png (96x96)
- icon-128.png (128x128)
- icon-144.png (144x144)
- icon-152.png (152x152)
- icon-192.png (192x192)
- icon-384.png (384x384)
- icon-512.png (512x512)

Gunakan tool online seperti [realfavicongenerator.net](https://realfavicongenerator.net)

### 4. Deploy ke Cloudflare Pages

1. Push folder `web_app` ke repository GitHub
2. Buka [Cloudflare Dashboard](https://dash.cloudflare.com)
3. Pilih **Pages** > **Create a project**
4. Connect ke GitHub repository
5. Build settings:
   - Build command: (kosong)
   - Build output directory: `/` atau `web_app`
6. Deploy!

## Fitur

- ✅ PWA - dapat diinstall di HP/Desktop
- ✅ Offline support via Service Worker
- ✅ Client-side MQTT via WebSocket
- ✅ Password authentication via Google Apps Script
- ✅ Credential storage di localStorage (90 hari)
- ✅ Responsive design (mobile & desktop)
- ✅ Dark theme matching Android app

## Cara Penggunaan

1. Buka URL Cloudflare Pages di browser
2. Install sebagai PWA (opsional)
3. Masukkan sandi akses puskesmas
4. Pilih zona dan tekan tombol Code Blue
5. Konfirmasi pengiriman

## Catatan

- Port WebSocket HiveMQ adalah **8884** (bukan 8883)
- Credentials disimpan selama 90 hari, setelah itu perlu login ulang
- Gunakan sandi yang berbeda untuk setiap puskesmas
