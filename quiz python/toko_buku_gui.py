"""
toko_buku_gui.py - BukuKita, contoh toko buku online dengan Tkinter (data & merek fiktif).

Cara menjalankan:  python toko_buku_gui.py   (file database.py harus satu folder)
Akun admin demo : admin@bukukita.test / Admin123!
Voucher contoh  : BUKUBARU, HEMAT25, GRATISONGKIR
"""
import datetime
import math
import random
import traceback
import tkinter as tk
from tkinter import ttk, font as tkfont

import database as db

PRIMER, PRIMER_GELAP, AKSEN = "#0B5FA5", "#08457A", "#F28C28"
MERAH, HIJAU, BG, PUTIH = "#E53935", "#2E9E5B", "#F3F5F9", "#FFFFFF"
TEKS, REDUP, GARIS = "#1F2933", "#6B7785", "#DDE3EA"
STATUS_WARNA = {"Menunggu Pembayaran": "#E59A0B", "Dikemas": "#2F6FDE", "Dikirim": "#7C3AED",
                "Selesai": "#16A34A", "Dibatalkan": "#DC2626"}
KATEGORI = [("Buku", "#0B5FA5"), ("Alat Tulis", "#F28C28"), ("Tas", "#7B4FA0"),
            ("Mainan", "#E05D8B"), ("Teknologi", "#0E7C86"), ("Olahraga", "#2E9E5B")]
TICKER = ["Gratis ongkir Reguler untuk belanja min. Rp150.000",
          "Pakai voucher BUKUBARU: diskon 10% untuk pesanan pertama",
          "Flash Sale setiap hari sampai tengah malam",
          "Retur mudah 7 hari - belanja tanpa khawatir"]
SLIDE = [("Year End Sale", "Diskon hingga 60% untuk tas, buku, dan perlengkapan belajar",
          "Belanja Sekarang", "#0B5FA5", "#1BA3C6", "promo"),
         ("Baru Rilis Bulan Ini", "Temukan buku-buku terbaru untuk menemani liburanmu",
          "Lihat Koleksi", "#7B2CBF", "#E4572E", "buku"),
         ("Gratis Ongkir", "Reguler gratis min. belanja Rp150.000, plus voucher BUKUBARU",
          "Mulai Belanja", "#14746F", "#8AC926", "semua")]
FAM = "Helvetica"
F_CORET = None


# ------------------------------------------------------------ pembantu
def fn(ukuran=10, tebal=False):
    return (FAM, ukuran, "bold") if tebal else (FAM, ukuran)


def rupiah(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(r, g, b):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(v))) for v in (r, g, b))


def campur(c1, c2, t):
    a, b = hex_rgb(c1), hex_rgb(c2)
    return rgb_hex(*(a[i] + (b[i] - a[i]) * t for i in range(3)))


def gelap(c, f):
    return campur(c, "#000000", f)


def terang(c, f):
    return campur(c, "#FFFFFF", f)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def dalam_widget(w, induk):
    s, p = str(w), str(induk)
    return s == p or s.startswith(p + ".")


def hover(induk, masuk, keluar):
    """Hover untuk seluruh isi sebuah kartu (anak-anaknya ikut dipantau)."""
    st = {"in": False}

    def di_dalam():
        try:
            w = induk.winfo_containing(induk.winfo_pointerx(), induk.winfo_pointery())
        except Exception:
            return False
        return w is not None and dalam_widget(w, induk)

    def e(_):
        if not st["in"]:
            st["in"] = True
            masuk()

    def l(_):
        def cek():
            try:
                if st["in"] and not di_dalam():
                    st["in"] = False
                    keluar()
            except tk.TclError:
                pass
        induk.after(30, cek)

    def pasang(w):
        w.bind("<Enter>", e, add="+")
        w.bind("<Leave>", l, add="+")
        for c in w.winfo_children():
            pasang(c)
    pasang(induk)


def batal_after(widget, ids):
    for i in ids:
        if i is not None:
            try:
                widget.after_cancel(i)
            except Exception:
                pass


# ------------------------------------------------------------ widget kustom
GAYA = {"primer": (PRIMER, PUTIH, PRIMER_GELAP, PRIMER), "aksen": (AKSEN, PUTIH, "#D9761A", AKSEN),
        "garis": (PUTIH, PRIMER, "#EAF3FB", PRIMER), "hantu": (PUTIH, TEKS, "#EEF1F5", GARIS),
        "bahaya": (PUTIH, MERAH, "#FDECEC", MERAH), "hijau": (HIJAU, PUTIH, "#25834A", HIJAU),
        "terang": (PUTIH, PRIMER, "#EAF3FB", PUTIH)}


class Btn(tk.Label):
    """Tombol dari Label: warna konsisten di semua sistem operasi + efek hover."""

    def __init__(self, master, teks, perintah=None, gaya="primer", ukuran=10, padx=16, pady=7, **kw):
        bg, fg, hov, brd = GAYA[gaya]
        super().__init__(master, text=teks, bg=bg, fg=fg, font=fn(ukuran, True), padx=padx, pady=pady,
                         cursor="hand2", highlightthickness=1, highlightbackground=brd, highlightcolor=brd, **kw)
        self._bg, self._hov, self.perintah, self.aktif = bg, hov, perintah, True
        self.bind("<Enter>", lambda e: self.aktif and self.config(bg=self._hov))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg))
        self.bind("<ButtonRelease-1>", self._klik)

    def _klik(self, e):
        if self.aktif and self.perintah and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.perintah()

    def atur_aktif(self, ya):
        self.aktif = ya
        self.config(cursor="hand2" if ya else "arrow", fg=GAYA_FG(self, ya))


def GAYA_FG(btn, ya):
    return btn.cget("fg") if ya else REDUP


class Progres(tk.Canvas):
    """Garis tipis di bawah header: animasi saat pindah halaman."""

    def __init__(self, master, bg=BG):
        super().__init__(master, height=3, bg=bg, highlightthickness=0)
        self._t, self._n, self._tengah, self._selesai = None, 0, None, None

    def jalankan(self, tengah, selesai):
        batal_after(self, [self._t])
        self._n, self._tengah, self._selesai = 0, tengah, selesai
        self._maju()

    def _maju(self):
        self._n += 1
        total = 14
        self.delete("all")
        self.create_rectangle(0, 0, self.winfo_width() * ease(self._n / total), 3, fill=AKSEN, outline="")
        if self._n == 6 and self._tengah:
            try:
                self._tengah()
            except Exception:
                traceback.print_exc()
        if self._n < total:
            self._t = self.after(16, self._maju)
        else:
            self._t = self.after(120, self._beres)

    def _beres(self):
        self.delete("all")
        if self._selesai:
            self._selesai()


class Cover(tk.Canvas):
    """Sampul buku/produk yang digambar dengan kode (tanpa file gambar)."""

    def __init__(self, master, p, w=168, h=190, kecil=False, bg=PUTIH, on_click=None, on_heart=None, heart=None):
        super().__init__(master, width=w, height=h, bg=bg, highlightthickness=0)
        self.p, self.w, self.h, self.kecil, self.bgc, self.heart = p, w, h, kecil, bg, heart
        self._ids, self._a = [], 1.0
        self._gambar(1.0)
        if on_click:
            self.tag_bind("belakang", "<Button-1>", lambda e: on_click())
            self.tag_bind("belakang", "<Enter>", lambda e: self.config(cursor="hand2"))
            self.tag_bind("belakang", "<Leave>", lambda e: self.config(cursor=""))
        if on_heart:
            self.tag_bind("heart", "<Button-1>", lambda e: on_heart())
            self.tag_bind("heart", "<Enter>", lambda e: self.config(cursor="hand2"))
            self.tag_bind("heart", "<Leave>", lambda e: self.config(cursor=""))

    def _gambar(self, a):
        self._a = a
        self.delete("belakang")
        w, h, wr = self.w, self.h, self.p["warna"]

        def m(c):
            return campur(self.bgc, c, a)
        n = 14
        for i in range(n):
            self.create_rectangle(0, i * h / n, w, (i + 1) * h / n + 1, outline="", tags="belakang",
                                  fill=m(campur(wr, gelap(wr, .45), i / (n - 1))))
        if self.kecil:
            r = min(w, h) * .28
            self.create_oval(w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r, fill=m(terang(wr, .25)), outline="",
                             tags="belakang")
            self.create_text(w / 2, h / 2, text=self.p["judul"][0].upper(), fill=m("#FFFFFF"),
                             font=fn(max(8, int(r * .7)), True), tags="belakang")
        else:
            self.create_rectangle(0, 0, w * .07, h, fill=m(gelap(wr, .5)), outline="", tags="belakang")
            self.create_oval(w * .45, h * .62, w * 1.25, h * 1.35, fill=m(terang(wr, .12)), outline="", tags="belakang")
            self.create_oval(-w * .25, -h * .2, w * .35, h * .25, fill=m(terang(wr, .08)), outline="", tags="belakang")
            self.create_text(w * .14, 14, text=self.p["kategori"].upper(), anchor="w", fill=m(terang(wr, .7)),
                             font=fn(7, True), tags="belakang")
            self.create_text(w * .54, h * .44, text=self.p["judul"], width=w * .7, fill=m("#FFFFFF"), justify="center",
                             font=fn(max(8, int(w / 17)), True), tags="belakang")
            self.create_line(w * .3, h * .74, w * .78, h * .74, fill=m(terang(wr, .6)), width=2, tags="belakang")
            self.create_text(w * .54, h - 16, text=self.p["penulis"], fill=m(terang(wr, .8)),
                             font=fn(max(7, int(w / 22))), tags="belakang")
        self._gambar_heart()

    def _gambar_heart(self):
        self.delete("heart")
        if self.heart is None or self.kecil:
            return
        x = self.w - 18
        self.create_oval(x - 14, 4, x + 14, 32, fill="#FFFFFF", outline="", tags="heart")
        self.create_text(x, 18, text="♥" if self.heart else "♡", font=fn(13, True), tags="heart",
                         fill=MERAH if self.heart else "#9AA5B1")

    def set_heart(self, aktif):
        self.heart = aktif
        self._gambar_heart()

    def fade_in(self, delay=0):
        self._gambar(0.0)
        for i, a in enumerate((.25, .5, .75, 1.0)):
            self._ids.append(self.after(delay + i * 55, lambda a=a: self._fade(a)))

    def _fade(self, a):
        try:
            self._gambar(a)
        except tk.TclError:
            pass

    def destroy(self):
        batal_after(self, self._ids)
        super().destroy()


class Banner(tk.Canvas):
    """Carousel promo: geser halus dengan easing, berputar otomatis, jeda saat kursor di atasnya."""

    def __init__(self, master, aksi, tinggi=210):
        super().__init__(master, height=tinggi, bg=PUTIH, highlightthickness=0)
        self.aksi, self.tinggi, self.idx, self.lebar = aksi, tinggi, 0, 0
        self._anim, self._jeda, self._mati, self._t1, self._t2 = False, False, False, None, None
        self.bind("<Configure>", self._ukuran)
        self.bind("<Enter>", lambda e: setattr(self, "_jeda", True))
        self.bind("<Leave>", lambda e: setattr(self, "_jeda", False))
        for tag, fungsi in (("cta", lambda e: self.aksi(SLIDE[self.idx][5])),
                            ("prev", lambda e: self.geser(-1)), ("next", lambda e: self.geser(1))):
            self.tag_bind(tag, "<Button-1>", fungsi)
            self.tag_bind(tag, "<Enter>", lambda e: self.config(cursor="hand2"))
            self.tag_bind(tag, "<Leave>", lambda e: self.config(cursor=""))
        self._t1 = self.after(4800, self._auto)

    def _ukuran(self, e):
        if e.width != self.lebar and not self._anim:
            self.lebar = e.width
            self.delete("all")
            self._slide(self.idx, 0, "lama")
            self._hiasan()

    def _slide(self, idx, x0, tag):
        j, sub, tombol, c1, c2, _ = SLIDE[idx]
        w, h, n = self.lebar, self.tinggi, 48
        for i in range(n):
            self.create_rectangle(x0 + i * w / n, 0, x0 + (i + 1) * w / n + 1, h, fill=campur(c1, c2, i / (n - 1)),
                                  outline="", tags=(tag,))
        self.create_oval(x0 + w * .62, -h * .5, x0 + w * .62 + h * 1.6, h * 1.1, fill=campur(c1, c2, .75),
                         outline="", tags=(tag,))
        self.create_oval(x0 + w * .78, h * .35, x0 + w * .78 + h * 1.2, h * 1.5, fill=campur(c1, c2, .9),
                         outline="", tags=(tag,))
        self.create_text(x0 + 64, h * .28, text=j, anchor="w", fill="#FFFFFF", font=fn(26, True), tags=(tag,))
        self.create_text(x0 + 64, h * .50, text=sub, anchor="w", fill=terang(c1, .85), font=fn(12), width=w * .5,
                         tags=(tag,))
        bx, by = x0 + 64, h * .68
        self.create_rectangle(bx, by, bx + 176, by + 40, fill=AKSEN, outline="", tags=(tag, "cta"))
        self.create_text(bx + 88, by + 20, text=tombol, fill="#FFFFFF", font=fn(11, True), tags=(tag, "cta"))

    def _hiasan(self):
        w, h = self.lebar, self.tinggi
        for x, t, tag in ((22, "‹", "prev"), (w - 22, "›", "next")):
            self.create_oval(x - 16, h / 2 - 16, x + 16, h / 2 + 16, fill="#FFFFFF", outline="", tags=("ui", tag))
            self.create_text(x, h / 2 - 2, text=t, font=fn(18, True), fill=PRIMER, tags=("ui", tag))
        n = len(SLIDE)
        for i in range(n):
            x = w / 2 + (i - (n - 1) / 2) * 20
            aktif = i == self.idx
            self.create_oval(x - (6 if aktif else 4), h - 18 - (2 if aktif else 0), x + (6 if aktif else 4),
                             h - 10 + (2 if aktif else 0), fill="#FFFFFF" if aktif else "#FFFFFF88"
                             if False else terang(SLIDE[self.idx][3], .6), outline="", tags="ui")
        self.tag_raise("ui")

    def geser(self, arah=1):
        if self._anim or self.lebar < 50:
            return
        baru = (self.idx + arah) % len(SLIDE)
        self._anim, self._arah, self._baru, self._n, self._prev = True, arah, baru, 0, 0.0
        self._slide(baru, self.lebar * arah, "baru")
        self.tag_raise("ui")
        self._frame()

    def _frame(self):
        if self._mati:
            return
        try:
            self._n += 1
            total = 22
            tgt = self.lebar * ease(self._n / total)
            dx = -self._arah * (tgt - self._prev)
            self.move("lama", dx, 0)
            self.move("baru", dx, 0)
            self._prev = tgt
            if self._n < total:
                self._t2 = self.after(16, self._frame)
                return
            self.delete("lama")
            self.dtag("baru", "baru")
            self.idx, self._anim = self._baru, False
            for it in self.find_all():
                if "ui" not in self.gettags(it):
                    self.addtag_withtag("lama", it)
            self.delete("ui")
            self._hiasan()
        except tk.TclError:
            pass

    def _auto(self):
        if self._mati:
            return
        try:
            if not self._jeda:
                self.geser(1)
            self._t1 = self.after(4800, self._auto)
        except tk.TclError:
            pass

    def destroy(self):
        self._mati = True
        batal_after(self, [self._t1, self._t2])
        super().destroy()


class Bar(tk.Canvas):
    """Batang progres yang terisi dengan animasi."""

    def __init__(self, master, nilai, warna=AKSEN, tinggi=10, bg=PUTIH):
        super().__init__(master, height=tinggi, bg=bg, highlightthickness=0)
        self.nilai, self.warna, self.tg, self._p, self._t = max(0.0, min(1.0, nilai)), warna, tinggi, 0.0, None
        self.bind("<Configure>", lambda e: self._gambar())
        self._t = self.after(120, self._anim)

    def _gambar(self):
        self.delete("all")
        w = self.winfo_width()
        self.create_rectangle(0, 0, w, self.tg, fill=GARIS, outline="")
        self.create_rectangle(0, 0, w * self.nilai * self._p, self.tg, fill=self.warna, outline="")

    def _anim(self):
        try:
            self._p = min(1.0, self._p + .08)
            self._gambar()
            if self._p < 1:
                self._t = self.after(16, self._anim)
        except tk.TclError:
            pass

    def destroy(self):
        batal_after(self, [self._t])
        super().destroy()


class Linimasa(tk.Canvas):
    """Linimasa status pesanan: garis terisi animasi + cincin berdenyut di langkah aktif."""

    def __init__(self, master, langkah, aktif, warna=HIJAU, bg=PUTIH):
        super().__init__(master, height=92, bg=bg, highlightthickness=0)
        self.langkah, self.aktif, self.warna, self._p, self._f, self._t = langkah, aktif, warna, 0.0, 0, None
        self.bind("<Configure>", lambda e: self._gambar())
        self._t = self.after(150, self._anim)

    def _gambar(self):
        self.delete("all")
        w = self.winfo_width() or 600
        n, y, x0, x1 = len(self.langkah), 32, 70, (self.winfo_width() or 600) - 70
        xs = [x0 + (x1 - x0) * i / max(1, n - 1) for i in range(n)]
        self.create_line(x0, y, x1, y, fill=GARIS, width=4)
        sampai = x0 + (xs[self.aktif] - x0) * self._p
        self.create_line(x0, y, sampai, y, fill=self.warna, width=4)
        for i, x in enumerate(xs):
            selesai = x <= sampai + 1
            self.create_oval(x - 14, y - 14, x + 14, y + 14, fill=self.warna if selesai else PUTIH,
                             outline=self.warna if selesai else GARIS, width=2)
            self.create_text(x, y, text="✔" if selesai else str(i + 1), fill=PUTIH if selesai else REDUP,
                             font=fn(10, True))
            if i == self.aktif and self._p >= 1 and self.aktif < n - 1:
                r = 19 + 3 * math.sin(self._f / 4)
                self.create_oval(x - r, y - r, x + r, y + r, outline=self.warna, width=2)
            self.create_text(x, y + 38, text=self.langkah[i], font=fn(9, i <= self.aktif),
                             fill=TEKS if i <= self.aktif else REDUP)

    def _anim(self):
        try:
            self._f += 1
            if self._p < 1:
                self._p = min(1.0, self._p + .05)
            self._gambar()
            self._t = self.after(30 if self._p < 1 else 80, self._anim)
        except tk.TclError:
            pass

    def destroy(self):
        batal_after(self, [self._t])
        super().destroy()


class Grafik(tk.Canvas):
    """Diagram batang jumlah pesanan per status (tumbuh dengan animasi)."""

    def __init__(self, master, data, lebar=560, tinggi=250):
        super().__init__(master, width=lebar, height=tinggi, bg=PUTIH, highlightthickness=0)
        self.data, self.w, self.h, self._p, self._t = list(data.items()), lebar, tinggi, 0.0, None
        self._t = self.after(150, self._anim)

    def _anim(self):
        try:
            self._p = min(1.0, self._p + .06)
            self._gambar()
            if self._p < 1:
                self._t = self.after(16, self._anim)
        except tk.TclError:
            pass

    def _gambar(self):
        self.delete("all")
        n, maks = len(self.data), max([v for _, v in self.data] + [1])
        lebar_bar = self.w / (n * 1.5)
        dasar = self.h - 44
        self.create_line(20, dasar, self.w - 20, dasar, fill=GARIS)
        for i, (nama, v) in enumerate(self.data):
            x = 30 + i * (self.w - 60) / n + ((self.w - 60) / n - lebar_bar) / 2
            tinggi = (dasar - 40) * v / maks * ease(self._p)
            self.create_rectangle(x, dasar - tinggi, x + lebar_bar, dasar, fill=STATUS_WARNA[nama], outline="")
            self.create_text(x + lebar_bar / 2, dasar - tinggi - 10, text=str(v), font=fn(10, True), fill=TEKS)
            self.create_text(x + lebar_bar / 2, dasar + 20, text=nama, width=lebar_bar + 24, font=fn(8), fill=REDUP,
                             justify="center")

    def destroy(self):
        batal_after(self, [self._t])
        super().destroy()


class Centang(tk.Canvas):
    """Centang sukses beranimasi + confetti."""

    def __init__(self, master, bg=BG, lebar=620, tinggi=170):
        super().__init__(master, width=lebar, height=tinggi, bg=bg, highlightthickness=0)
        self.l, self.t, self.f, self._t = lebar, tinggi, 0, None
        warna = [AKSEN, PRIMER, HIJAU, MERAH, "#7C3AED", "#E4B400"]
        self.partikel = [[random.uniform(0, lebar), random.uniform(-tinggi, 0), random.uniform(1.5, 4),
                          random.uniform(-1, 1), random.choice(warna), random.randint(5, 9)] for _ in range(46)]
        self._t = self.after(100, self._langkah)

    def _langkah(self):
        try:
            self.f += 1
            f = self.f
            self.delete("all")
            for q in self.partikel:
                q[1] += q[2]
                q[0] += q[3]
                if f < 90 and q[1] > self.t + 10:
                    q[1] = -10
                if -10 <= q[1] <= self.t + 10:
                    self.create_rectangle(q[0], q[1], q[0] + q[5], q[1] + q[5] * .6, fill=q[4], outline="")
            cx, cy = self.l / 2, self.t / 2
            r = 46 * ease(f / 12)
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=HIJAU, outline="")
            if f > 10:
                p = min(1.0, (f - 10) / 10)
                a, b, c = (cx - 18, cy + 2), (cx - 5, cy + 16), (cx + 20, cy - 14)
                if p <= .5:
                    t = p / .5
                    self.create_line(a, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), fill=PUTIH, width=7,
                                     capstyle="round")
                else:
                    t = (p - .5) / .5
                    self.create_line(a, b, (b[0] + (c[0] - b[0]) * t, b[1] + (c[1] - b[1]) * t), fill=PUTIH,
                                     width=7, capstyle="round", joinstyle="round")
            if f < 110:
                self._t = self.after(24, self._langkah)
        except tk.TclError:
            pass

    def destroy(self):
        batal_after(self, [self._t])
        super().destroy()


class Gelembung(tk.Canvas):
    """Panel kiri halaman login: gradasi + gelembung yang melayang naik."""

    def __init__(self, master, w=380, h=540):
        super().__init__(master, width=w, height=h, highlightthickness=0, bg=PRIMER)
        self.w, self.h, self._t, self.gel = w, h, None, []
        for i in range(40):
            self.create_rectangle(0, i * h / 40, w, (i + 1) * h / 40 + 1, outline="",
                                  fill=campur(PRIMER_GELAP, "#1BA3C6", i / 39))
        for _ in range(14):
            r = random.randint(10, 38)
            x, y = random.randint(0, w), random.randint(0, h)
            i = self.create_oval(x - r, y - r, x + r, y + r, outline="",
                                 fill=campur(PRIMER, "#FFFFFF", random.uniform(.08, .2)))
            self.gel.append([i, random.uniform(.4, 1.4)])
        self.create_text(w / 2, h * .36, text="BUKU", font=fn(34, True), fill=PUTIH)
        self.create_text(w / 2, h * .36 + 44, text="KITA", font=fn(34, True), fill="#FFC27A")
        self.create_text(w / 2, h * .62, width=w - 80, justify="center", fill="#D6E9F8", font=fn(12),
                         text="Belanja buku dan perlengkapan belajar favoritmu. Mudah, cepat, dan aman.")
        self._t = self.after(40, self._langkah)

    def _langkah(self):
        try:
            for g in self.gel:
                self.move(g[0], 0, -g[1])
                x0, y0, x1, y1 = self.coords(g[0])
                if y1 < 0:
                    self.coords(g[0], x0, self.h, x1, self.h + (y1 - y0))
            self._t = self.after(40, self._langkah)
        except tk.TclError:
            pass

    def destroy(self):
        batal_after(self, [self._t])
        super().destroy()


# ============================================================ APLIKASI
class App:
    def __init__(self):
        global FAM, F_CORET
        db.init_db()
        self.root = tk.Tk()
        self.root.title("BukuKita - Toko Buku Online")
        self.root.geometry("1200x780")
        self.root.minsize(1120, 640)
        self.root.configure(bg=BG)
        FAM = tkfont.nametofont("TkDefaultFont").actual("family")
        F_CORET = tkfont.Font(family=FAM, size=9, overstrike=True)
        self.user, self.wish, self.keranjang, self.voucher, self.setelah = None, set(), {}, "", None
        self.cs = {"kategori": None, "kata": "", "promo": False}
        self.flt = self._filter_awal()
        self._after, self._sibuk, self._pending, self.kini = {}, False, None, ("beranda", ())
        self.toast_w, self.saran_w, self._ph, self._tk_i, self._tk_f = None, None, True, 0, 0
        self._gaya_ttk()
        self._bangun_shell()
        self.root.bind_all("<Button-1>", self._klik_global, add="+")
        self.root.bind_all("<MouseWheel>", self._roda, add="+")
        self.root.bind_all("<Button-4>", self._roda, add="+")
        self.root.bind_all("<Button-5>", self._roda, add="+")
        self.buka("beranda")

    def _filter_awal(self):
        return {"hmin": "", "hmax": "", "rating": 0.0, "diskon": False, "stok": False, "urut": "Terlaris", "batas": 12}

    def _gaya_ttk(self):
        s = ttk.Style(self.root)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure("Treeview", font=fn(10), rowheight=28, background=PUTIH, fieldbackground=PUTIH)
        s.configure("Treeview.Heading", font=fn(10, True), background="#E8EEF5", foreground=TEKS, relief="flat")
        s.map("Treeview", background=[("selected", PRIMER)], foreground=[("selected", PUTIH)])
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", font=fn(10, True), padding=(18, 8))
        s.map("TNotebook.Tab", background=[("selected", PUTIH)], foreground=[("selected", PRIMER)])

    # ---------------------------------------------------- jadwal animasi
    def _jadwal(self, kunci, ms, fungsi):
        self._batal(kunci)

        def jalan():
            self._after.pop(kunci, None)
            try:
                fungsi()
            except tk.TclError:
                pass
        self._after[kunci] = self.root.after(ms, jalan)

    def _batal(self, kunci):
        i = self._after.pop(kunci, None)
        if i is not None:
            try:
                self.root.after_cancel(i)
            except Exception:
                pass

    def _hentikan_animasi(self):
        for k in [k for k in self._after if k.startswith("h:")]:
            self._batal(k)

    # ---------------------------------------------------- kerangka
    def _link(self, parent, teks, perintah, fg, fg_hover, bg, ukuran=9):
        l = tk.Label(parent, text=teks, bg=bg, fg=fg, font=fn(ukuran), cursor="hand2")
        l.bind("<Button-1>", lambda e: perintah())
        l.bind("<Enter>", lambda e: l.config(fg=fg_hover))
        l.bind("<Leave>", lambda e: l.config(fg=fg))
        return l

    def _bangun_shell(self):
        r = self.root
        atas = tk.Frame(r, bg=PRIMER_GELAP)
        atas.pack(fill="x")
        isi = tk.Frame(atas, bg=PRIMER_GELAP)
        isi.pack(fill="x", padx=24)
        self.ticker = tk.Label(isi, text=TICKER[0], bg=PRIMER_GELAP, fg="#D6E9F8", font=fn(9))
        self.ticker.pack(side="left", pady=5)
        for teks, aksi in reversed([("Promo", lambda: self.ke_cari(promo=True)), ("Toko Kami", lambda: self.buka("info", "tentang")),
                                    ("Bantuan", lambda: self.buka("info", "bantuan")), ("Hubungi Kami", lambda: self.buka("info", "kontak"))]):
            self._link(isi, teks, aksi, "#D6E9F8", PUTIH, PRIMER_GELAP).pack(side="right", padx=10)
        self._jadwal("ticker", 3400, self._ticker_langkah)

        hd = tk.Frame(r, bg=PUTIH)
        hd.pack(fill="x")
        isi = tk.Frame(hd, bg=PUTIH)
        isi.pack(fill="x", padx=24, pady=12)
        logo = tk.Frame(isi, bg=PUTIH, cursor="hand2")
        logo.pack(side="left")
        for t, c in (("BUKU", PRIMER), ("KITA", AKSEN)):
            l = tk.Label(logo, text=t, bg=PUTIH, fg=c, font=fn(20, True), cursor="hand2")
            l.pack(side="left")
            l.bind("<Button-1>", lambda e: self.ke_beranda())
        mid = tk.Frame(isi, bg=PUTIH)
        mid.pack(side="left", fill="x", expand=True, padx=28)
        self.kotak = tk.Frame(mid, bg=PUTIH, highlightthickness=2, highlightbackground=PRIMER, highlightcolor=PRIMER)
        self.kotak.pack(fill="x")
        self.var_cari = tk.StringVar()
        self.ent = tk.Entry(self.kotak, textvariable=self.var_cari, relief="flat", bd=0, font=fn(11), bg=PUTIH,
                            fg=REDUP, insertbackground=TEKS)
        self.ent.pack(side="left", fill="x", expand=True, ipady=7, padx=(10, 0))
        Btn(self.kotak, "Cari", self._submit_cari, "primer", padx=20, pady=8).pack(side="right")
        self.ent.bind("<KeyRelease>", self._ketik)
        self.ent.bind("<Return>", lambda e: self._submit_cari())
        self.ent.bind("<Escape>", lambda e: self._sembunyi_saran())
        self.ent.bind("<FocusIn>", lambda e: self._ph_off())
        self.ent.bind("<FocusOut>", lambda e: self._ph_on())
        self._ph_on()
        kanan = tk.Frame(isi, bg=PUTIH)
        kanan.pack(side="right")
        kr = tk.Frame(kanan, bg=PUTIH, cursor="hand2")
        kr.pack(side="left", padx=(0, 6))
        lk = tk.Label(kr, text="Keranjang", bg=PUTIH, fg=TEKS, font=fn(10, True), cursor="hand2")
        lk.pack(side="left")
        self.badge = tk.Label(kr, text="0", bg=REDUP, fg=PUTIH, font=fn(8, True), padx=6)
        self.badge.pack(side="left", padx=(5, 0))
        for w in (kr, lk, self.badge):
            w.bind("<Button-1>", lambda e: self.buka("keranjang"))
        self.area_akun = tk.Frame(kanan, bg=PUTIH)
        self.area_akun.pack(side="left", padx=(14, 0))
        self._isi_akun()

        kb = tk.Frame(r, bg=PRIMER)
        kb.pack(fill="x")
        isi = tk.Frame(kb, bg=PRIMER)
        isi.pack(fill="x", padx=24)
        self.kat_lbl = {}
        daftar = [("Semua Kategori", lambda: self.ke_cari())] + \
                 [(k, (lambda k=k: self.ke_cari(kategori=k))) for k, _ in KATEGORI] + [("Promo", lambda: self.ke_cari(promo=True))]
        for nama, aksi in daftar:
            l = tk.Label(isi, text=nama, bg=PRIMER, fg=PUTIH, font=fn(10, True), padx=14, pady=8, cursor="hand2")
            l.pack(side="left")
            l.bind("<Button-1>", lambda e, a=aksi: a())
            l.bind("<Enter>", lambda e, l=l: l.config(bg=PRIMER_GELAP))
            l.bind("<Leave>", lambda e, n=nama, l=l: l.config(bg=self._warna_kat(n)))
            self.kat_lbl[nama] = l
        self.bar = Progres(r, bg=BG)
        self.bar.pack(fill="x")

        badan = tk.Frame(r, bg=BG)
        badan.pack(fill="both", expand=True)
        self.kanvas = tk.Canvas(badan, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(badan, orient="vertical", command=self.kanvas.yview)
        self.kanvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.kanvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.kanvas, bg=BG)
        self.win = self.kanvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.kanvas.configure(scrollregion=self.kanvas.bbox("all")))
        self.kanvas.bind("<Configure>", self._lebar_kanvas)
        self.wrap = tk.Frame(self.inner, bg=BG)
        self.wrap.pack(fill="x", padx=24)
        self._footer()

    def _lebar_kanvas(self, e):
        self.kanvas.itemconfigure(self.win, width=e.width)
        self.wrap.pack_configure(padx=max(16, (e.width - 1100) // 2))

    def _footer(self):
        f = tk.Frame(self.inner, bg="#12263A")
        f.pack(fill="x", pady=(28, 0))
        isi = tk.Frame(f, bg="#12263A")
        isi.pack(fill="x", padx=40, pady=22)
        kol = [("BukuKita", ["Toko buku online fiktif untuk kuis praktek.", "Semua data hanya contoh."]),
               ("Bantuan", ["Cara berbelanja", "Pengiriman", "Pengembalian"]),
               ("Perusahaan", ["Toko Kami", "Hubungi Kami", "Promo"])]
        for i, (judul, baris) in enumerate(kol):
            c = tk.Frame(isi, bg="#12263A")
            c.grid(row=0, column=i, sticky="nw", padx=(0, 60))
            tk.Label(c, text=judul, bg="#12263A", fg=PUTIH, font=fn(11, True)).pack(anchor="w", pady=(0, 6))
            for b in baris:
                tk.Label(c, text=b, bg="#12263A", fg="#9FB3C8", font=fn(9)).pack(anchor="w", pady=1)
        tk.Label(f, text="© 2026 BukuKita - proyek belajar, bukan toko sungguhan", bg="#12263A", fg="#6F8AA5",
                 font=fn(8)).pack(pady=(0, 14))

    def _warna_kat(self, nama):
        n, c = self.kini[0], self.cs
        aktif = n == "cari" and ((nama == "Promo" and c["promo"]) or (nama == c["kategori"]) or
                                 (nama == "Semua Kategori" and not c["promo"] and not c["kategori"]))
        return PRIMER_GELAP if aktif else PRIMER

    def _tandai_kat(self):
        for n, l in self.kat_lbl.items():
            l.config(bg=self._warna_kat(n))

    # ---------------------------------------------------- ticker, placeholder, saran
    def _ticker_langkah(self):
        bg, fg, f = PRIMER_GELAP, "#D6E9F8", self._tk_f
        tunggu = 45
        if f < 4:
            warna = campur(fg, bg, (f + 1) / 4)
        elif f == 4:
            self._tk_i = (self._tk_i + 1) % len(TICKER)
            self.ticker.config(text=TICKER[self._tk_i])
            warna = bg
        elif f < 9:
            warna = campur(bg, fg, (f - 4) / 4)
        else:
            warna, tunggu, self._tk_f = fg, 3400, -1
        self.ticker.config(fg=warna)
        self._tk_f += 1
        self._jadwal("ticker", tunggu, self._ticker_langkah)

    def _ph_on(self):
        if not self.var_cari.get():
            self._ph = True
            self.var_cari.set("Cari judul, penulis, atau kategori...")
            self.ent.config(fg=REDUP)

    def _ph_off(self):
        if self._ph:
            self._ph = False
            self.var_cari.set("")
            self.ent.config(fg=TEKS)

    def _kata(self):
        return "" if self._ph else self.var_cari.get().strip()

    def _ketik(self, e):
        if e.keysym in ("Return", "Escape", "Up", "Down", "Left", "Right", "Tab"):
            return
        k = self._kata()
        hasil = db.saran(k) if len(k) >= 2 else []
        self._tampil_saran(hasil) if hasil else self._sembunyi_saran()

    def _tampil_saran(self, hasil):
        self._sembunyi_saran()
        f = tk.Frame(self.root, bg=PUTIH, highlightthickness=1, highlightbackground=GARIS)
        for s in hasil:
            baris = tk.Frame(f, bg=PUTIH, cursor="hand2")
            baris.pack(fill="x")
            a = tk.Label(baris, text=s["judul"], bg=PUTIH, fg=TEKS, font=fn(10))
            a.pack(side="left", padx=(12, 6), pady=6)
            b = tk.Label(baris, text=s["penulis"], bg=PUTIH, fg=REDUP, font=fn(9))
            b.pack(side="left")
            for w in (baris, a, b):
                w.bind("<Enter>", lambda e, ws=(baris, a, b): [x.config(bg=BG) for x in ws])
                w.bind("<Leave>", lambda e, ws=(baris, a, b): [x.config(bg=PUTIH) for x in ws])
                w.bind("<Button-1>", lambda e, pid=s["id"]: self._pilih_saran(pid))
        x = self.kotak.winfo_rootx() - self.root.winfo_rootx()
        y = self.kotak.winfo_rooty() - self.root.winfo_rooty() + self.kotak.winfo_height() + 2
        f.place(x=x, y=y, width=self.kotak.winfo_width())
        f.lift()
        self.saran_w = f

    def _sembunyi_saran(self):
        if self.saran_w is not None:
            try:
                self.saran_w.destroy()
            except Exception:
                pass
            self.saran_w = None

    def _pilih_saran(self, pid):
        self._sembunyi_saran()
        self.buka("detail", pid)

    def _submit_cari(self):
        self._sembunyi_saran()
        self.ke_cari(kata=self._kata())

    def _klik_global(self, e):
        if self.saran_w is not None and not dalam_widget(e.widget, self.saran_w) and not dalam_widget(e.widget, self.ent):
            self._sembunyi_saran()

    def _roda(self, e):
        try:
            if e.widget.winfo_toplevel() is not self.root or e.widget.winfo_class() in ("Treeview", "Text", "Listbox", "TCombobox"):
                return
        except Exception:
            return
        if self.kanvas.yview() == (0.0, 1.0):
            return
        arah = -1 if (getattr(e, "num", 0) == 4 or (getattr(e, "delta", 0) > 0 and getattr(e, "num", 0) != 5)) else 1
        self.kanvas.yview_scroll(arah * 2, "units")

    # ---------------------------------------------------- toast
    def toast(self, pesan, jenis="ok"):
        warna = {"ok": HIJAU, "err": MERAH, "info": PRIMER}[jenis]
        ikon = {"ok": "✔", "err": "✖", "info": "ℹ"}[jenis]
        if self.toast_w is not None:
            try:
                self.toast_w.destroy()
            except Exception:
                pass
        f = tk.Frame(self.root, bg=PUTIH, highlightthickness=1, highlightbackground=warna)
        tk.Frame(f, bg=warna, width=5).pack(side="left", fill="y")
        tk.Label(f, text=ikon, bg=PUTIH, fg=warna, font=fn(13, True)).pack(side="left", padx=(10, 4), pady=10)
        tk.Label(f, text=pesan, bg=PUTIH, fg=TEKS, font=fn(10), wraplength=320, justify="left").pack(side="left", padx=(0, 16), pady=10)
        self.toast_w = f
        self._toast_geser(f, 0, 1)
        self._jadwal("toast", 2800, lambda: self._toast_geser(f, 0, -1))

    def _toast_geser(self, f, i, arah):
        if f is not self.toast_w:
            return
        i += 1
        t = ease(i / 8)
        y = -60 + 160 * (t if arah > 0 else 1 - t)
        f.place(relx=1.0, x=-18, y=y, anchor="ne")
        f.lift()
        if i < 8:
            self._jadwal("toast_a", 16, lambda: self._toast_geser(f, i, arah))
        elif arah < 0:
            f.destroy()
            self.toast_w = None

    # ---------------------------------------------------- navigasi
    def buka(self, nama, *arg):
        if self._sibuk:
            self._pending = (nama, arg)
            return
        self._sibuk, self._pending = True, None
        self._hentikan_animasi()
        self._sembunyi_saran()
        self.bar.jalankan(lambda: self._render(nama, arg), self._selesai_buka)

    def _selesai_buka(self):
        self._sibuk = False
        if self._pending:
            n, a = self._pending
            self._pending = None
            self.buka(n, *a)

    def _render(self, nama, arg, simpan_scroll=False):
        pos = self.kanvas.yview()[0] if simpan_scroll else 0.0
        self._hentikan_animasi()
        for w in self.wrap.winfo_children():
            w.destroy()
        self.kini = (nama, arg)
        try:
            getattr(self, "hal_" + nama)(self.wrap, *arg)
        except Exception:
            traceback.print_exc()
            for w in self.wrap.winfo_children():
                w.destroy()
            tk.Label(self.wrap, text="Terjadi kesalahan saat memuat halaman.", bg=BG, fg=MERAH, font=fn(14, True)).pack(pady=80)
            self.toast("Terjadi kesalahan saat memuat halaman.", "err")
        self._tandai_kat()
        self._jadwal("sc", 25, lambda: self.kanvas.yview_moveto(pos))

    def _segarkan(self):
        self._render(*self.kini, simpan_scroll=True)

    def ke_beranda(self):
        self.buka("beranda")

    def ke_cari(self, kategori=None, kata="", promo=False):
        self.cs = {"kategori": kategori, "kata": kata, "promo": promo}
        self.flt = self._filter_awal()
        self.buka("cari")

    def _perlu_login(self, nama, *arg):
        if self.user:
            self.buka(nama, *arg)
        else:
            self.setelah = (nama, arg)
            self.toast("Silakan masuk terlebih dahulu.", "info")
            self.buka("masuk", "masuk")

    def _aksi_banner(self, kode):
        {"promo": lambda: self.ke_cari(promo=True), "buku": lambda: self.ke_cari(kategori="Buku"),
         "semua": lambda: self.ke_cari()}[kode]()

    # ---------------------------------------------------- akun di header
    def _isi_akun(self):
        for w in self.area_akun.winfo_children():
            w.destroy()
        if self.user:
            Btn(self.area_akun, self.user["nama"].split()[0] + " ▾", self._menu_akun, "hantu", 10).pack()
        else:
            Btn(self.area_akun, "Masuk", lambda: self.buka("masuk", "masuk"), "garis", 10).pack(side="left", padx=3)
            Btn(self.area_akun, "Daftar", lambda: self.buka("masuk", "daftar"), "primer", 10).pack(side="left", padx=3)

    def _menu_akun(self):
        m = tk.Menu(self.root, tearoff=0, font=fn(10))
        m.add_command(label="Profil Saya", command=lambda: self.buka("akun", "profil"))
        m.add_command(label="Pesanan Saya", command=lambda: self.buka("akun", "pesanan"))
        m.add_command(label="Wishlist", command=lambda: self.buka("akun", "wishlist"))
        if self.user and self.user["role"] == "admin":
            m.add_separator()
            m.add_command(label="Panel Admin", command=lambda: self.buka("admin"))
        m.add_separator()
        m.add_command(label="Keluar", command=self._keluar)
        try:
            m.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
        finally:
            m.grab_release()

    def _keluar(self):
        self.user, self.wish = None, set()
        self._isi_akun()
        self.toast("Anda telah keluar.", "info")
        self.buka("beranda")

    def _sukses_login(self, u):
        self.user, self.wish = u, db.id_wishlist(u["id"])
        self._isi_akun()
        self.toast(f"Selamat datang, {u['nama'].split()[0]}!")
        n, a = self.setelah or ("beranda", ())
        self.setelah = None
        self.buka(n, *a)

    # ---------------------------------------------------- keranjang
    def _detail_keranjang(self):
        hasil = []
        for pid, qty in list(self.keranjang.items()):
            p = db.ambil_produk(pid)
            if p:
                hasil.append((p, qty))
            else:
                self.keranjang.pop(pid, None)
        return hasil

    def _subtotal(self):
        return sum(db.harga_akhir(p) * q for p, q in self._detail_keranjang())

    def _badge(self, denyut=False):
        total = sum(self.keranjang.values())
        self.badge.config(text=str(total), bg=AKSEN if total else REDUP)
        if denyut:
            self._denyut(0)

    def _denyut(self, i):
        warna = [MERAH, "#FF8A65", AKSEN, "#FF8A65", AKSEN]
        if i < len(warna):
            self.badge.config(bg=warna[i], font=fn(11 if i % 2 == 0 else 8, True))
            self._jadwal("badge", 90, lambda: self._denyut(i + 1))
        else:
            self.badge.config(bg=AKSEN, font=fn(8, True))

    def tambah(self, pid, jumlah=1):
        p = db.ambil_produk(pid)
        if not p:
            return False
        if self.keranjang.get(pid, 0) + jumlah > p["stok"]:
            self.toast(f"Stok \"{p['judul']}\" hanya tersisa {p['stok']}.", "err")
            return False
        self.keranjang[pid] = self.keranjang.get(pid, 0) + jumlah
        self._badge(True)
        self.toast(f"\"{p['judul']}\" masuk keranjang.")
        return True

    def _toggle_wish(self, pid, cv=None):
        if not self.user:
            self.setelah = self.kini
            self.toast("Masuk dulu untuk menyimpan wishlist.", "info")
            self.buka("masuk", "masuk")
            return
        aktif = db.toggle_wishlist(self.user["id"], pid)
        (self.wish.add if aktif else self.wish.discard)(pid)
        if cv is not None:
            cv.set_heart(aktif)
        self.toast("Ditambahkan ke wishlist." if aktif else "Dihapus dari wishlist.", "ok" if aktif else "info")
        if self.kini[0] == "akun":
            self._segarkan()

    # ---------------------------------------------------- komponen UI umum
    def panel(self, parent, **pk):
        f = tk.Frame(parent, bg=PUTIH, highlightthickness=1, highlightbackground=GARIS)
        if pk:
            f.pack(**pk)
        return f

    def judul(self, parent, teks, aksi_teks=None, aksi=None):
        f = tk.Frame(parent, bg=BG)
        f.pack(fill="x", pady=(26, 10))
        tk.Label(f, text=teks, bg=BG, fg=TEKS, font=fn(16, True)).pack(side="left")
        if aksi:
            Btn(f, aksi_teks, aksi, "garis", 9, padx=12, pady=4).pack(side="right")
        return f

    def badge_status(self, parent, status, bg=PUTIH):
        w = STATUS_WARNA.get(status, REDUP)
        return tk.Label(parent, text=status, bg=campur(PUTIH, w, .16), fg=w, font=fn(9, True), padx=9, pady=2)

    def isian(self, parent, label, nilai="", show=None, readonly=False, bg=PUTIH):
        f = tk.Frame(parent, bg=bg)
        tk.Label(f, text=label, bg=bg, fg=REDUP, font=fn(9, True), anchor="w").pack(fill="x")
        var = tk.StringVar(value=nilai)
        e = tk.Entry(f, textvariable=var, show=show or "", relief="flat", bd=0, font=fn(11), fg=TEKS,
                     bg="#EEF1F5" if readonly else PUTIH, highlightthickness=1, highlightbackground=GARIS,
                     highlightcolor=PRIMER, insertbackground=TEKS, state="readonly" if readonly else "normal",
                     readonlybackground="#EEF1F5")
        e.pack(fill="x", ipady=6, pady=(2, 0))
        g = tk.Label(f, text="", bg=bg, fg=MERAH, font=fn(8), anchor="w")
        g.pack(fill="x")
        return f, e, var, g

    def tandai(self, e, g, pesan):
        g.config(text=pesan)
        e.config(highlightbackground=MERAH if pesan else GARIS)

    def bintang(self, rating):
        n = int(round(rating))
        return "★" * n + "☆" * (5 - n)

    # ---------------------------------------------------- kartu produk
    def kartu(self, parent, p, idx=0, sale=False):
        f = tk.Frame(parent, bg=PUTIH, highlightthickness=1, highlightbackground=GARIS, cursor="hand2")
        buka_d = lambda: self.buka("detail", p["id"])
        cv = Cover(f, p, w=168, h=190, bg=PUTIH, on_click=buka_d, heart=p["id"] in self.wish,
                   on_heart=lambda: self._toggle_wish(p["id"], cv))
        cv.pack(padx=10, pady=(10, 6))
        cv.fade_in(idx * 45)
        lbls = [tk.Label(f, text=p["judul"], bg=PUTIH, fg=TEKS, font=fn(10, True), wraplength=166, justify="left",
                         anchor="nw", height=2),
                tk.Label(f, text=p["penulis"], bg=PUTIH, fg=REDUP, font=fn(9), anchor="w"),
                tk.Label(f, text=rupiah(db.harga_akhir(p)), bg=PUTIH, fg=PRIMER, font=fn(12, True), anchor="w")]
        for l in lbls:
            l.pack(fill="x", padx=10)
        baris = tk.Frame(f, bg=PUTIH)
        baris.pack(fill="x", padx=10)
        if p["diskon"]:
            tk.Label(baris, text=rupiah(p["harga"]), bg=PUTIH, fg=REDUP, font=F_CORET).pack(side="left")
            tk.Label(baris, text=f"-{p['diskon']}%", bg=MERAH, fg=PUTIH, font=fn(8, True), padx=4).pack(side="left", padx=6)
        else:
            tk.Label(baris, text=" ", bg=PUTIH, font=fn(9)).pack(side="left")
        info = tk.Frame(f, bg=PUTIH)
        info.pack(fill="x", padx=10, pady=(2, 10))
        tk.Label(info, text="★ " + f"{p['rating']:.1f}", bg=PUTIH, fg="#E4B400", font=fn(9, True)).pack(side="left")
        tk.Label(info, text=f"  Terjual {p['terjual']}", bg=PUTIH, fg=REDUP, font=fn(9)).pack(side="left")
        if sale:
            Bar(f, p["terjual"] / max(1, p["terjual"] + p["stok"]), MERAH, 6).pack(fill="x", padx=10, pady=(0, 10))
        tombol = Btn(f, "+ Keranjang" if p["stok"] > 0 else "Stok Habis", lambda: self.tambah(p["id"]), "aksen", 9, pady=5)
        for w in lbls + [baris, info]:
            w.bind("<Button-1>", lambda e: buka_d())
        hover(f, lambda: (f.config(highlightbackground=PRIMER),
                          tombol.place(in_=cv, relx=.5, rely=1.0, y=-8, anchor="s")),
              lambda: (f.config(highlightbackground=GARIS), tombol.place_forget()))
        return f

    def grid_produk(self, parent, daftar, kolom=5, sale=False, bg=BG):
        for c in range(kolom):
            parent.grid_columnconfigure(c, weight=1, uniform="k")
        for i, p in enumerate(daftar):
            self.kartu(parent, p, i, sale).grid(row=i // kolom, column=i % kolom, padx=6, pady=6, sticky="n")

    # ============================================================ HALAMAN
    def hal_beranda(self, p):
        Banner(p, self._aksi_banner).pack(fill="x", pady=(16, 0))
        usp = self.panel(p, fill="x", pady=(14, 0))
        for i, (ik, t, s) in enumerate([("✔", "Produk Orisinal", "100% asli"), ("★", "Gratis Ongkir", "min. Rp150.000"),
                                        ("↺", "Retur 7 Hari", "mudah & cepat"), ("✉", "Layanan Pelanggan", "setiap hari")]):
            usp.grid_columnconfigure(i, weight=1, uniform="u")
            c = tk.Frame(usp, bg=PUTIH)
            c.grid(row=0, column=i, pady=12)
            tk.Label(c, text=ik, bg="#EAF3FB", fg=PRIMER, font=fn(14, True), width=3, pady=4).pack(side="left", padx=(0, 10))
            k = tk.Frame(c, bg=PUTIH)
            k.pack(side="left")
            tk.Label(k, text=t, bg=PUTIH, fg=TEKS, font=fn(10, True)).pack(anchor="w")
            tk.Label(k, text=s, bg=PUTIH, fg=REDUP, font=fn(9)).pack(anchor="w")
        self.judul(p, "Kategori Pilihan")
        kat = tk.Frame(p, bg=BG)
        kat.pack(fill="x")
        for i, (nama, warna) in enumerate(KATEGORI):
            kat.grid_columnconfigure(i, weight=1, uniform="k")
            c = tk.Frame(kat, bg=BG, cursor="hand2")
            c.grid(row=0, column=i)
            lb = tk.Label(c, text=nama[0], bg=warna, fg=PUTIH, font=fn(20, True), width=3, pady=8, cursor="hand2")
            lb.pack()
            tt = tk.Label(c, text=nama, bg=BG, fg=TEKS, font=fn(10, True), cursor="hand2")
            tt.pack(pady=4)
            for w in (c, lb, tt):
                w.bind("<Button-1>", lambda e, n=nama: self.ke_cari(kategori=n))
                w.bind("<Enter>", lambda e, lb=lb, w2=warna: lb.config(bg=gelap(w2, .2)))
                w.bind("<Leave>", lambda e, lb=lb, w2=warna: lb.config(bg=w2))
        box = tk.Frame(p, bg="#FDECEC", highlightthickness=1, highlightbackground="#F7C6C6")
        box.pack(fill="x", pady=(26, 0))
        kep = tk.Frame(box, bg="#FDECEC")
        kep.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(kep, text="FLASH SALE", bg="#FDECEC", fg=MERAH, font=fn(16, True)).pack(side="left")
        tk.Label(kep, text="berakhir dalam", bg="#FDECEC", fg=REDUP, font=fn(10)).pack(side="left", padx=(12, 6))
        lbls = []
        for i in range(3):
            if i:
                tk.Label(kep, text=":", bg="#FDECEC", fg=MERAH, font=fn(12, True)).pack(side="left")
            l = tk.Label(kep, text="00", bg=MERAH, fg=PUTIH, font=fn(12, True), padx=7, pady=2)
            l.pack(side="left", padx=2)
            lbls.append(l)
        Btn(kep, "Lihat semua ›", lambda: self.ke_cari(promo=True), "bahaya", 9, padx=12, pady=4).pack(side="right")
        isi = tk.Frame(box, bg="#FDECEC")
        isi.pack(fill="x", padx=10, pady=(0, 14))
        self.grid_produk(isi, db.produk_seksi("sale", 5), sale=True)
        self._hitung_mundur(lbls)
        for judul, seksi, aksi in (("Buku Terlaris", "terlaris", lambda: self.ke_cari(kategori="Buku")),
                                   ("Baru Rilis", "baru", lambda: self.ke_cari(kategori="Buku"))):
            self.judul(p, judul, "Lihat semua ›", aksi)
            g = tk.Frame(p, bg=BG)
            g.pack(fill="x")
            self.grid_produk(g, db.produk_seksi(seksi, 5))
        self.judul(p, "Rekomendasi Brand Pilihan")
        chips = tk.Frame(p, bg=BG)
        chips.pack(fill="x", pady=(0, 8))
        for b in ("Menulisku", "Tasku", "Kukita", "Teknoku", "Aktifku"):
            Btn(chips, b, lambda b=b: self.ke_cari(kata=b), "hantu", 9, padx=14, pady=5).pack(side="left", padx=(0, 8))
        g = tk.Frame(p, bg=BG)
        g.pack(fill="x")
        self.grid_produk(g, db.produk_seksi("brand", 5))
        nl = tk.Frame(p, bg=PRIMER)
        nl.pack(fill="x", pady=(30, 0))
        tk.Label(nl, text="Dapatkan info promo terbaru", bg=PRIMER, fg=PUTIH, font=fn(14, True)).pack(side="left", padx=24, pady=22)
        var = tk.StringVar()
        e = tk.Entry(nl, textvariable=var, relief="flat", font=fn(11), width=32)
        e.pack(side="left", ipady=7)

        def langganan():
            if db.validasi_email(var.get().strip()):
                self.toast("Terima kasih! Anda berlangganan info promo.")
                var.set("")
            else:
                self.toast("Format email tidak valid.", "err")
        Btn(nl, "Berlangganan", langganan, "aksen", 10).pack(side="left", padx=8)

    def _hitung_mundur(self, lbls):
        now = datetime.datetime.now()
        akhir = (now + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        sisa = int((akhir - now).total_seconds())
        for l, v in zip(lbls, (sisa // 3600, sisa % 3600 // 60, sisa % 60)):
            l.config(text=f"{v:02d}")
        self._jadwal("h:hitung", 1000, lambda: self._hitung_mundur(lbls))

    # ---------------------------------------------------- cari
    def hal_cari(self, p):
        c, fl = self.cs, self.flt
        hasil = db.cari_produk(c["kategori"], c["kata"], c["promo"])
        try:
            hmin = int(fl["hmin"]) if fl["hmin"] else 0
            hmax = int(fl["hmax"]) if fl["hmax"] else 10 ** 12
        except ValueError:
            hmin, hmax = 0, 10 ** 12
        hasil = [x for x in hasil if hmin <= db.harga_akhir(x) <= hmax and x["rating"] >= fl["rating"]
                 and (not fl["diskon"] or x["diskon"] > 0) and (not fl["stok"] or x["stok"] > 0)]
        kunci = {"Terlaris": (lambda x: -x["terjual"]), "Harga Terendah": db.harga_akhir,
                 "Harga Tertinggi": (lambda x: -db.harga_akhir(x)), "Rating Tertinggi": (lambda x: -x["rating"]),
                 "Diskon Terbesar": (lambda x: -x["diskon"])}[fl["urut"]]
        hasil.sort(key=kunci)
        judul = f"Hasil untuk \"{c['kata']}\"" if c["kata"] else ("Promo & Diskon" if c["promo"] else (c["kategori"] or "Semua Produk"))
        tk.Label(p, text=judul, bg=BG, fg=TEKS, font=fn(18, True)).pack(anchor="w", pady=(20, 0))
        tk.Label(p, text=f"{len(hasil)} produk ditemukan", bg=BG, fg=REDUP, font=fn(10)).pack(anchor="w", pady=(0, 10))
        badan = tk.Frame(p, bg=BG)
        badan.pack(fill="x")
        sb = self.panel(badan)
        sb.pack(side="left", anchor="n", padx=(0, 16))
        isi = tk.Frame(sb, bg=PUTIH)
        isi.pack(padx=14, pady=12)
        tk.Label(isi, text="Filter", bg=PUTIH, fg=TEKS, font=fn(12, True)).pack(anchor="w")
        tk.Label(isi, text="Harga (Rp)", bg=PUTIH, fg=REDUP, font=fn(9, True)).pack(anchor="w", pady=(10, 2))
        r = tk.Frame(isi, bg=PUTIH)
        r.pack(fill="x")
        v1, v2 = tk.StringVar(value=fl["hmin"]), tk.StringVar(value=fl["hmax"])
        for v in (v1, v2):
            tk.Entry(r, textvariable=v, width=9, relief="flat", highlightthickness=1, highlightbackground=GARIS,
                     highlightcolor=PRIMER, font=fn(10)).pack(side="left", padx=(0, 4), ipady=4)
        tk.Label(isi, text="Rating minimal", bg=PUTIH, fg=REDUP, font=fn(9, True)).pack(anchor="w", pady=(10, 2))
        vr = tk.DoubleVar(value=fl["rating"])
        for t, n in (("Semua", 0.0), ("4.0 ke atas", 4.0), ("4.5 ke atas", 4.5), ("4.8 ke atas", 4.8)):
            tk.Radiobutton(isi, text=t, variable=vr, value=n, bg=PUTIH, activebackground=PUTIH, font=fn(10),
                           anchor="w").pack(fill="x")
        vd, vs = tk.BooleanVar(value=fl["diskon"]), tk.BooleanVar(value=fl["stok"])
        tk.Checkbutton(isi, text="Hanya yang diskon", variable=vd, bg=PUTIH, activebackground=PUTIH, font=fn(10)).pack(anchor="w", pady=(10, 0))
        tk.Checkbutton(isi, text="Stok tersedia", variable=vs, bg=PUTIH, activebackground=PUTIH, font=fn(10)).pack(anchor="w")

        def terapkan():
            fl.update(hmin=v1.get().strip(), hmax=v2.get().strip(), rating=vr.get(), diskon=vd.get(), stok=vs.get(), batas=12)
            self._segarkan()

        def reset():
            self.flt = self._filter_awal()
            self._segarkan()
        Btn(isi, "Terapkan", terapkan, "primer", 10).pack(fill="x", pady=(12, 4))
        Btn(isi, "Reset Filter", reset, "hantu", 9).pack(fill="x")
        kanan = tk.Frame(badan, bg=BG)
        kanan.pack(side="left", fill="both", expand=True)
        bar = tk.Frame(kanan, bg=BG)
        bar.pack(fill="x", pady=(0, 6))
        tk.Label(bar, text="Urutkan:", bg=BG, fg=REDUP, font=fn(10)).pack(side="left")
        vu = tk.StringVar(value=fl["urut"])
        cb = ttk.Combobox(bar, textvariable=vu, state="readonly", width=18, values=list(
            ["Terlaris", "Harga Terendah", "Harga Tertinggi", "Rating Tertinggi", "Diskon Terbesar"]))
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda e: (fl.update(urut=vu.get()), self._segarkan()))
        if not hasil:
            self.panel(kanan, fill="x", pady=10)
            k = self.panel(kanan, fill="x")
            tk.Label(k, text="Produk tidak ditemukan", bg=PUTIH, fg=TEKS, font=fn(14, True)).pack(pady=(40, 4))
            tk.Label(k, text="Coba kata kunci lain atau ubah filter.", bg=PUTIH, fg=REDUP, font=fn(10)).pack()
            Btn(k, "Lihat Semua Produk", lambda: self.ke_cari(), "primer").pack(pady=24)
            return
        g = tk.Frame(kanan, bg=BG)
        g.pack(fill="x")
        self.grid_produk(g, hasil[:fl["batas"]], kolom=4)
        if len(hasil) > fl["batas"]:
            Btn(kanan, "Muat Lebih Banyak", lambda: (fl.update(batas=fl["batas"] + 8), self._segarkan()), "garis").pack(pady=14)

    # ---------------------------------------------------- detail
    def hal_detail(self, p, pid):
        d = db.ambil_produk(pid)
        if not d:
            tk.Label(p, text="Produk tidak ditemukan.", bg=BG, fg=MERAH, font=fn(14, True)).pack(pady=60)
            return
        k = self.panel(p, fill="x", pady=(20, 0))
        isi = tk.Frame(k, bg=PUTIH)
        isi.pack(fill="x", padx=24, pady=24)
        cv = Cover(isi, d, w=300, h=400, bg=PUTIH, heart=pid in self.wish, on_heart=lambda: self._toggle_wish(pid, cv))
        cv.pack(side="left", anchor="n")
        cv.fade_in(0)
        kn = tk.Frame(isi, bg=PUTIH)
        kn.pack(side="left", fill="both", expand=True, padx=(28, 0))
        tk.Label(kn, text=d["judul"], bg=PUTIH, fg=TEKS, font=fn(20, True), wraplength=520, justify="left").pack(anchor="w")
        tk.Label(kn, text=f"oleh {d['penulis']}  |  {d['kategori']}", bg=PUTIH, fg=REDUP, font=fn(10)).pack(anchor="w", pady=(4, 6))
        tk.Label(kn, text=f"{self.bintang(d['rating'])}  {d['rating']:.1f}   ·   Terjual {d['terjual']}", bg=PUTIH, fg="#E4B400", font=fn(11, True)).pack(anchor="w")
        hb = tk.Frame(kn, bg="#F7F9FC")
        hb.pack(fill="x", pady=14)
        tk.Label(hb, text=rupiah(db.harga_akhir(d)), bg="#F7F9FC", fg=PRIMER, font=fn(24, True)).pack(side="left", padx=14, pady=10)
        if d["diskon"]:
            tk.Label(hb, text=rupiah(d["harga"]), bg="#F7F9FC", fg=REDUP, font=F_CORET).pack(side="left")
            tk.Label(hb, text=f"-{d['diskon']}%", bg=MERAH, fg=PUTIH, font=fn(10, True), padx=6).pack(side="left", padx=8)
        tk.Label(kn, text=d["deskripsi"], bg=PUTIH, fg=TEKS, font=fn(11), wraplength=520, justify="left").pack(anchor="w", pady=(0, 10))
        stok_txt = f"Stok tersedia: {d['stok']}" if d["stok"] > 5 else (f"Stok tinggal {d['stok']}!" if d["stok"] > 0 else "Stok habis")
        tk.Label(kn, text=stok_txt, bg=PUTIH, fg=HIJAU if d["stok"] > 5 else MERAH, font=fn(10, True)).pack(anchor="w")
        qv = tk.IntVar(value=1)
        st = tk.Frame(kn, bg=PUTIH)
        st.pack(anchor="w", pady=14)
        tk.Label(st, text="Jumlah", bg=PUTIH, fg=REDUP, font=fn(10)).pack(side="left", padx=(0, 10))
        lq = tk.Label(st, textvariable=qv, bg=PUTIH, font=fn(12, True), width=3)

        def ubah(dl):
            qv.set(max(1, min(max(1, d["stok"]), qv.get() + dl)))
        Btn(st, "−", lambda: ubah(-1), "hantu", 11, padx=10, pady=2).pack(side="left")
        lq.pack(side="left")
        Btn(st, "+", lambda: ubah(1), "hantu", 11, padx=10, pady=2).pack(side="left")
        ab = tk.Frame(kn, bg=PUTIH)
        ab.pack(anchor="w")
        Btn(ab, "+ Keranjang", lambda: self.tambah(pid, qv.get()), "garis", 11, padx=22, pady=9).pack(side="left", padx=(0, 10))
        Btn(ab, "Beli Sekarang", lambda: (self.tambah(pid, qv.get()) and self.buka("keranjang")), "aksen", 11, padx=22, pady=9).pack(side="left")
        serupa = db.produk_serupa(pid, 5)
        if serupa:
            self.judul(p, "Produk Serupa")
            g = tk.Frame(p, bg=BG)
            g.pack(fill="x")
            self.grid_produk(g, serupa)

    # ---------------------------------------------------- voucher bersama
    def _blok_voucher(self, parent, ambil, saat_ubah):
        f = tk.Frame(parent, bg=PUTIH)
        tk.Label(f, text="Kode Voucher", bg=PUTIH, fg=REDUP, font=fn(9, True)).pack(anchor="w")
        r = tk.Frame(f, bg=PUTIH)
        r.pack(fill="x", pady=3)
        var = tk.StringVar(value=self.voucher)
        tk.Entry(r, textvariable=var, relief="flat", font=fn(11), highlightthickness=1, highlightbackground=GARIS,
                 highlightcolor=PRIMER).pack(side="left", fill="x", expand=True, ipady=5)
        msg = tk.Label(f, text="", bg=PUTIH, font=fn(9), anchor="w", wraplength=300, justify="left")

        def pakai(kode=None):
            if kode is not None:
                var.set(kode)
            kode = var.get().strip().upper()
            sub, ong = ambil()
            ok, pesan, _ = db.hitung_voucher(kode, sub, ong)
            self.voucher = kode if (ok and kode) else ""
            msg.config(text=pesan, fg=HIJAU if ok else MERAH)
            if pesan:
                self.toast(pesan, "ok" if ok else "err")
            saat_ubah()
        Btn(r, "Pakai", pakai, "primer", 9, padx=12, pady=5).pack(side="left", padx=(6, 0))
        msg.pack(fill="x")
        ch = tk.Frame(f, bg=PUTIH)
        ch.pack(fill="x", pady=(2, 0))
        for kode in db.VOUCHER:
            l = tk.Label(ch, text=kode, bg="#FFF3E6", fg=AKSEN, font=fn(8, True), padx=6, pady=2, cursor="hand2")
            l.pack(side="left", padx=(0, 4))
            l.bind("<Button-1>", lambda e, k=kode: pakai(k))
        return f

    # ---------------------------------------------------- keranjang
    def hal_keranjang(self, p):
        tk.Label(p, text="Keranjang Belanja", bg=BG, fg=TEKS, font=fn(18, True)).pack(anchor="w", pady=(20, 10))
        item = self._detail_keranjang()
        if not item:
            k = self.panel(p, fill="x")
            tk.Label(k, text="Keranjang Anda masih kosong", bg=PUTIH, fg=TEKS, font=fn(14, True)).pack(pady=(50, 4))
            tk.Label(k, text="Yuk, temukan buku dan perlengkapan favoritmu.", bg=PUTIH, fg=REDUP).pack()
            Btn(k, "Mulai Belanja", lambda: self.ke_cari(), "primer").pack(pady=26)
            return
        sub = self._subtotal()
        badan = tk.Frame(p, bg=BG)
        badan.pack(fill="x")
        kiri = tk.Frame(badan, bg=BG)
        kiri.pack(side="left", fill="both", expand=True, padx=(0, 16), anchor="n")
        ok = self.panel(kiri, fill="x", pady=(0, 10))
        sisa = db.MIN_GRATIS_ONGKIR - sub
        ib = tk.Frame(ok, bg=PUTIH)
        ib.pack(fill="x", padx=16, pady=12)
        tk.Label(ib, text="Selamat! Ongkir Reguler GRATIS." if sisa <= 0 else f"Belanja {rupiah(sisa)} lagi untuk gratis ongkir Reguler",
                 bg=PUTIH, fg=HIJAU if sisa <= 0 else TEKS, font=fn(10, True)).pack(anchor="w", pady=(0, 6))
        Bar(ib, min(1.0, sub / db.MIN_GRATIS_ONGKIR), HIJAU if sisa <= 0 else AKSEN, 10).pack(fill="x")
        for pr, q in item:
            r = self.panel(kiri, fill="x", pady=4)
            i = tk.Frame(r, bg=PUTIH)
            i.pack(fill="x", padx=12, pady=10)
            Cover(i, pr, w=64, h=84, kecil=True, bg=PUTIH, on_click=lambda x=pr: self.buka("detail", x["id"])).pack(side="left")
            t = tk.Frame(i, bg=PUTIH)
            t.pack(side="left", fill="x", expand=True, padx=12)
            tk.Label(t, text=pr["judul"], bg=PUTIH, fg=TEKS, font=fn(11, True), anchor="w", wraplength=330, justify="left").pack(anchor="w")
            tk.Label(t, text=rupiah(db.harga_akhir(pr)), bg=PUTIH, fg=PRIMER, font=fn(11, True)).pack(anchor="w")
            st = tk.Frame(i, bg=PUTIH)
            st.pack(side="left", padx=10)
            Btn(st, "−", lambda x=pr: self._qty(x["id"], -1), "hantu", 11, padx=9, pady=1).pack(side="left")
            tk.Label(st, text=str(q), bg=PUTIH, font=fn(11, True), width=3).pack(side="left")
            Btn(st, "+", lambda x=pr: self._qty(x["id"], 1), "hantu", 11, padx=9, pady=1).pack(side="left")
            tk.Label(i, text=rupiah(db.harga_akhir(pr) * q), bg=PUTIH, fg=TEKS, font=fn(11, True), width=12).pack(side="left")
            Btn(i, "✕", lambda x=pr: self._qty(x["id"], -999), "bahaya", 10, padx=8, pady=1).pack(side="left")
        kn = self.panel(badan)
        kn.pack(side="left", anchor="n")
        isi = tk.Frame(kn, bg=PUTIH)
        isi.pack(padx=18, pady=16)
        tk.Label(isi, text="Ringkasan Belanja", bg=PUTIH, fg=TEKS, font=fn(13, True)).pack(anchor="w", pady=(0, 8))
        self._blok_voucher(isi, lambda: (sub, 15000), self._segarkan).pack(fill="x", pady=(0, 10))
        _, _, pot = db.hitung_voucher(self.voucher, sub, 15000)
        for t, v, c in (("Subtotal", rupiah(sub), TEKS), ("Potongan voucher", "-" + rupiah(pot), HIJAU)):
            r = tk.Frame(isi, bg=PUTIH)
            r.pack(fill="x", pady=2)
            tk.Label(r, text=t, bg=PUTIH, fg=REDUP).pack(side="left")
            tk.Label(r, text=v, bg=PUTIH, fg=c, font=fn(10, True)).pack(side="right")
        tk.Label(isi, text="Ongkir dihitung saat checkout", bg=PUTIH, fg=REDUP, font=fn(9)).pack(anchor="w", pady=(2, 8))
        r = tk.Frame(isi, bg=PUTIH)
        r.pack(fill="x", pady=(4, 12))
        tk.Label(r, text="Total", bg=PUTIH, font=fn(12, True)).pack(side="left")
        tk.Label(r, text=rupiah(max(0, sub - pot)), bg=PUTIH, fg=PRIMER, font=fn(16, True)).pack(side="right")
        Btn(isi, "Lanjut ke Pembayaran", lambda: self._perlu_login("checkout"), "aksen", 11, pady=9).pack(fill="x")

    def _qty(self, pid, d):
        q = self.keranjang.get(pid, 0) + d
        pr = db.ambil_produk(pid)
        if q <= 0:
            self.keranjang.pop(pid, None)
        elif pr and q > pr["stok"]:
            self.toast(f"Stok hanya tersisa {pr['stok']}.", "err")
            return
        else:
            self.keranjang[pid] = q
        self._badge()
        self._segarkan()

    # ---------------------------------------------------- pilihan berbentuk kartu
    def pilihan_kartu(self, parent, opsi, var, saat_ubah=None):
        baris = {}

        def segar():
            for k, (fr, ws) in baris.items():
                a = var.get() == k
                bg = "#F0F7FD" if a else PUTIH
                fr.config(highlightbackground=PRIMER if a else GARIS, bg=bg)
                for w in ws:
                    w.config(bg=bg)
                ws[0].config(text="◉" if a else "○", fg=PRIMER if a else REDUP)

        def pilih(k):
            var.set(k)
            segar()
            if saat_ubah:
                saat_ubah()
        for k, judul, ket in opsi:
            fr = tk.Frame(parent, bg=PUTIH, highlightthickness=2, highlightbackground=GARIS, cursor="hand2")
            fr.pack(fill="x", pady=3)
            rad = tk.Label(fr, text="○", font=fn(13), bg=PUTIH)
            rad.pack(side="left", padx=(10, 6), pady=8)
            tt = tk.Label(fr, text=judul, bg=PUTIH, fg=TEKS, font=fn(10, True))
            tt.pack(side="left")
            kt = tk.Label(fr, text=ket, bg=PUTIH, fg=REDUP, font=fn(9))
            kt.pack(side="right", padx=12)
            baris[k] = (fr, (rad, tt, kt))
            for w in (fr, rad, tt, kt):
                w.bind("<Button-1>", lambda e, k=k: pilih(k))
        segar()

    # ---------------------------------------------------- checkout
    def hal_checkout(self, p):
        item = self._detail_keranjang()
        if not self.user or not item:
            tk.Label(p, text="Keranjang kosong atau Anda belum masuk.", bg=BG, fg=REDUP, font=fn(13)).pack(pady=60)
            return
        tk.Label(p, text="Checkout", bg=BG, fg=TEKS, font=fn(18, True)).pack(anchor="w", pady=(20, 10))
        badan = tk.Frame(p, bg=BG)
        badan.pack(fill="x")
        kiri = tk.Frame(badan, bg=BG)
        kiri.pack(side="left", fill="both", expand=True, padx=(0, 16), anchor="n")
        u = self.user
        a = self.panel(kiri, fill="x")
        ai = tk.Frame(a, bg=PUTIH)
        ai.pack(fill="x", padx=18, pady=14)
        tk.Label(ai, text="1. Alamat Pengiriman", bg=PUTIH, fg=TEKS, font=fn(12, True)).pack(anchor="w", pady=(0, 6))
        F = {}
        grid = tk.Frame(ai, bg=PUTIH)
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)
        for i, (kunci, lab, nilai) in enumerate([("nama", "Nama Penerima", u["nama"]), ("telepon", "No. Telepon", u["telepon"]),
                                                 ("alamat", "Alamat Lengkap", u["alamat"]), ("kota", "Kota", u["kota"]),
                                                 ("kodepos", "Kode Pos", u["kodepos"])]):
            f, e, v, g = self.isian(grid, lab, nilai)
            f.grid(row=i // 2, column=i % 2, sticky="ew", padx=4)
            F[kunci] = (e, v, g)
        k = self.panel(kiri, fill="x", pady=10)
        ki = tk.Frame(k, bg=PUTIH)
        ki.pack(fill="x", padx=18, pady=14)
        tk.Label(ki, text="2. Metode Pengiriman", bg=PUTIH, fg=TEKS, font=fn(12, True)).pack(anchor="w", pady=(0, 4))
        vk = tk.StringVar(value="Reguler (3-5 hari)")
        vp = tk.StringVar(value=db.PEMBAYARAN[0])
        sub = self._subtotal()
        self.pilihan_kartu(ki, [(n, n, rupiah(h)) for n, h in db.KURIR.items()], vk, lambda: perbarui())
        b = self.panel(kiri, fill="x")
        bi = tk.Frame(b, bg=PUTIH)
        bi.pack(fill="x", padx=18, pady=14)
        tk.Label(bi, text="3. Metode Pembayaran", bg=PUTIH, fg=TEKS, font=fn(12, True)).pack(anchor="w", pady=(0, 4))
        self.pilihan_kartu(bi, [(n, n, "") for n in db.PEMBAYARAN], vp)
        kn = self.panel(badan)
        kn.pack(side="left", anchor="n")
        isi = tk.Frame(kn, bg=PUTIH)
        isi.pack(padx=18, pady=16)
        tk.Label(isi, text="Ringkasan Pesanan", bg=PUTIH, fg=TEKS, font=fn(13, True)).pack(anchor="w", pady=(0, 6))
        for pr, q in item:
            r = tk.Frame(isi, bg=PUTIH)
            r.pack(fill="x", pady=1)
            tk.Label(r, text=f"{pr['judul'][:26]} x{q}", bg=PUTIH, fg=REDUP, font=fn(9)).pack(side="left")
            tk.Label(r, text=rupiah(db.harga_akhir(pr) * q), bg=PUTIH, font=fn(9, True)).pack(side="right")
        L = {}
        self._blok_voucher(isi, lambda: (sub, db.hitung_ongkir(vk.get(), sub)), lambda: perbarui()).pack(fill="x", pady=8)
        for kunci, teks in (("sub", "Subtotal"), ("ong", "Ongkos kirim"), ("pot", "Potongan voucher"), ("tot", "Total")):
            r = tk.Frame(isi, bg=PUTIH)
            r.pack(fill="x", pady=2)
            tk.Label(r, text=teks, bg=PUTIH, fg=TEKS if kunci == "tot" else REDUP, font=fn(12 if kunci == "tot" else 10, kunci == "tot")).pack(side="left")
            L[kunci] = tk.Label(r, text="", bg=PUTIH, fg=PRIMER if kunci == "tot" else TEKS, font=fn(15 if kunci == "tot" else 10, True))
            L[kunci].pack(side="right")

        def perbarui():
            ong = db.hitung_ongkir(vk.get(), sub)
            _, _, pot = db.hitung_voucher(self.voucher, sub, ong)
            L["sub"].config(text=rupiah(sub))
            L["ong"].config(text="GRATIS" if ong == 0 else rupiah(ong), fg=HIJAU if ong == 0 else TEKS)
            L["pot"].config(text="-" + rupiah(pot), fg=HIJAU)
            L["tot"].config(text=rupiah(max(0, sub + ong - pot)))
        perbarui()

        def pesan():
            data = {k: F[k][1].get().strip() for k in F}
            galat = {"nama": "Nama minimal 3 karakter." if len(data["nama"]) < 3 else "",
                     "telepon": "Telepon harus 9-14 digit angka." if not (data["telepon"].isdigit() and 9 <= len(data["telepon"]) <= 14) else "",
                     "alamat": "Alamat minimal 10 karakter." if len(data["alamat"]) < 10 else "",
                     "kota": "Kota wajib diisi." if not data["kota"] else "",
                     "kodepos": "Kode pos harus 5 digit." if not (data["kodepos"].isdigit() and len(data["kodepos"]) == 5) else ""}
            for kk, (e, v, g) in F.items():
                self.tandai(e, g, galat[kk])
            if any(galat.values()):
                self.toast("Periksa kembali data pengiriman Anda.", "err")
                return
            ok, hasil = db.buat_pesanan(self.user["id"], dict(self.keranjang), data, vk.get(), vp.get(), self.voucher)
            if not ok:
                self.toast(hasil, "err")
                return
            self.keranjang, self.voucher = {}, ""
            self._badge()
            self.buka("sukses", hasil)
        Btn(isi, "Buat Pesanan", pesan, "aksen", 12, pady=10).pack(fill="x", pady=(12, 0))

    def hal_sukses(self, p, no):
        pes, items = db.ambil_pesanan(no)
        Centang(p).pack(pady=(24, 0))
        tk.Label(p, text="Pesanan Berhasil Dibuat!", bg=BG, fg=TEKS, font=fn(20, True)).pack()
        tk.Label(p, text=f"Nomor pesanan: {no}", bg=BG, fg=REDUP, font=fn(11)).pack(pady=(2, 14))
        k = self.panel(p)
        k.pack()
        i = tk.Frame(k, bg=PUTIH)
        i.pack(padx=40, pady=20)
        tk.Label(i, text="Total Pembayaran", bg=PUTIH, fg=REDUP).pack()
        tk.Label(i, text=rupiah(pes["total"]), bg=PUTIH, fg=PRIMER, font=fn(22, True)).pack()
        if pes["status"] == "Menunggu Pembayaran":
            tk.Label(i, text=f"Metode: {pes['pembayaran']}", bg=PUTIH, fg=REDUP, pady=4).pack()
            tk.Label(i, text=f"Nomor Virtual Account: 8808{no[2:]}00", bg="#F7F9FC", fg=TEKS, font=fn(12, True), padx=14, pady=6).pack(pady=4)
            tk.Label(i, text="Selesaikan pembayaran dalam 24 jam.", bg=PUTIH, fg=AKSEN, font=fn(10)).pack()
            Btn(i, "Simulasikan Pembayaran", lambda: self._simulasi_bayar(no), "hijau", 11, pady=9).pack(pady=(12, 0), fill="x")
        else:
            tk.Label(i, text="Pesanan sedang dikemas. Bayar saat barang tiba.", bg=PUTIH, fg=HIJAU, font=fn(10, True)).pack(pady=6)
        r = tk.Frame(p, bg=BG)
        r.pack(pady=16)
        Btn(r, "Lihat Pesanan", lambda: self.buka("pesanan", no), "primer").pack(side="left", padx=4)
        Btn(r, "Lanjut Belanja", self.ke_beranda, "garis").pack(side="left", padx=4)

    def _simulasi_bayar(self, no):
        dlg = tk.Toplevel(self.root)
        dlg.title("Memproses pembayaran")
        dlg.transient(self.root)
        dlg.geometry("+%d+%d" % (self.root.winfo_rootx() + 400, self.root.winfo_rooty() + 250))
        dlg.configure(bg=PUTIH)
        tk.Label(dlg, text="Memproses pembayaran...", bg=PUTIH, font=fn(12, True), padx=40, pady=18).pack()
        Bar(dlg, 1.0, PRIMER, 8).pack(fill="x", padx=30, pady=(0, 24))

        def selesai():
            try:
                dlg.destroy()
            except tk.TclError:
                pass
            ok, pesan = db.bayar_pesanan(no)
            self.toast("Pembayaran berhasil!" if ok else pesan, "ok" if ok else "err")
            if self.kini[0] in ("sukses", "pesanan"):
                self.buka("pesanan", no)
        self.root.after(1400, selesai)

    # ---------------------------------------------------- masuk / daftar
    def hal_masuk(self, p, tab="masuk"):
        k = tk.Frame(p, bg=PUTIH, highlightthickness=1, highlightbackground=GARIS)
        k.pack(pady=36)
        Gelembung(k).pack(side="left")
        kn = tk.Frame(k, bg=PUTIH, width=460, height=540)
        kn.pack(side="left")
        kn.pack_propagate(False)
        self.form = tk.Frame(kn, bg=PUTIH)
        self.form.place(relx=.5, rely=.5, anchor="center")
        self._bangun_form(tab)

    def _bangun_form(self, mode):
        for w in self.form.winfo_children():
            w.destroy()
        tabs = tk.Frame(self.form, bg=PUTIH)
        tabs.pack(fill="x", pady=(0, 14))
        for m, t in (("masuk", "Masuk"), ("daftar", "Daftar")):
            l = tk.Label(tabs, text=t, bg=PUTIH, fg=PRIMER if m == mode else REDUP, font=fn(14, True), padx=16, pady=4, cursor="hand2")
            l.pack(side="left")
            l.bind("<Button-1>", lambda e, m=m: self._bangun_form(m))
            tk.Frame(tabs, bg=PUTIH).pack(side="left")
        tk.Label(self.form, text="Masuk ke akun Anda" if mode == "masuk" else "Buat akun baru", bg=PUTIH, fg=TEKS, font=fn(18, True)).pack(anchor="w")
        tk.Label(self.form, text="Belanja lebih mudah dengan akun BukuKita." if mode == "masuk" else "Gratis dan hanya butuh satu menit.",
                 bg=PUTIH, fg=REDUP).pack(anchor="w", pady=(0, 12))
        kolom = tk.Frame(self.form, bg=PUTIH, width=340)
        kolom.pack()
        nama = None
        if mode == "daftar":
            f, en, nama, gn = self.isian(kolom, "Nama Lengkap")
            f.pack(fill="x")
        f, ee, em, ge = self.isian(kolom, "Email")
        f.pack(fill="x")
        f, ep, pw, gp = self.isian(kolom, "Kata Sandi", show="•")
        f.pack(fill="x")
        lihat = tk.Label(f, text="Tampilkan", bg=PUTIH, fg=PRIMER, font=fn(8, True), cursor="hand2")
        lihat.place(relx=1.0, y=0, anchor="ne")
        lihat.bind("<Button-1>", lambda e: (ep.config(show="" if ep.cget("show") else "•"), lihat.config(text="Sembunyikan" if not ep.cget("show") else "Tampilkan")))
        konf = None
        if mode == "daftar":
            seg = [tk.Frame(f, bg=GARIS, height=5) for _ in range(4)]
            sr = tk.Frame(f, bg=PUTIH)
            sr.pack(fill="x")
            for s in seg:
                s.pack(in_=sr, side="left", fill="x", expand=True, padx=1)
            ls = tk.Label(f, text="", bg=PUTIH, fg=REDUP, font=fn(8), anchor="w")
            ls.pack(fill="x")

            def meter(_=None):
                skor, lab = db.kekuatan_password(pw.get())
                for i, s in enumerate(seg):
                    s.config(bg=[MERAH, AKSEN, "#E0B400", HIJAU][min(skor, 4) - 1 if skor else 0] if i < skor else GARIS)
                ls.config(text=lab)
            ep.bind("<KeyRelease>", meter)
            f2, ek, konf, gk = self.isian(kolom, "Ulangi Kata Sandi", show="•")
            f2.pack(fill="x")
        galat = tk.Label(self.form, text="", bg=PUTIH, fg=MERAH, font=fn(9), wraplength=340, justify="left")
        galat.pack(pady=4)

        def kirim(_=None):
            if mode == "masuk":
                u, pesan = db.login(em.get(), pw.get())
            else:
                if pw.get() != konf.get():
                    u, pesan = None, "Kata sandi dan ulangannya tidak sama."
                else:
                    u, pesan = db.daftar(nama.get(), em.get(), pw.get())
            if u:
                self._sukses_login(u)
            else:
                galat.config(text=pesan)
                self._getar(0)
        for e in (ee, ep):
            e.bind("<Return>", kirim)
        Btn(self.form, "Masuk" if mode == "masuk" else "Daftar Sekarang", kirim, "aksen", 12, pady=10).pack(fill="x", pady=(4, 8))
        if mode == "masuk":
            demo = tk.Frame(self.form, bg="#F7F9FC")
            demo.pack(fill="x", pady=6)
            tk.Label(demo, text="Akun admin demo: admin@bukukita.test", bg="#F7F9FC", fg=REDUP, font=fn(8)).pack(anchor="w", padx=8, pady=(6, 0))
            tk.Label(demo, text="Kata sandi: Admin123!", bg="#F7F9FC", fg=REDUP, font=fn(8)).pack(anchor="w", padx=8)
            Btn(demo, "Isi otomatis", lambda: (em.set("admin@bukukita.test"), pw.set("Admin123!")), "garis", 8, padx=8, pady=2).pack(anchor="w", padx=8, pady=6)

    def _getar(self, i):
        geser = [14, -12, 9, -7, 4, -2, 0]
        if i < len(geser):
            self.form.place_configure(x=geser[i])
            self._jadwal("h:getar", 35, lambda: self._getar(i + 1))

    # ---------------------------------------------------- akun
    def hal_akun(self, p, tab="profil"):
        if not self.user:
            self._perlu_login("akun", tab)
            return
        tk.Label(p, text="Akun Saya", bg=BG, fg=TEKS, font=fn(18, True)).pack(anchor="w", pady=(20, 10))
        badan = tk.Frame(p, bg=BG)
        badan.pack(fill="x")
        sb = self.panel(badan)
        sb.pack(side="left", anchor="n", padx=(0, 16))
        tk.Label(sb, text=self.user["nama"], bg=PUTIH, fg=TEKS, font=fn(12, True), padx=18, pady=10).pack(anchor="w")
        for kode, t in (("profil", "Profil"), ("pesanan", "Pesanan Saya"), ("wishlist", "Wishlist"), ("keamanan", "Keamanan")):
            a = kode == tab
            l = tk.Label(sb, text=t, bg="#EAF3FB" if a else PUTIH, fg=PRIMER if a else TEKS, font=fn(10, True), anchor="w", padx=18, pady=9, width=18, cursor="hand2")
            l.pack(fill="x")
            l.bind("<Button-1>", lambda e, k=kode: self.buka("akun", k))
        isi = tk.Frame(badan, bg=BG)
        isi.pack(side="left", fill="both", expand=True)
        getattr(self, "_akun_" + tab)(isi)

    def _akun_profil(self, isi):
        k = self.panel(isi, fill="x")
        f = tk.Frame(k, bg=PUTIH)
        f.pack(fill="x", padx=20, pady=16)
        u = db.ambil_user(self.user["id"])
        F = {}
        for kunci, lab, ro in (("nama", "Nama", False), ("email", "Email", True), ("telepon", "Telepon", False),
                               ("alamat", "Alamat", False), ("kota", "Kota", False), ("kodepos", "Kode Pos", False)):
            fr, e, v, g = self.isian(f, lab, u[kunci], readonly=ro)
            fr.pack(fill="x")
            F[kunci] = (v, g)

        def simpan():
            ok, pesan = db.ubah_profil(self.user["id"], F["nama"][0].get(), F["telepon"][0].get().strip(), F["alamat"][0].get().strip(), F["kota"][0].get().strip(), F["kodepos"][0].get().strip())
            self.toast(pesan, "ok" if ok else "err")
            if ok:
                self.user = db.ambil_user(self.user["id"])
                self._isi_akun()
        Btn(f, "Simpan Perubahan", simpan, "primer").pack(anchor="w", pady=8)

    def _akun_pesanan(self, isi):
        daftar = db.daftar_pesanan(self.user["id"])
        if not daftar:
            k = self.panel(isi, fill="x")
            tk.Label(k, text="Belum ada pesanan.", bg=PUTIH, fg=REDUP, font=fn(12), pady=40).pack()
            return
        for o in daftar:
            k = self.panel(isi, fill="x", pady=4)
            i = tk.Frame(k, bg=PUTIH)
            i.pack(fill="x", padx=16, pady=12)
            t = tk.Frame(i, bg=PUTIH)
            t.pack(side="left")
            tk.Label(t, text=o["no_pesanan"], bg=PUTIH, fg=TEKS, font=fn(11, True)).pack(anchor="w")
            tk.Label(t, text=f"{o['tanggal']}  ·  {o['jumlah_item']} barang", bg=PUTIH, fg=REDUP, font=fn(9)).pack(anchor="w")
            Btn(i, "Detail", lambda n=o["no_pesanan"]: self.buka("pesanan", n), "garis", 9, padx=12, pady=4).pack(side="right")
            tk.Label(i, text=rupiah(o["total"]), bg=PUTIH, fg=PRIMER, font=fn(11, True)).pack(side="right", padx=16)
            self.badge_status(i, o["status"]).pack(side="right")

    def _akun_wishlist(self, isi):
        daftar = db.daftar_wishlist(self.user["id"])
        if not daftar:
            k = self.panel(isi, fill="x")
            tk.Label(k, text="Wishlist masih kosong. Tekan ikon hati pada produk.", bg=PUTIH, fg=REDUP, font=fn(11), pady=40).pack()
            return
        g = tk.Frame(isi, bg=BG)
        g.pack(fill="x")
        self.grid_produk(g, daftar, kolom=3)

    def _akun_keamanan(self, isi):
        k = self.panel(isi, fill="x")
        f = tk.Frame(k, bg=PUTIH)
        f.pack(fill="x", padx=20, pady=16)
        tk.Label(f, text="Ganti Kata Sandi", bg=PUTIH, fg=TEKS, font=fn(12, True)).pack(anchor="w", pady=(0, 6))
        a = self.isian(f, "Kata sandi lama", show="•")
        b = self.isian(f, "Kata sandi baru", show="•")
        c = self.isian(f, "Ulangi kata sandi baru", show="•")
        for x in (a, b, c):
            x[0].pack(fill="x")

        def ganti():
            if b[2].get() != c[2].get():
                self.toast("Kata sandi baru dan ulangannya tidak sama.", "err")
                return
            ok, pesan = db.ganti_password(self.user["id"], a[2].get(), b[2].get())
            self.toast(pesan, "ok" if ok else "err")
        Btn(f, "Ganti Kata Sandi", ganti, "primer").pack(anchor="w", pady=8)

    # ---------------------------------------------------- detail pesanan
    def hal_pesanan(self, p, no):
        o, items = db.ambil_pesanan(no)
        if not o or not self.user or (o["user_id"] != self.user["id"] and self.user["role"] != "admin"):
            tk.Label(p, text="Pesanan tidak ditemukan.", bg=BG, fg=MERAH, font=fn(14, True)).pack(pady=60)
            return
        h = tk.Frame(p, bg=BG)
        h.pack(fill="x", pady=(20, 10))
        tk.Label(h, text=f"Pesanan {no}", bg=BG, fg=TEKS, font=fn(18, True)).pack(side="left")
        self.badge_status(h, o["status"]).pack(side="left", padx=12)
        k = self.panel(p, fill="x")
        if o["status"] == db.STATUS_BATAL:
            tk.Label(k, text="Pesanan ini dibatalkan. Stok dikembalikan.", bg="#FDECEC", fg=MERAH, font=fn(11, True), pady=18).pack(fill="x")
        else:
            Linimasa(k, db.STATUS, db.STATUS.index(o["status"]), STATUS_WARNA[o["status"]]).pack(fill="x", padx=20, pady=10)
            if o["status"] == "Dikirim":
                tk.Label(k, text=f"Paket sedang dalam perjalanan ke {o['kota']}.", bg=PUTIH, fg="#7C3AED", font=fn(10, True)).pack()
                Bar(k, .65, "#7C3AED", 8).pack(fill="x", padx=30, pady=(4, 14))
        for t, v in (("Tanggal", o["tanggal"]), ("Penerima", f"{o['nama']} ({o['telepon']})"),
                     ("Alamat", f"{o['alamat']}, {o['kota']} {o['kodepos']}"), ("Pengiriman", o["kurir"]), ("Pembayaran", o["pembayaran"])):
            r = tk.Frame(p, bg=BG)
            r.pack(fill="x", pady=1)
            tk.Label(r, text=t, bg=BG, fg=REDUP, width=12, anchor="w").pack(side="left")
            tk.Label(r, text=v, bg=BG, fg=TEKS).pack(side="left")
        self.judul(p, "Barang")
        kk = self.panel(p, fill="x")
        for it in items:
            r = tk.Frame(kk, bg=PUTIH)
            r.pack(fill="x", padx=16, pady=6)
            tk.Label(r, text=f"{it['judul']} x{it['jumlah']}", bg=PUTIH, fg=TEKS).pack(side="left")
            tk.Label(r, text=rupiah(it["harga"] * it["jumlah"]), bg=PUTIH, font=fn(10, True)).pack(side="right")
        for t, v in (("Subtotal", o["subtotal"]), ("Ongkir", o["ongkir"]), ("Potongan", -o["potongan"]), ("Total", o["total"])):
            r = tk.Frame(kk, bg=PUTIH)
            r.pack(fill="x", padx=16, pady=2)
            tk.Label(r, text=t, bg=PUTIH, fg=REDUP).pack(side="left")
            tk.Label(r, text=rupiah(v) if v >= 0 else "-" + rupiah(-v), bg=PUTIH, fg=PRIMER if t == "Total" else TEKS, font=fn(11, True)).pack(side="right")
        ab = tk.Frame(p, bg=BG)
        ab.pack(anchor="e", pady=12)

        def aksi(fungsi):
            ok, pesan = fungsi(no)
            self.toast(pesan, "ok" if ok else "err")
            self._segarkan()
        if o["status"] == "Menunggu Pembayaran":
            Btn(ab, "Batalkan Pesanan", lambda: aksi(db.batalkan_pesanan), "bahaya").pack(side="left", padx=4)
            Btn(ab, "Bayar Sekarang", lambda: self._simulasi_bayar(no), "hijau").pack(side="left", padx=4)
        if o["status"] == "Dikirim":
            Btn(ab, "Pesanan Diterima", lambda: aksi(db.terima_pesanan), "hijau").pack(side="left", padx=4)

    # ---------------------------------------------------- admin
    def hal_admin(self, p):
        if not self.user or self.user["role"] != "admin":
            tk.Label(p, text="Halaman ini hanya untuk admin.", bg=BG, fg=MERAH, font=fn(14, True)).pack(pady=60)
            return
        tk.Label(p, text="Panel Admin", bg=BG, fg=TEKS, font=fn(18, True)).pack(anchor="w", pady=(20, 10))
        nb = ttk.Notebook(p)
        nb.pack(fill="x")
        for fungsi, judul in ((self._adm_dashboard, "Dashboard"), (self._adm_produk, "Produk"), (self._adm_pesanan, "Pesanan"), (self._adm_user, "Pengguna")):
            f = tk.Frame(nb, bg=PUTIH)
            nb.add(f, text=judul)
            fungsi(f)

    def _naik(self, lbl, target, fmt, kunci, i=0):
        lbl.config(text=fmt(int(target * ease((i + 1) / 18))))
        if i < 17:
            self._jadwal(kunci, 22, lambda: self._naik(lbl, target, fmt, kunci, i + 1))

    def _adm_dashboard(self, f):
        s = db.statistik()
        r = tk.Frame(f, bg=PUTIH)
        r.pack(fill="x", padx=16, pady=16)
        for i, (t, v, fmt) in enumerate([("Pendapatan", s["pendapatan"], rupiah), ("Pesanan", s["pesanan"], str), ("Pengguna", s["pengguna"], str),
                                         ("Produk", s["produk"], str), ("Stok tipis", s["stok_tipis"], str)]):
            r.grid_columnconfigure(i, weight=1, uniform="t")
            c = tk.Frame(r, bg="#F7F9FC", highlightthickness=1, highlightbackground=GARIS)
            c.grid(row=0, column=i, padx=5, sticky="ew")
            tk.Label(c, text=t, bg="#F7F9FC", fg=REDUP, font=fn(9, True)).pack(pady=(10, 0))
            l = tk.Label(c, text="0", bg="#F7F9FC", fg=PRIMER, font=fn(16, True))
            l.pack(pady=(0, 10))
            self._naik(l, v, fmt, f"h:naik{i}")
        tk.Label(f, text="Pesanan per status", bg=PUTIH, fg=TEKS, font=fn(11, True)).pack(anchor="w", padx=20)
        Grafik(f, s["per_status"]).pack(pady=(4, 16))

    def _tree(self, f, kolom, lebar, tinggi=11):
        t = ttk.Treeview(f, columns=[k for k, _ in kolom], show="headings", height=tinggi)
        for (k, jd), w in zip(kolom, lebar):
            t.heading(k, text=jd)
            t.column(k, width=w, anchor="w")
        sb = ttk.Scrollbar(f, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True, padx=(16, 0), pady=12)
        sb.pack(side="left", fill="y", pady=12, padx=(0, 16))
        return t

    def _adm_produk(self, f):
        isi = tk.Frame(f, bg=PUTIH)
        isi.pack(fill="x")
        t = self._tree(isi, [("id", "ID"), ("judul", "Judul"), ("kat", "Kategori"), ("harga", "Harga"), ("dsk", "Diskon"), ("stok", "Stok"), ("tj", "Terjual")], [40, 300, 100, 100, 60, 60, 70])

        def muat():
            t.delete(*t.get_children())
            for x in db.cari_produk():
                t.insert("", "end", iid=str(x["id"]), values=(x["id"], x["judul"], x["kategori"], rupiah(x["harga"]), f"{x['diskon']}%", x["stok"], x["terjual"]))
        muat()
        kn = tk.Frame(isi, bg=PUTIH)
        kn.pack(side="left", anchor="n", padx=(0, 16), pady=12)
        pilih = lambda: int(t.selection()[0]) if t.selection() else None

        def ubah():
            pid = pilih()
            if pid is None:
                self.toast("Pilih produk dulu.", "info")
            else:
                self._dlg_produk(db.ambil_produk(pid), muat)

        def hapus():
            pid = pilih()
            if pid is not None:
                db.hapus_produk(pid)
                muat()
                self.toast("Produk dihapus.", "info")
        Btn(kn, "Tambah", lambda: self._dlg_produk(None, muat), "primer").pack(fill="x", pady=3)
        Btn(kn, "Ubah", ubah, "garis").pack(fill="x", pady=3)
        Btn(kn, "Hapus", hapus, "bahaya").pack(fill="x", pady=3)

    def _dlg_produk(self, d, muat):
        dlg = tk.Toplevel(self.root)
        dlg.title("Produk")
        dlg.transient(self.root)
        dlg.configure(bg=PUTIH)
        dlg.geometry("+%d+%d" % (self.root.winfo_rootx() + 300, self.root.winfo_rooty() + 120))
        d = d or {"judul": "", "penulis": "", "kategori": "Buku", "harga": 0, "diskon": 0, "stok": 0, "warna": "#0B5FA5", "seksi": "", "deskripsi": ""}
        V = {}
        for k, lab in (("judul", "Judul"), ("penulis", "Penulis/Merek"), ("harga", "Harga"), ("diskon", "Diskon (%)"), ("stok", "Stok"), ("warna", "Warna #RRGGBB"), ("deskripsi", "Deskripsi")):
            fr, e, v, g = self.isian(dlg, lab, str(d[k]))
            fr.pack(fill="x", padx=20)
            V[k] = v
        for k, lab, nilai in (("kategori", "Kategori", [x for x, _ in KATEGORI]), ("seksi", "Seksi beranda", ["", "terlaris", "baru", "brand", "sale"])):
            v = tk.StringVar(value=d[k])
            tk.Label(dlg, text=lab, bg=PUTIH, fg=REDUP, font=fn(9, True)).pack(anchor="w", padx=20)
            ttk.Combobox(dlg, textvariable=v, values=nilai, state="readonly").pack(fill="x", padx=20, pady=(2, 8))
            V[k] = v
        gl = tk.Label(dlg, text="", bg=PUTIH, fg=MERAH)
        gl.pack()

        def simpan():
            ok, pesan = db.simpan_produk({k: v.get() for k, v in V.items()}, d.get("id"))
            if ok:
                dlg.destroy()
                muat()
                self.toast(pesan)
            else:
                gl.config(text=pesan)
        Btn(dlg, "Simpan", simpan, "primer").pack(pady=12)

    def _adm_pesanan(self, f):
        isi = tk.Frame(f, bg=PUTIH)
        isi.pack(fill="x")
        t = self._tree(isi, [("no", "No. Pesanan"), ("tgl", "Tanggal"), ("pl", "Pelanggan"), ("tot", "Total"), ("st", "Status")], [130, 130, 200, 110, 150])

        def muat():
            t.delete(*t.get_children())
            for o in db.daftar_pesanan():
                t.insert("", "end", iid=o["no_pesanan"], values=(o["no_pesanan"], o["tanggal"], o["email"], rupiah(o["total"]), o["status"]))
        muat()
        kn = tk.Frame(isi, bg=PUTIH)
        kn.pack(side="left", anchor="n", padx=(0, 16), pady=12)
        v = tk.StringVar(value=db.STATUS[1])
        ttk.Combobox(kn, textvariable=v, values=db.SEMUA_STATUS, state="readonly", width=20).pack(pady=3)

        def ubah():
            if not t.selection():
                self.toast("Pilih pesanan dulu.", "info")
                return
            ok, pesan = db.ubah_status(t.selection()[0], v.get())
            self.toast(pesan, "ok" if ok else "err")
            muat()
        Btn(kn, "Ubah Status", ubah, "primer").pack(fill="x", pady=3)
        Btn(kn, "Lihat Detail", lambda: t.selection() and self.buka("pesanan", t.selection()[0]), "garis").pack(fill="x", pady=3)

    def _adm_user(self, f):
        t = self._tree(f, [("id", "ID"), ("nama", "Nama"), ("email", "Email"), ("role", "Peran"), ("dibuat", "Terdaftar")], [40, 200, 250, 80, 150])
        for u in db.daftar_user():
            t.insert("", "end", values=(u["id"], u["nama"], u["email"], u["role"], u["dibuat"]))

    # ---------------------------------------------------- info
    def hal_info(self, p, tab="tentang"):
        tk.Label(p, text={"tentang": "Toko Kami", "bantuan": "Pusat Bantuan", "kontak": "Hubungi Kami"}[tab], bg=BG, fg=TEKS, font=fn(18, True)).pack(anchor="w", pady=(20, 10))
        k = self.panel(p, fill="x")
        i = tk.Frame(k, bg=PUTIH)
        i.pack(fill="x", padx=24, pady=20)
        if tab == "tentang":
            tk.Label(i, text="BukuKita adalah toko buku online fiktif yang dibuat untuk kuis praktek pemrograman Python GUI. Seluruh produk, harga, dan akun hanyalah contoh.",
                     bg=PUTIH, fg=TEKS, font=fn(11), wraplength=900, justify="left").pack(anchor="w")
            s = db.statistik()
            r = tk.Frame(i, bg=PUTIH)
            r.pack(anchor="w", pady=14)
            for t, v in (("Produk", s["produk"]), ("Pengguna", s["pengguna"]), ("Pesanan", s["pesanan"])):
                c = tk.Frame(r, bg="#EAF3FB")
                c.pack(side="left", padx=(0, 10))
                tk.Label(c, text=str(v), bg="#EAF3FB", fg=PRIMER, font=fn(20, True), padx=24).pack()
                tk.Label(c, text=t, bg="#EAF3FB", fg=REDUP, padx=24, pady=(0)).pack()
        elif tab == "bantuan":
            for q, a in (("Bagaimana cara berbelanja?", "Pilih produk, masukkan ke keranjang, masuk ke akun, isi alamat, pilih pengiriman dan pembayaran."),
                         ("Kapan ongkir gratis?", "Ongkir Reguler gratis untuk belanja minimal Rp150.000."),
                         ("Voucher apa yang tersedia?", "BUKUBARU, HEMAT25, dan GRATISONGKIR."),
                         ("Bisakah membatalkan pesanan?", "Bisa, selama status masih Menunggu Pembayaran.")):
                self._faq(i, q, a)
        else:
            f, e, v, g = self.isian(i, "Pesan Anda")
            f.pack(fill="x")

            def kirim():
                if len(v.get().strip()) < 5:
                    self.tandai(e, g, "Tulis pesan minimal 5 karakter.")
                else:
                    v.set("")
                    self.tandai(e, g, "")
                    self.toast("Pesan terkirim. Terima kasih!")
            Btn(i, "Kirim", kirim, "primer").pack(anchor="w")

    def _faq(self, parent, q, a):
        f = tk.Frame(parent, bg=PUTIH, highlightthickness=1, highlightbackground=GARIS)
        f.pack(fill="x", pady=3)
        h = tk.Label(f, text="+  " + q, bg=PUTIH, fg=TEKS, font=fn(11, True), anchor="w", padx=14, pady=10, cursor="hand2")
        h.pack(fill="x")
        isi = tk.Label(f, text=a, bg="#F7F9FC", fg=REDUP, font=fn(10), anchor="w", justify="left", wraplength=850, padx=14, pady=10)
        buka = {"v": False}

        def toggle(_):
            buka["v"] = not buka["v"]
            h.config(text=("−  " if buka["v"] else "+  ") + q, fg=PRIMER if buka["v"] else TEKS)
            isi.pack(fill="x") if buka["v"] else isi.pack_forget()
        h.bind("<Button-1>", toggle)


def main():
    App().root.mainloop()


if __name__ == "__main__":
    main()
