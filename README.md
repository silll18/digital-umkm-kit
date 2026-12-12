# Digital UMKM Kit — MVP

Aplikasi awal pengelolaan UMKM menggunakan Django, Bootstrap 5, dan database SQLite (default) atau MySQL.

## Fitur yang sudah tersedia
- Login Django
- Dashboard Business Insight (ringkasan penjualan, pengeluaran, produk, pelanggan, stok menipis)
- CRUD katalog produk
- Monitoring stok berdasarkan batas minimum
- Pencatatan pengeluaran
- Ringkasan keuangan
- Lima jenis laporan ditampilkan sebagai struktur modul
- Data pelanggan
- Generator draft caption promosi berbasis template (belum AI eksternal)
- Profil bisnis dan katalog publik

## Menjalankan secara lokal
Disarankan Python 3.11+.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Buka http://127.0.0.1:8000/accounts/login/

Buat akun lewat `createsuperuser`, lalu login. Admin tersedia di `/admin/`.

## Menggunakan MySQL
1. Buat database `digital_umkm_kit` dengan charset `utf8mb4`.
2. Install MySQL Server, lalu pasang dependensi opsional dengan `pip install -r requirements-mysql.txt`.
3. Set environment:
   - `DB_ENGINE=mysql`
   - `DB_NAME=digital_umkm_kit`
   - `DB_USER=root`
   - `DB_PASSWORD=password_mysql`
   - `DB_HOST=127.0.0.1`
   - `DB_PORT=3306`
4. Jalankan `python manage.py migrate`.

## Catatan pengembangan penting
Ini adalah MVP fondasi, belum sistem akuntansi final. Laporan neraca, arus kas, perubahan ekuitas, dan CALK yang valid membutuhkan chart of accounts, jurnal debit/kredit, saldo awal, periode laporan, dan aturan penutupan buku. Transaksi penjualan penuh, pengurangan stok otomatis, QR generator, dan integrasi AI API juga merupakan tahap pengembangan berikutnya. Jangan gunakan data demo sebagai laporan keuangan resmi.
