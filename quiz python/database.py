"""
database.py - Lapisan data SQLite untuk toko buku BukuKita (data fiktif).

Berisi: akun pengguna (kata sandi di-hash PBKDF2), produk, wishlist, voucher,
pesanan beserta statusnya, dan statistik untuk panel admin.
File database dibuat otomatis (bukukita.db) di folder yang sama saat pertama dijalankan.
Akun admin demo: admin@bukukita.test / Admin123!
"""

import datetime
import hashlib
import hmac
import os
import random
import re
import sqlite3
import time
from contextlib import contextmanager

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bukukita.db")

STATUS = ["Menunggu Pembayaran", "Dikemas", "Dikirim", "Selesai"]
STATUS_BATAL = "Dibatalkan"
SEMUA_STATUS = STATUS + [STATUS_BATAL]

KURIR = {"Reguler (3-5 hari)": 15000, "Express (1-2 hari)": 30000, "Same Day (hari ini)": 45000}
PEMBAYARAN = ["Transfer Bank (Virtual Account)", "Kartu Kredit/Debit", "E-Wallet", "Bayar di Tempat (COD)"]
MIN_GRATIS_ONGKIR = 150000

VOUCHER = {
    "BUKUBARU": "Diskon 10% (maks. Rp30.000)",
    "HEMAT25": "Potongan Rp25.000 (min. belanja Rp150.000)",
    "GRATISONGKIR": "Potongan ongkir hingga Rp15.000",
}

# judul, penulis, kategori, harga, diskon, terjual, rating, stok, deskripsi, warna, seksi
SEED_PRODUK = [
    ("Petualangan Si Kancil: Hutan Rahasia", "Dewi Lestari", "Buku", 99000, 25, 520, 5.0, 40,
     "Kisah petualangan seru Si Kancil menjelajahi hutan rahasia bersama teman-temannya.", "#2E7D6B", "terlaris"),
    ("Belajar Python dari Nol", "Andi Pratama", "Buku", 120000, 20, 340, 4.8, 35,
     "Panduan pemula memahami dasar pemrograman Python lengkap dengan latihan soal.", "#1F4E8C", "terlaris"),
    ("Resep Nusantara Sehari-hari", "Sari Wulandari", "Buku", 85000, 15, 210, 4.6, 28,
     "Kumpulan resep masakan Nusantara yang mudah dibuat di rumah.", "#C4572B", "terlaris"),
    ("Matematika Asyik SMP Kelas 7", "Budi Santoso", "Buku", 75000, 10, 180, 4.5, 50,
     "Buku pendamping belajar matematika dengan penjelasan ringan dan contoh soal.", "#7B4FA0", "terlaris"),
    ("Hujan di Bulan Desember", "Rina Kusuma", "Buku", 89000, 30, 460, 4.9, 22,
     "Novel romansa tentang pertemuan kembali dua sahabat lama di kota kecil.", "#3A5BA9", "terlaris"),
    ("Sejarah Indonesia Modern", "Hadi Wijaya", "Buku", 135000, 25, 95, 4.7, 18,
     "Ulasan lengkap perjalanan sejarah Indonesia sejak masa kemerdekaan.", "#8C5A2B", "terlaris"),
    ("Atomic Kebiasaan Kecil", "Raka Mahendra", "Buku", 98000, 20, 610, 4.8, 60,
     "Cara membangun kebiasaan baik lewat langkah kecil yang konsisten.", "#D98E04", "terlaris"),
    ("Algoritma dan Struktur Data", "Eko Nugroho", "Buku", 145000, 15, 120, 4.7, 25,
     "Dasar algoritma, rekursi, pohon, dan graf dengan contoh kode Python.", "#0E7C86", "baru"),
    ("Dasar Jaringan Komputer", "Eko Nugroho", "Buku", 110000, 20, 60, 4.6, 30,
     "Pengantar konsep jaringan komputer untuk mahasiswa dan pemula.", "#2D3E50", "baru"),
    ("Kisah Seribu Pulau", "Maya Anggraini", "Buku", 79000, 0, 75, 4.4, 33,
     "Kumpulan cerita pendek dari berbagai pulau di Nusantara.", "#B83280", "baru"),
    ("Desain UI/UX untuk Pemula", "Nadia Putri", "Buku", 115000, 10, 45, 4.6, 20,
     "Prinsip desain antarmuka dan pengalaman pengguna dengan studi kasus.", "#E4572E", "baru"),
    ("Filosofi Teras Kopi", "Yoga Pratama", "Buku", 92000, 0, 150, 4.7, 38,
     "Renungan ringan tentang hidup, kerja, dan secangkir kopi.", "#5C4033", "baru"),
    ("Pulpen Gel Biru 0.5 mm", "Menulisku", "Alat Tulis", 8900, 30, 700, 4.5, 300,
     "Pulpen gel tinta biru, halus dan cepat kering.", "#2B6CB0", "brand"),
    ("Kertas Origami 50 Lembar", "Menulisku", "Alat Tulis", 18800, 0, 400, 4.6, 150,
     "Kertas origami warna-warni ukuran 16x16 cm.", "#E05D8B", "brand"),
    ("Krayon Minyak 48 Warna", "Menulisku", "Alat Tulis", 194000, 0, 120, 4.7, 25,
     "Krayon minyak 48 warna untuk menggambar dan mewarnai.", "#F2A900", "brand"),
    ("Buku Catatan Dot Grid A5", "Menulisku", "Alat Tulis", 45000, 10, 250, 4.8, 80,
     "Buku catatan dot grid, kertas tebal tidak tembus.", "#3D6B5E", "brand"),
    ("Ransel Sekolah Junior Navy", "Tasku", "Tas", 429000, 60, 55, 4.7, 15,
     "Ransel ringan dengan banyak kantong untuk anak sekolah.", "#23395B", "sale"),
    ("Ransel Kantor Hitam Primo", "Tasku", "Tas", 399000, 60, 22, 4.6, 12,
     "Ransel kantor muat laptop 14 inci, bahan tahan air.", "#2B2B2B", "sale"),
    ("Tas Belanja Kain", "BukuKita", "Tas", 9900, 0, 800, 4.8, 500,
     "Tas belanja kain ramah lingkungan, kuat dan bisa dicuci.", "#8AA37B", "brand"),
    ("Gantungan Kunci Boneka Jagung", "Kukita", "Mainan", 49000, 50, 70, 4.5, 40,
     "Gantungan kunci boneka lucu, cocok untuk tas dan kunci.", "#F2C14E", "sale"),
    ("Gantungan Kunci Beruang Bunga", "Kukita", "Mainan", 59900, 50, 55, 4.4, 35,
     "Boneka mini beruang membawa bunga, bahan lembut.", "#F28FAD", "sale"),
    ("Mouse Nirkabel Mini", "Teknoku", "Teknologi", 79000, 35, 150, 4.5, 45,
     "Mouse nirkabel ringkas dengan baterai awet.", "#4A5568", "sale"),
    ("Headset Belajar Bluetooth", "Teknoku", "Teknologi", 199000, 40, 85, 4.4, 20,
     "Headset nyaman untuk belajar dan rapat daring.", "#6B46C1", "sale"),
    ("Botol Minum Olahraga 750 ml", "Aktifku", "Olahraga", 69000, 30, 210, 4.6, 60,
     "Botol minum bebas BPA dengan tutup anti bocor.", "#0EA5E9", "sale"),
    ("Matras Yoga Anti Slip", "Aktifku", "Olahraga", 159000, 35, 90, 4.5, 24,
     "Matras yoga tebal 6 mm, permukaan anti slip.", "#14B8A6", "sale"),
]


# ---------------------------------------------------------------- UTILITAS
@contextmanager
def db():
    c = sqlite3.connect(DB_FILE)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def sekarang():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def hash_password(password, salt=None):
    salt = salt or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
    return salt, h


def cek_password(password, salt, tersimpan):
    return hmac.compare_digest(hash_password(password, salt)[1], tersimpan)


def validasi_email(email):
    return bool(re.fullmatch(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", email or ""))


def kekuatan_password(pw):
    """Kembalikan (skor 0-4, label)."""
    skor = 0
    if len(pw) >= 8:
        skor += 1
    if re.search(r"[a-z]", pw) and re.search(r"[A-Z]", pw):
        skor += 1
    if re.search(r"\d", pw):
        skor += 1
    if re.search(r"[^A-Za-z0-9]", pw) and len(pw) >= 8:
        skor += 1
    if not pw:
        return 0, ""
    return skor, ["Terlalu lemah", "Lemah", "Cukup", "Kuat", "Sangat kuat"][skor]


def harga_akhir(p):
    return p["harga"] * (100 - p["diskon"]) // 100


def init_db():
    with db() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
                salt TEXT NOT NULL, pw_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                telepon TEXT DEFAULT '', alamat TEXT DEFAULT '',
                kota TEXT DEFAULT '', kodepos TEXT DEFAULT '',
                dibuat TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS produk(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                judul TEXT NOT NULL, penulis TEXT, kategori TEXT,
                harga INTEGER NOT NULL, diskon INTEGER DEFAULT 0,
                terjual INTEGER DEFAULT 0, rating REAL DEFAULT 4.5,
                stok INTEGER DEFAULT 0, deskripsi TEXT DEFAULT '',
                warna TEXT DEFAULT '#0B5FA5', seksi TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS wishlist(
                user_id INTEGER, produk_id INTEGER, PRIMARY KEY(user_id, produk_id));
            CREATE TABLE IF NOT EXISTS pesanan(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                no_pesanan TEXT UNIQUE, user_id INTEGER, tanggal TEXT,
                nama TEXT, telepon TEXT, alamat TEXT, kota TEXT, kodepos TEXT,
                kurir TEXT, ongkir INTEGER, pembayaran TEXT, voucher TEXT,
                potongan INTEGER, subtotal INTEGER, total INTEGER, status TEXT);
            CREATE TABLE IF NOT EXISTS item_pesanan(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pesanan_id INTEGER, produk_id INTEGER, judul TEXT,
                harga INTEGER, jumlah INTEGER);
            """
        )
        if c.execute("SELECT COUNT(*) FROM produk").fetchone()[0] == 0:
            c.executemany(
                "INSERT INTO produk(judul,penulis,kategori,harga,diskon,terjual,rating,stok,deskripsi,warna,seksi)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                SEED_PRODUK,
            )
        if c.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0] == 0:
            salt, h = hash_password("Admin123!")
            c.execute(
                "INSERT OR IGNORE INTO users(nama,email,salt,pw_hash,role,dibuat) VALUES(?,?,?,?,?,?)",
                ("Admin BukuKita", "admin@bukukita.test", salt, h, "admin", sekarang()),
            )


# ---------------------------------------------------------------- AKUN
_gagal = {}  # email -> (jumlah gagal, waktu terakhir)
BATAS_GAGAL = 5
JEDA_KUNCI = 30  # detik


def daftar(nama, email, password):
    nama, email = (nama or "").strip(), (email or "").strip().lower()
    if len(nama) < 3:
        return None, "Nama minimal 3 karakter."
    if not validasi_email(email):
        return None, "Format email tidak valid."
    if len(password) < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return None, "Kata sandi minimal 8 karakter dan mengandung huruf serta angka."
    with db() as c:
        if c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            return None, "Email sudah terdaftar. Silakan masuk."
        salt, h = hash_password(password)
        cur = c.execute(
            "INSERT INTO users(nama,email,salt,pw_hash,role,dibuat) VALUES(?,?,?,?,'user',?)",
            (nama, email, salt, h, sekarang()),
        )
        uid = cur.lastrowid
    return ambil_user(uid), "Pendaftaran berhasil."


def login(email, password):
    email = (email or "").strip().lower()
    if not email or not password:
        return None, "Email dan kata sandi wajib diisi."
    jumlah, waktu = _gagal.get(email, (0, 0))
    if jumlah >= BATAS_GAGAL:
        sisa = int(JEDA_KUNCI - (time.time() - waktu))
        if sisa > 0:
            return None, f"Terlalu banyak percobaan. Coba lagi dalam {sisa} detik."
        jumlah = 0
    with db() as c:
        r = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if r and cek_password(password, r["salt"], r["pw_hash"]):
        _gagal.pop(email, None)
        return ambil_user(r["id"]), "Berhasil masuk."
    _gagal[email] = (jumlah + 1, time.time())
    sisa_coba = BATAS_GAGAL - (jumlah + 1)
    tambahan = f" Sisa percobaan: {sisa_coba}." if sisa_coba > 0 else " Akun dikunci sementara."
    return None, "Email atau kata sandi salah." + tambahan


def ambil_user(uid):
    with db() as c:
        r = c.execute(
            "SELECT id,nama,email,role,telepon,alamat,kota,kodepos,dibuat FROM users WHERE id=?", (uid,)
        ).fetchone()
    return dict(r) if r else None


def ubah_profil(uid, nama, telepon, alamat, kota, kodepos):
    nama = (nama or "").strip()
    if len(nama) < 3:
        return False, "Nama minimal 3 karakter."
    if telepon and not re.fullmatch(r"\d{9,14}", telepon):
        return False, "Nomor telepon harus 9-14 digit angka."
    with db() as c:
        c.execute(
            "UPDATE users SET nama=?,telepon=?,alamat=?,kota=?,kodepos=? WHERE id=?",
            (nama, telepon, alamat, kota, kodepos, uid),
        )
    return True, "Profil berhasil diperbarui."


def ganti_password(uid, lama, baru):
    with db() as c:
        r = c.execute("SELECT salt,pw_hash FROM users WHERE id=?", (uid,)).fetchone()
        if not r or not cek_password(lama, r["salt"], r["pw_hash"]):
            return False, "Kata sandi lama salah."
        if len(baru) < 8 or not re.search(r"[A-Za-z]", baru) or not re.search(r"\d", baru):
            return False, "Kata sandi baru minimal 8 karakter, mengandung huruf dan angka."
        salt, h = hash_password(baru)
        c.execute("UPDATE users SET salt=?,pw_hash=? WHERE id=?", (salt, h, uid))
    return True, "Kata sandi berhasil diganti."


def daftar_user():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT id,nama,email,role,dibuat FROM users ORDER BY id")]


# ---------------------------------------------------------------- PRODUK
def cari_produk(kategori=None, kata="", promo=False):
    sql, ps = "SELECT * FROM produk WHERE 1=1", []
    if kategori:
        sql += " AND kategori=?"
        ps.append(kategori)
    if promo:
        sql += " AND diskon>0"
    if kata:
        sql += " AND (judul LIKE ? OR penulis LIKE ? OR kategori LIKE ?)"
        k = f"%{kata}%"
        ps += [k, k, k]
    sql += " ORDER BY terjual DESC"
    with db() as c:
        return [dict(r) for r in c.execute(sql, ps)]


def produk_seksi(seksi, limit=5):
    urut = "diskon DESC, terjual DESC" if seksi == "sale" else "terjual DESC"
    with db() as c:
        return [dict(r) for r in c.execute(f"SELECT * FROM produk WHERE seksi=? ORDER BY {urut} LIMIT ?", (seksi, limit))]


def ambil_produk(pid):
    with db() as c:
        r = c.execute("SELECT * FROM produk WHERE id=?", (pid,)).fetchone()
    return dict(r) if r else None


def produk_serupa(pid, limit=5):
    p = ambil_produk(pid)
    if not p:
        return []
    with db() as c:
        rows = c.execute(
            "SELECT * FROM produk WHERE kategori=? AND id<>? ORDER BY terjual DESC LIMIT ?", (p["kategori"], pid, limit)
        ).fetchall()
    return [dict(r) for r in rows]


def saran(kata, limit=6):
    k = f"%{kata}%"
    with db() as c:
        rows = c.execute(
            "SELECT id,judul,penulis FROM produk WHERE judul LIKE ? OR penulis LIKE ? ORDER BY terjual DESC LIMIT ?",
            (k, k, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def simpan_produk(data, pid=None):
    """Tambah (pid None) atau ubah produk. Dipakai panel admin."""
    try:
        harga, diskon, stok = int(data["harga"]), int(data["diskon"] or 0), int(data["stok"] or 0)
    except (ValueError, KeyError):
        return False, "Harga, diskon, dan stok harus berupa angka."
    if not (data.get("judul") or "").strip():
        return False, "Judul wajib diisi."
    if harga <= 0 or not (0 <= diskon <= 90) or stok < 0:
        return False, "Harga harus > 0, diskon 0-90, stok tidak boleh negatif."
    warna = data.get("warna") or "#0B5FA5"
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", warna):
        return False, "Warna harus berformat #RRGGBB."
    nilai = (data["judul"].strip(), data.get("penulis", ""), data.get("kategori", "Buku"), harga, diskon, stok,
             data.get("deskripsi", ""), warna, data.get("seksi", ""))
    with db() as c:
        if pid is None:
            c.execute(
                "INSERT INTO produk(judul,penulis,kategori,harga,diskon,stok,deskripsi,warna,seksi,terjual,rating)"
                " VALUES(?,?,?,?,?,?,?,?,?,0,4.5)", nilai)
        else:
            c.execute(
                "UPDATE produk SET judul=?,penulis=?,kategori=?,harga=?,diskon=?,stok=?,deskripsi=?,warna=?,seksi=?"
                " WHERE id=?", nilai + (pid,))
    return True, "Produk disimpan."


def hapus_produk(pid):
    with db() as c:
        c.execute("DELETE FROM produk WHERE id=?", (pid,))
        c.execute("DELETE FROM wishlist WHERE produk_id=?", (pid,))


# ---------------------------------------------------------------- WISHLIST
def toggle_wishlist(uid, pid):
    """Balik status wishlist. Kembalikan True jika sekarang masuk wishlist."""
    with db() as c:
        ada = c.execute("SELECT 1 FROM wishlist WHERE user_id=? AND produk_id=?", (uid, pid)).fetchone()
        if ada:
            c.execute("DELETE FROM wishlist WHERE user_id=? AND produk_id=?", (uid, pid))
            return False
        c.execute("INSERT INTO wishlist(user_id,produk_id) VALUES(?,?)", (uid, pid))
        return True


def id_wishlist(uid):
    with db() as c:
        return {r["produk_id"] for r in c.execute("SELECT produk_id FROM wishlist WHERE user_id=?", (uid,))}


def daftar_wishlist(uid):
    with db() as c:
        rows = c.execute(
            "SELECT p.* FROM produk p JOIN wishlist w ON w.produk_id=p.id WHERE w.user_id=? ORDER BY p.judul", (uid,)
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- ONGKIR, VOUCHER, PESANAN
def hitung_ongkir(kurir, subtotal):
    dasar = KURIR.get(kurir, 15000)
    if kurir == "Reguler (3-5 hari)" and subtotal >= MIN_GRATIS_ONGKIR:
        return 0
    return dasar


def hitung_voucher(kode, subtotal, ongkir):
    """Kembalikan (valid, pesan, potongan)."""
    kode = (kode or "").strip().upper()
    if not kode:
        return True, "", 0
    if kode == "BUKUBARU":
        return True, "Diskon 10% diterapkan.", min(subtotal * 10 // 100, 30000)
    if kode == "HEMAT25":
        if subtotal < 150000:
            return False, "Voucher HEMAT25 butuh belanja minimal Rp150.000.", 0
        return True, "Potongan Rp25.000 diterapkan.", 25000
    if kode == "GRATISONGKIR":
        return True, "Potongan ongkir diterapkan.", min(ongkir, 15000)
    return False, "Kode voucher tidak dikenal.", 0


def _nomor_baru(c):
    while True:
        no = "BK" + datetime.datetime.now().strftime("%y%m%d") + f"{random.randint(0, 9999):04d}"
        if not c.execute("SELECT 1 FROM pesanan WHERE no_pesanan=?", (no,)).fetchone():
            return no


def buat_pesanan(uid, keranjang, data, kurir, pembayaran, kode_voucher=""):
    """keranjang: {produk_id: jumlah}. Kembalikan (True, no_pesanan) atau (False, pesan)."""
    if not keranjang:
        return False, "Keranjang kosong."
    if kurir not in KURIR or pembayaran not in PEMBAYARAN:
        return False, "Metode pengiriman atau pembayaran tidak valid."
    with db() as c:
        baris, subtotal = [], 0
        for pid, qty in keranjang.items():
            p = c.execute("SELECT * FROM produk WHERE id=?", (pid,)).fetchone()
            if not p:
                return False, "Ada produk yang sudah tidak tersedia."
            if qty < 1 or p["stok"] < qty:
                return False, f'Stok "{p["judul"]}" tidak cukup (sisa {p["stok"]}).'
            harga = harga_akhir(dict(p))
            subtotal += harga * qty
            baris.append((p["id"], p["judul"], harga, qty))
        ongkir = hitung_ongkir(kurir, subtotal)
        valid, pesan, potongan = hitung_voucher(kode_voucher, subtotal, ongkir)
        if not valid:
            return False, pesan
        total = max(0, subtotal + ongkir - potongan)
        status = "Dikemas" if pembayaran.startswith("Bayar di Tempat") else "Menunggu Pembayaran"
        no = _nomor_baru(c)
        cur = c.execute(
            "INSERT INTO pesanan(no_pesanan,user_id,tanggal,nama,telepon,alamat,kota,kodepos,kurir,ongkir,"
            "pembayaran,voucher,potongan,subtotal,total,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (no, uid, sekarang(), data["nama"], data["telepon"], data["alamat"], data["kota"], data.get("kodepos", ""),
             kurir, ongkir, pembayaran, (kode_voucher or "").upper(), potongan, subtotal, total, status),
        )
        pesanan_id = cur.lastrowid
        for pid, judul, harga, qty in baris:
            c.execute("INSERT INTO item_pesanan(pesanan_id,produk_id,judul,harga,jumlah) VALUES(?,?,?,?,?)",
                      (pesanan_id, pid, judul, harga, qty))
            c.execute("UPDATE produk SET stok=stok-? WHERE id=?", (qty, pid))
    return True, no


def daftar_pesanan(uid=None):
    sql = ("SELECT p.*, (SELECT SUM(jumlah) FROM item_pesanan i WHERE i.pesanan_id=p.id) AS jumlah_item,"
           " (SELECT email FROM users u WHERE u.id=p.user_id) AS email FROM pesanan p")
    ps = []
    if uid is not None:
        sql += " WHERE p.user_id=?"
        ps.append(uid)
    sql += " ORDER BY p.id DESC"
    with db() as c:
        return [dict(r) for r in c.execute(sql, ps)]


def ambil_pesanan(no):
    with db() as c:
        p = c.execute("SELECT * FROM pesanan WHERE no_pesanan=?", (no,)).fetchone()
        if not p:
            return None, []
        items = c.execute("SELECT * FROM item_pesanan WHERE pesanan_id=?", (p["id"],)).fetchall()
    return dict(p), [dict(i) for i in items]


def ubah_status(no, status):
    if status not in SEMUA_STATUS:
        return False, "Status tidak dikenal."
    with db() as c:
        p = c.execute("SELECT * FROM pesanan WHERE no_pesanan=?", (no,)).fetchone()
        if not p:
            return False, "Pesanan tidak ditemukan."
        lama = p["status"]
        if lama == STATUS_BATAL:
            return False, "Pesanan yang dibatalkan tidak dapat diubah."
        if lama == "Selesai" and status != "Selesai":
            return False, "Pesanan yang sudah selesai tidak dapat diubah."
        items = c.execute("SELECT * FROM item_pesanan WHERE pesanan_id=?", (p["id"],)).fetchall()
        if status == STATUS_BATAL:
            for i in items:
                c.execute("UPDATE produk SET stok=stok+? WHERE id=?", (i["jumlah"], i["produk_id"]))
        if status == "Selesai" and lama != "Selesai":
            for i in items:
                c.execute("UPDATE produk SET terjual=terjual+? WHERE id=?", (i["jumlah"], i["produk_id"]))
        c.execute("UPDATE pesanan SET status=? WHERE no_pesanan=?", (status, no))
    return True, f"Status pesanan menjadi {status}."


def bayar_pesanan(no):
    p, _ = ambil_pesanan(no)
    if not p or p["status"] != "Menunggu Pembayaran":
        return False, "Pesanan ini tidak menunggu pembayaran."
    return ubah_status(no, "Dikemas")


def batalkan_pesanan(no):
    p, _ = ambil_pesanan(no)
    if not p or p["status"] != "Menunggu Pembayaran":
        return False, "Hanya pesanan yang menunggu pembayaran yang dapat dibatalkan."
    return ubah_status(no, STATUS_BATAL)


def terima_pesanan(no):
    p, _ = ambil_pesanan(no)
    if not p or p["status"] != "Dikirim":
        return False, "Pesanan belum dalam status dikirim."
    return ubah_status(no, "Selesai")


# ---------------------------------------------------------------- ADMIN
def statistik():
    with db() as c:
        pendapatan = c.execute(
            "SELECT COALESCE(SUM(total),0) FROM pesanan WHERE status IN ('Dikemas','Dikirim','Selesai')").fetchone()[0]
        per_status = {s: 0 for s in SEMUA_STATUS}
        for r in c.execute("SELECT status, COUNT(*) n FROM pesanan GROUP BY status"):
            per_status[r["status"]] = r["n"]
        return {
            "pendapatan": pendapatan,
            "pesanan": sum(per_status.values()),
            "per_status": per_status,
            "pengguna": c.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "produk": c.execute("SELECT COUNT(*) FROM produk").fetchone()[0],
            "stok_tipis": c.execute("SELECT COUNT(*) FROM produk WHERE stok<=5").fetchone()[0],
        }
