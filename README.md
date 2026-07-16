# 🤖 Telegram Bot - Bimbingan Mahasiswa S2

Bot Telegram untuk manajemen bimbingan mahasiswa S2 Magister Manajemen UNIKU.

## Features

- ✅ Tambah & kelola mahasiswa bimbingan
- ✅ Catat bimbingan dengan notifikasi real-time
- ✅ Tracking progress mahasiswa
- ✅ Evaluasi & laporan lengkap
- ✅ Multi-user (dosen & mahasiswa)
- ✅ Data persistent (JSON storage)

## Bot Commands

### Dosen:
- `/tambah` - Tambah mahasiswa baru
- `/bimbingan` - Catat bimbingan
- `/list` - Lihat semua mahasiswa
- `/evaluasi` - Status progress
- `/laporan` - Download laporan

### Mahasiswa:
- `/connect NIM` - Connect ke bot
- `/status` - Cek progress
- `/history` - Riwayat bimbingan
- `/submit` - Submit progress update

## Deployment

### Railway (Recommended)

1. Fork/clone repo ini
2. Buat account di [Railway.app](https://railway.app)
3. New Project → Deploy from GitHub
4. Add environment variables:
   - `BOT_TOKEN` - dari @BotFather
   - `DOSEN_ID` - dari @userinfobot
5. Deploy!

### Local Development

```bash
pip install -r requirements.txt
python telegram_bot_bimbingan.py
```

## Environment Variables

```env
BOT_TOKEN=your_bot_token_here
DOSEN_ID=your_telegram_id_here
DEBUG=False
```

## Tech Stack

- Python 3.11
- python-telegram-bot 20.8
- JSON file storage

## Author

**Dr. Yanneri Elfa**  
Kaprodi Magister Manajemen  
Universitas Kuningan

## License

Private - Internal use only
