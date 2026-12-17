# KOST GALAK 3D LIVE

Project ini sudah disiapkan untuk diunggah ke GitHub dan dideploy dengan dua layanan:

- **Render** menjalankan FastAPI relay, koneksi TikTokLive, halaman overlay 3D, dan WebSocket.
- **Streamlit Community Cloud** menjalankan dashboard monitoring dan panel simulasi event.

Overlay 3D berasal dari file `overlay.html` yang disertakan. Alur pemrosesan komentar dan gift berasal dari `relay.py` proyek awal, dengan tambahan health check, konfigurasi environment, dan pengamanan endpoint simulasi.

## Struktur folder

```text
kost-galak-3d-live/
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example
├── .env.example
├── .gitignore
├── README.md
├── overlay.html
├── relay.py
├── render.yaml
├── requirements-backend.txt
├── requirements.txt
└── streamlit_app.py
```

## 1. Upload ke GitHub

1. Unduh dan ekstrak ZIP project ini di komputer.
2. Buat repository baru di GitHub, misalnya `kost-galak-3d-live`.
3. Upload **isi folder hasil ekstrak** ke root repository. Jangan hanya mengunggah file ZIP-nya.
4. Pastikan `overlay.html`, `relay.py`, `render.yaml`, `streamlit_app.py`, dan kedua file `requirements` terlihat di halaman utama repository.
5. Repository boleh Public atau Private. Untuk repository Private, pastikan Render dan Streamlit sudah diberi akses ke repository tersebut.

> Jangan pernah mengunggah `.env` atau `.streamlit/secrets.toml` yang berisi token asli.

## 2. Deploy backend di Render

File `render.yaml` sudah disediakan untuk membuat Web Service.

1. Login ke [Render](https://dashboard.render.com/).
2. Pilih **New → Blueprint**.
3. Hubungkan akun GitHub, lalu pilih repository `kost-galak-3d-live`.
4. Render akan membaca `render.yaml`. Saat diminta mengisi `CONTROL_TOKEN`, buat token acak yang panjang dan sulit ditebak. Simpan token itu karena akan dipakai lagi di Streamlit.
5. Pastikan environment variable `TIKTOK_USERNAME` bernilai `@alvn.xd` (ubah bila username akun LIVE berbeda).
6. Jalankan deploy.
7. Setelah selesai, salin URL Web Service Render, contohnya `https://kost-galak-3d-relay.onrender.com`.

Konfigurasi backend yang digunakan:

- Build: `pip install -r requirements-backend.txt`
- Start: `uvicorn relay:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`

Cek `https://URL-RENDER/health`. Respons JSON dengan `"status": "online"` berarti proses relay dapat dijangkau. Ini belum menjamin akun TikTok sedang LIVE atau listener sudah terkoneksi. Lihat field `tiktok_connected` untuk status koneksi TikTok yang dilaporkan library.

## 3. Deploy dashboard di Streamlit Community Cloud

1. Buka [Streamlit Community Cloud](https://share.streamlit.io/).
2. Login menggunakan GitHub.
3. Klik **Create app**.
4. Pilih repository `kost-galak-3d-live`, branch `main`, dan Main file path `streamlit_app.py`.
5. Buka **Advanced settings → Secrets** sebelum menyimpan konfigurasi. Isi dengan dua nilai berikut:

```toml
BACKEND_URL = "https://URL-RENDER-MU.onrender.com"
CONTROL_TOKEN = "TOKEN_YANG_SAMA_DENGAN_RENDER"
```

6. Klik **Deploy**.

`BACKEND_URL` harus berupa URL backend Render, tanpa tambahan `/health` atau `/ws`. `CONTROL_TOKEN` di Streamlit harus sama persis dengan `CONTROL_TOKEN` pada Render.

## 4. Pasang overlay di OBS

1. Di OBS, tambahkan **Browser Source**.
2. Isi URL dengan URL backend Render, misalnya `https://kost-galak-3d-relay.onrender.com`.
3. Atur ukuran menjadi **Width 1080** dan **Height 1920** untuk layout portrait.
4. Aktifkan refresh browser source saat scene menjadi aktif bila dibutuhkan.
5. Buka dashboard Streamlit, lalu kirim komentar/gift simulasi untuk memastikan event masuk ke overlay.

Halaman utama backend Render memang menampilkan `overlay.html`. WebSocket overlay otomatis memakai host yang sama melalui endpoint `/ws`.

## 5. Pengaturan akun TikTok

Default username sudah diisi `@alvn.xd` berdasarkan file awal. Bila akun yang digunakan berbeda, ubah environment variable `TIKTOK_USERNAME` pada Render, lalu lakukan redeploy.

Listener TikTok berjalan ketika backend aktif. Untuk menerima event sungguhan, akun target harus sedang LIVE dan koneksi TikTokLive harus berhasil. Bila event tidak masuk, buka **Render → Logs** untuk melihat pesan koneksi atau error.

TikTokLive adalah library pihak ketiga/tidak resmi dan perilakunya dapat berubah mengikuti perubahan sistem TikTok. Koneksi LIVE tidak dijamin selalu tersedia.

## 6. Menjalankan secara lokal (opsional)

Gunakan Python 3.10 atau lebih baru.

### Backend

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements-backend.txt
```

Atur environment variable `TIKTOK_USERNAME` dan `CONTROL_TOKEN` dari `.env.example` (salin ke `.env`, lalu muat nilainya pada terminal). Kemudian:

```bash
uvicorn relay:app --reload --host 127.0.0.1 --port 8000
```

### Dashboard

Di terminal kedua:

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Untuk dashboard lokal, atur `BACKEND_URL=http://127.0.0.1:8000` serta `CONTROL_TOKEN` yang sama pada environment terminal, atau buat `.streamlit/secrets.toml` lokal. File `secrets.toml` tidak boleh diunggah ke GitHub.

## Troubleshooting singkat

- **Render gagal build:** periksa tab Logs dan pastikan kedua file `requirements-backend.txt` dan `relay.py` berada di root repository.
- **`/health` tidak bisa dibuka:** periksa deploy status, Start Command, dan log Render.
- **Dashboard menampilkan backend tidak terjangkau:** periksa `BACKEND_URL` di Streamlit Secrets.
- **Simulasi mendapat 401:** nilai `CONTROL_TOKEN` di Render dan Streamlit harus sama persis.
- **Simulasi mendapat 503:** `CONTROL_TOKEN` belum diatur di environment Render.
- **Simulasi terkirim tetapi overlay tidak berubah:** pastikan Browser Source mengarah ke root URL Render dan koneksi WebSocket `/ws` tidak diblokir.
- **TikTok tidak mengirim event:** pastikan username benar, akun target sedang LIVE, lalu periksa Render Logs.
- **Overlay tampak kosong:** dashboard dapat mengirim event tes. Status `/health` online sendiri tidak membuktikan akun TikTok sedang LIVE; periksa juga field `tiktok_connected`.

## Endpoint backend

| Endpoint | Kegunaan |
|---|---|
| `GET /` | Menampilkan overlay 3D |
| `GET /health` | Memeriksa proses backend |
| `WS /ws` | Menerima event pada overlay |
| `POST /simulate` | Mengirim event uji coba; wajib header `X-Control-Token` |

## Catatan deployment

Streamlit Community Cloud dan Render merupakan dua deployment terpisah. Streamlit berfungsi sebagai dashboard; Render tetap diperlukan untuk proses FastAPI dan WebSocket. Bila memilih paket hosting gratis, perhatikan batasan paket dan kemungkinan service tidak selalu aktif.
