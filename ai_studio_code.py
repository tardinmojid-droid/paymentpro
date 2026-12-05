# PAYMENT PRO - Versi Android & Desktop (Kivy + SQLite)
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

# Mencegah keyboard HP menutupi kolom input
Window.softinput_mode = "below_target"

DB_NAME = "pembayaran.db"

NAVY = (0.05, 0.12, 0.25, 1)
BLUE = (0.10, 0.32, 0.62, 1)
PALE = (0.94, 0.96, 0.99, 1)
WHITE = (1, 1, 1, 1)
TEXT = (0.10, 0.14, 0.22, 1)
GREEN = (0.10, 0.48, 0.30, 1)
RED = (0.70, 0.16, 0.16, 1)


@contextmanager
def db_session(db_path):
    conn = sqlite3.connect(db_path)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db(db_path):
    with db_session(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transaksi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kode_transaksi TEXT UNIQUE NOT NULL,
                nama_pelanggan TEXT NOT NULL,
                keterangan TEXT NOT NULL,
                nominal REAL NOT NULL,
                metode_pembayaran TEXT NOT NULL,
                tanggal TEXT NOT NULL
            )
        """)


def rupiah(value):
    return "Rp {:,.0f}".format(value).replace(",", ".")


def buat_kode():
    return "TRX-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f")


def make_label(text, size=15, color=TEXT, bold=False, height=30):
    w = Label(
        text=text,
        font_size=sp(size),
        color=color,
        bold=bold,
        halign="left",
        valign="middle",
        size_hint_y=None,
        height=dp(height),
    )
    w.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
    return w


def styled_button(text, callback, color=BLUE, height=48):
    b = Button(
        text=text,
        size_hint_y=None,
        height=dp(height),
        background_normal="",
        background_color=color,
        color=WHITE,
        bold=True,
        font_size=sp(15),
    )
    b.bind(on_release=callback)
    return b


class PaymentApp(App):
    def build(self):
        self.title = "PAYMENT PRO"
        os.makedirs(self.user_data_dir, exist_ok=True)
        self.db_path = os.path.join(self.user_data_dir, DB_NAME)
        init_db(self.db_path)

        self.sm = ScreenManager()
        self.sm.add_widget(self.dashboard_screen())
        self.sm.add_widget(self.form_screen())
        self.sm.add_widget(self.history_screen())
        return self.sm

    def base_screen(self, name):
        screen = Screen(name=name)
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        with root.canvas.before:
            Color(*PALE)
            rect = Rectangle(pos=root.pos, size=root.size)
        root.bind(
            pos=lambda inst, val, r=rect: setattr(r, "pos", val),
            size=lambda inst, val, r=rect: setattr(r, "size", val),
        )
        screen.add_widget(root)
        return screen, root

    def header(self, title):
        box = BoxLayout(size_hint_y=None, height=dp(56), padding=[dp(14), 0])
        with box.canvas.before:
            Color(*NAVY)
            rect = Rectangle(pos=box.pos, size=box.size)
        box.bind(
            pos=lambda inst, val, r=rect: setattr(r, "pos", val),
            size=lambda inst, val, r=rect: setattr(r, "size", val),
        )
        box.add_widget(Label(text=title, color=WHITE, bold=True, font_size=sp(20)))
        return box

    def dashboard_screen(self):
        screen, root = self.base_screen("dashboard")
        root.add_widget(self.header("PAYMENT PRO"))
        root.add_widget(make_label("Sistem Kasir & Pembayaran", 14, BLUE, True, 26))

        self.total_label = make_label("Rp 0", 28, NAVY, True, 46)
        self.count_label = make_label("0 transaksi", 13, TEXT, False, 24)

        card = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(5),
            size_hint_y=None,
            height=dp(140),
        )
        with card.canvas.before:
            Color(*WHITE)
            rect = RoundedRectangle(pos=card.pos, size=card.size, radius=[dp(14)])
        card.bind(
            pos=lambda inst, val, r=rect: setattr(r, "pos", val),
            size=lambda inst, val, r=rect: setattr(r, "size", val),
        )
        card.add_widget(make_label("TOTAL PEMASUKAN TERCATAT", 12, BLUE, True, 22))
        card.add_widget(self.total_label)
        card.add_widget(self.count_label)
        root.add_widget(card)

        root.add_widget(styled_button("+  TRANSAKSI BARU", self.open_form, GREEN, 54))
        root.add_widget(styled_button("RIWAYAT TRANSAKSI", self.open_history, BLUE, 54))
        root.add_widget(styled_button("PERBARUI DASHBOARD", self.refresh_dashboard, NAVY, 48))
        root.add_widget(
            Label(
                text="Data tersimpan lokal di perangkat ini.",
                color=TEXT,
                font_size=sp(12),
            )
        )

        self.refresh_dashboard()
        return screen

    def form_screen(self):
        screen, root = self.base_screen("form")
        root.add_widget(self.header("TRANSAKSI BARU"))

        self.nama_input = TextInput(
            hint_text="Nama pelanggan",
            multiline=False,
            write_tab=False,
            size_hint_y=None,
            height=dp(48),
            padding=dp(12),
        )
        self.item_input = TextInput(
            hint_text="Keterangan / item",
            multiline=False,
            write_tab=False,
            size_hint_y=None,
            height=dp(48),
            padding=dp(12),
        )
        self.nominal_input = TextInput(
            hint_text="Nominal (angka, contoh 25000)",
            multiline=False,
            write_tab=False,
            input_filter="int",
            size_hint_y=None,
            height=dp(48),
            padding=dp(12),
        )
        self.metode_input = Spinner(
            text="Tunai",
            values=("Tunai", "QRIS", "Transfer Bank", "E-Wallet"),
            size_hint_y=None,
            height=dp(48),
        )

        scroll = ScrollView()
        form_box = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
        )
        form_box.bind(minimum_height=form_box.setter("height"))

        for title, widget in [
            ("Nama pelanggan", self.nama_input),
            ("Keterangan / item", self.item_input),
            ("Nominal pembayaran (Rp)", self.nominal_input),
            ("Metode pembayaran", self.metode_input),
        ]:
            form_box.add_widget(make_label(title, 13, BLUE, True, 24))
            form_box.add_widget(widget)

        form_box.add_widget(BoxLayout(size_hint_y=None, height=dp(6)))
        form_box.add_widget(styled_button("SIMPAN TRANSAKSI", self.save_transaction, GREEN, 52))
        form_box.add_widget(styled_button("KEMBALI", self.go_dashboard, NAVY, 48))

        scroll.add_widget(form_box)
        root.add_widget(scroll)
        return screen

    def history_screen(self):
        screen, root = self.base_screen("history")
        root.add_widget(self.header("RIWAYAT TRANSAKSI"))
        self.history_summary = make_label("", 13, BLUE, True, 26)
        root.add_widget(self.history_summary)

        self.history_list = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        self.history_list.bind(minimum_height=self.history_list.setter("height"))

        scroll = ScrollView()
        scroll.add_widget(self.history_list)
        root.add_widget(scroll)
        root.add_widget(styled_button("KEMBALI KE DASHBOARD", self.go_dashboard, NAVY, 48))
        return screen

    def popup(self, title, message):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        msg_label = Label(
            text=message,
            color=WHITE,
            font_size=sp(14),
            halign="center",
            valign="middle",
        )
        msg_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        content.add_widget(msg_label)

        close = styled_button("TUTUP", lambda *_: None, BLUE, 44)
        content.add_widget(close)

        pop = Popup(
            title=title,
            content=content,
            size_hint=(0.88, None),
            height=dp(220),
        )
        close.bind(on_release=pop.dismiss)
        pop.open()

    def save_transaction(self, *_):
        nama = self.nama_input.text.strip()
        item = self.item_input.text.strip()
        raw = self.nominal_input.text.strip()

        if not nama or not item or not raw:
            self.popup("Data belum lengkap", "Nama, keterangan, dan nominal wajib diisi.")
            return

        try:
            nominal = float(raw)
            if nominal <= 0:
                raise ValueError()
        except ValueError:
            self.popup("Nominal tidak valid", "Masukkan nominal lebih besar dari nol.")
            return

        kode = buat_kode()
        tanggal = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with db_session(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO transaksi
                    (kode_transaksi, nama_pelanggan, keterangan, nominal, metode_pembayaran, tanggal)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (kode, nama, item, nominal, self.metode_input.text, tanggal),
                )
            self.nama_input.text = ""
            self.item_input.text = ""
            self.nominal_input.text = ""
            self.popup(
                "Berhasil",
                f"Transaksi tersimpan.\nKode: {kode}\nNominal: {rupiah(nominal)}",
            )
            self.refresh_dashboard()
        except sqlite3.Error as exc:
            self.popup("Gagal menyimpan", str(exc))

    def refresh_dashboard(self, *_):
        with db_session(self.db_path) as conn:
            total, jumlah = conn.execute(
                "SELECT COALESCE(SUM(nominal), 0), COUNT(*) FROM transaksi"
            ).fetchone()
        self.total_label.text = rupiah(total)
        self.count_label.text = f"{jumlah} transaksi"

    def open_form(self, *_):
        self.sm.current = "form"

    def open_history(self, *_):
        self.load_history()
        self.sm.current = "history"

    def load_history(self):
        self.history_list.clear_widgets()
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT kode_transaksi, nama_pelanggan, keterangan, nominal,
                       metode_pembayaran, tanggal
                FROM transaksi ORDER BY id DESC
                """
            ).fetchall()
            total = conn.execute("SELECT COALESCE(SUM(nominal), 0) FROM transaksi").fetchone()[0]

        self.history_summary.text = f"{len(rows)} transaksi  •  Total {rupiah(total)}"
        if not rows:
            self.history_list.add_widget(make_label("Belum ada transaksi.", 14, TEXT, False, 34))
            return

        for kode, nama, item, nominal, metode, tanggal in rows:
            card = BoxLayout(
                orientation="vertical",
                padding=dp(12),
                spacing=dp(4),
                size_hint_y=None,
                height=dp(108),
            )
            with card.canvas.before:
                Color(*WHITE)
                rect = RoundedRectangle(pos=card.pos, size=card.size, radius=[dp(10)])
            card.bind(
                pos=lambda inst, val, r=rect: setattr(r, "pos", val),
                size=lambda inst, val, r=rect: setattr(r, "size", val),
            )
            card.add_widget(make_label(f"{nama}  •  {rupiah(nominal)}", 15, NAVY, True, 28))
            card.add_widget(make_label(f"{item} | {metode}", 12, TEXT, False, 24))
            card.add_widget(make_label(f"{kode} | {tanggal}", 10, BLUE, False, 22))
            self.history_list.add_widget(card)

    def go_dashboard(self, *_):
        self.refresh_dashboard()
        self.sm.current = "dashboard"


if __name__ == "__main__":
    PaymentApp().run()