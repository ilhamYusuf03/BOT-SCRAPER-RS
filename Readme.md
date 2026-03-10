# BOT Scraper & Monitoring Dashboard

Scraper RS Google Knowledge Panel - Dashboard monitoring real-time

---

## Fitur

- Scraping data RS Google Knowledge Panel (nama, alamat, telepon, rating, koordinat, dll)
- Dashboard monitoring real-time dengan live log 
- Kontrol bot langsung dari browser (Start / Stop / Kill)
- Upload CSV input dari dashboard
- Multi-worker dengan delay acak
- Support proxy & CAPTCHA handling
- Resume scraping dari data sebelumnya & retry
- Export dan Download hasil ke CSV
- Headless/Visible

---

## Struktur Folder

```
BOT2/
├── bot/
│   ├── api.py              ← FastAPI backend
│   ├── main.py             ← Entry point scraper
│   ├── Scraper.py          ← Logic scraping + HospitalData
│   ├── RecaptchaSolver.py  ← CAPTCHA handler
│   ├── hospitals.csv       ← Contoh file input
│   └── output.csv          ← Hasil scraping
└── frontend/
    ├── app/
    │   ├── page.tsx              ← Overview + BotControl
    │   ├── logs/page.tsx         ← Log monitor
    │   ├── hospitals/page.tsx    ← Status per RS
    │   ├── output/page.tsx       ← Hasil scraping
    │   ├── settings/page.tsx     ← Pengaturan
    │   └── components/
    │       ├── Sidebar.tsx
    │       └── BotControl.tsx
    ├── hooks/
    │   └── useBotStatus.ts       ← Hook polling + SSE
    └── lib/
        └── api.ts                ← HTTP client
```

---

## Requirement

### Backend
- Python 3.10+
- Playwright (Chromium)
- FastAPI + Uvicorn

```bash
pip install fastapi uvicorn playwright python-multipart
playwright install chromium
```

### Frontend
- Node.js 18+
- Next.js 14

```bash
cd frontend
npm install
```
---

## Cara Menjalankan

### 1. Jalankan Backend

```bash
cd BOT2/bot
uvicorn api:app --reload --port 8000
```

API berjalan di `http://localhost:8000`

### 2. Jalankan Frontend

```bash
cd BOT2/frontend
npm run dev
```

Dashboard berjalan di `http://localhost:3000`

### 3. Jalankan Bot Manual (opsional)

```bash
cd BOT2/bot
python main.py --input hospitals.csv --output output.csv --workers 3 --delay-min 0.5 --delay-max 1.2
```

---


## API Endpoints

| Method | Endpoint | Keterangan |
|---|---|---|
| GET | `/status` | Status bot (running, progress, dll) |
| POST | `/start` | Jalankan bot dengan konfigurasi |
| POST | `/stop` | Hentikan bot (SIGTERM) |
| POST | `/kill` | Force kill bot |
| GET | `/logs` | Ambil log (dengan filter level) |
| GET | `/logs/stream` | SSE real-time log stream |
| DELETE | `/logs` | Hapus semua log |
| GET | `/files` | List file CSV & TXT di folder bot |
| POST | `/upload-csv` | Upload file CSV input |
| GET | `/hospitals` | Status scraping per RS |
| GET | `/output` | Data hasil scraping |

---

