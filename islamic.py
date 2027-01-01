import sys
import math
import sqlite3
from datetime import datetime, date

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QStackedWidget, QFrame, QProgressBar, QComboBox,
    QLineEdit, QTextEdit, QSpinBox, QMessageBox,
    QScrollArea
)


# =====================================================
# DEENLY DATABASE
# =====================================================

db = sqlite3.connect("deenly.db")

db.execute("""
CREATE TABLE IF NOT EXISTS prayers (
    day TEXT,
    prayer TEXT,
    done INTEGER,
    PRIMARY KEY(day, prayer)
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS tasbeeh (
    name TEXT PRIMARY KEY,
    count INTEGER DEFAULT 0
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT,
    content TEXT
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS settings (
    name TEXT PRIMARY KEY,
    value TEXT
)
""")

db.commit()

PRAYERS = [
    "Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"
]

DHIKR = [
    "SubhanAllah",
    "Alhamdulillah",
    "Allahu Akbar",
    "Astaghfirullah",
    "La ilaha illallah"
]


# =====================================================
# THEME
# =====================================================

BG = "#090F0D"
PANEL = "#111C18"
CARD = "#17251F"
GREEN = "#24D69A"
GOLD = "#D9B66D"
WHITE = "#F4F5F2"
MUTED = "#91A49A"
BORDER = "#263B31"

STYLE = f"""
QMainWindow {{
    background: {BG};
}}

QWidget {{
    color: {WHITE};
    font-family: Segoe UI;
    font-size: 13px;
}}

QFrame#sidebar {{
    background: {PANEL};
    border-right: 1px solid {BORDER};
}}

QFrame#card {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 16px;
}}

QLabel {{
    background: transparent;
}}

QPushButton {{
    background: {CARD};
    color: {WHITE};
    border: 1px solid {BORDER};
    border-radius: 10px;
    padding: 11px 15px;
    text-align: left;
}}

QPushButton:hover {{
    background: #20372C;
    border: 1px solid {GREEN};
}}

QPushButton#active {{
    background: #163B2C;
    color: {GREEN};
    border: 1px solid {GREEN};
    font-weight: bold;
}}

QPushButton#primary {{
    background: {GREEN};
    color: #06150F;
    border: none;
    border-radius: 12px;
    font-weight: bold;
    padding: 13px;
}}

QPushButton#primary:hover {{
    background: #65E8B7;
}}

QLineEdit, QTextEdit, QComboBox, QSpinBox {{
    background: #0D1712;
    border: 1px solid {BORDER};
    border-radius: 9px;
    padding: 10px;
    color: {WHITE};
    selection-background-color: {GREEN};
}}

QProgressBar {{
    background: #0B1510;
    border: none;
    border-radius: 7px;
    height: 13px;
    text-align: center;
    color: {WHITE};
}}

QProgressBar::chunk {{
    background: {GREEN};
    border-radius: 7px;
}}

QScrollArea {{
    border: none;
    background: transparent;
}}

QScrollBar:vertical {{
    background: {BG};
    width: 7px;
}}

QScrollBar::handle:vertical {{
    background: {BORDER};
    border-radius: 3px;
}}

QComboBox QAbstractItemView {{
    background: {PANEL};
    color: {WHITE};
    selection-background-color: #24543D;
}}
"""


# =====================================================
# MAIN APPLICATION
# =====================================================

class Deenly(QMainWindow):

    def _init_(self):
        super()._init_()

        self.setWindowTitle("Deenly | Your Islamic Companion")
        self.resize(1250, 780)
        self.setMinimumSize(950, 620)

        self.current_dhikr = DHIKR[0]
        self.tasbeeh_count = 0
        self.current_page = "Dashboard"

        self.pages = {}
        self.nav_buttons = {}

        self.setup_ui()
        self.load_tasbeeh()
        self.refresh_dashboard()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)

    # =================================================
    # GENERAL HELPERS
    # =================================================

    def card(self):
        c = QFrame()
        c.setObjectName("card")
        return c

    def label(self, text, size=13, color=WHITE, bold=False):
        l = QLabel(text)
        l.setStyleSheet(
            f"font-size:{size}px;"
            f"color:{color};"
            f"font-weight:{'bold' if bold else 'normal'};"
        )
        l.setWordWrap(True)
        return l

    def button(self, text, primary=False):
        b = QPushButton(text)
        if primary:
            b.setObjectName("primary")
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def setting(self, key, default=""):
        result = db.execute(
            "SELECT value FROM settings WHERE name=?",
            (key,)
        ).fetchone()

        return result[0] if result else default

    def save_setting(self, key, value):
        db.execute(
            "INSERT OR REPLACE INTO settings(name,value) VALUES (?,?)",
            (key, str(value))
        )
        db.commit()

    def page_shell(self, title, subtitle):
        page = QWidget()

        outer = QVBoxLayout(page)
        outer.setContentsMargins(30, 25, 30, 25)
        outer.setSpacing(17)

        outer.addWidget(self.label(title, 27, WHITE, True))
        outer.addWidget(self.label(subtitle, 12, MUTED))

        return page, outer

    def scroll_page(self, page):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(page)
        return scroll

    # =================================================
    # MAIN UI
    # =================================================

    def setup_ui(self):

        root = QWidget()
        self.setCentralWidget(root)

        main = QHBoxLayout(root)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        # SIDEBAR

        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(235)

        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(16, 22, 16, 20)
        side.setSpacing(9)

        logo = self.label("☪️  DEENLY", 23, GREEN, True)
        side.addWidget(logo)

        side.addWidget(
            self.label("YOUR ISLAMIC COMPANION", 9, MUTED, True)
        )

        side.addSpacing(22)

        self.navigation = [
            ("Dashboard", "⌂"),
            ("Prayer Tracker", "☪️"),
            ("Tasbeeh", "📿"),
            ("Quran", "📖"),
            ("Daily Duas", "🤲"),
            ("Qibla", "🧭"),
            ("Journal", "✎"),
            ("Settings", "⚙️")
        ]

        for name, symbol in self.navigation:
            btn = self.button(f"   {symbol}    {name}")
            btn.setMinimumHeight(43)

            btn.clicked.connect(
                lambda checked=False, n=name: self.navigate(n)
            )

            self.nav_buttons[name] = btn
            side.addWidget(btn)

        side.addStretch()

        side.addWidget(
            self.label("بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
                       14, GOLD, True)
        )

        side.addWidget(
            self.label("Build good habits. Stay connected.", 10, MUTED)
        )

        main.addWidget(self.sidebar)

        # CONTENT

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # TOP BAR

        top = QFrame()
        top.setStyleSheet(
            f"background:{BG};border-bottom:1px solid {BORDER};"
        )

        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(25, 13, 25, 13)

        self.top_title = self.label("Dashboard", 17, WHITE, True)
        self.clock = self.label("", 12, GOLD, True)

        top_layout.addWidget(self.top_title)
        top_layout.addStretch()
        top_layout.addWidget(self.clock)

        content_layout.addWidget(top)

        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack)

        main.addWidget(content, 1)

        # CREATE ALL PAGES

        self.pages["Dashboard"] = self.build_dashboard()
        self.pages["Prayer Tracker"] = self.build_prayers()
        self.pages["Tasbeeh"] = self.build_tasbeeh()
        self.pages["Quran"] = self.build_quran()
        self.pages["Daily Duas"] = self.build_duas()
        self.pages["Qibla"] = self.build_qibla()
        self.pages["Journal"] = self.build_journal()
        self.pages["Settings"] = self.build_settings()

        for name in self.navigation:
            self.stack.addWidget(
                self.pages[name[0]]
            )

        self.navigate("Dashboard")

    # =================================================
    # NAVIGATION
    # =================================================

    def navigate(self, name):
        names = [item[0] for item in self.navigation]
        index = names.index(name)

        self.stack.setCurrentIndex(index)
        self.current_page = name
        self.top_title.setText(name)

        for page_name, btn in self.nav_buttons.items():
            btn.setObjectName(
                "active" if page_name == name else ""
            )
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        if name == "Dashboard":
            self.refresh_dashboard()

        elif name == "Prayer Tracker":
            self.load_prayers()

        elif name == "Tasbeeh":
            self.load_tasbeeh()

        elif name == "Journal":
            self.load_journal()

    # =================================================
    # DASHBOARD
    # =================================================

    def build_dashboard(self):

        page, layout = self.page_shell(
            "Assalamu Alaikum 🌙",
            "Welcome to Deenly. Make every day meaningful."
        )

        self.date_label = self.label("", 12, GOLD, True)
        layout.addWidget(self.date_label)

        hero = self.card()
        h = QVBoxLayout(hero)
        h.setContentsMargins(25, 25, 25, 25)

        h.addWidget(self.label("YOUR DAILY DEEN", 10, GOLD, True))
        h.addWidget(
            self.label("Make space for what matters.", 25, WHITE, True)
        )
        h.addWidget(
            self.label(
                "Small consistent actions can build beautiful habits.",
                12, MUTED
            )
        )

        self.dashboard_clock = self.label("", 30, GREEN, True)
        h.addWidget(self.dashboard_clock)

        layout.addWidget(hero)

        grid = QGridLayout()
        grid.setSpacing(13)

        self.prayer_stat = self.label("0 / 5", 27, GREEN, True)
        self.tasbeeh_stat = self.label("0", 27, GOLD, True)
        self.journal_stat = self.label("0", 27, GREEN, True)

        items = [
            ("PRAYERS COMPLETED", self.prayer_stat),
            ("TOTAL TASBEEH", self.tasbeeh_stat),
            ("TODAY'S JOURNAL", self.journal_stat)
        ]

        for i, (heading, value) in enumerate(items):
            c = self.card()
            cl = QVBoxLayout(c)
            cl.setContentsMargins(17, 17, 17, 17)
            cl.addWidget(self.label(heading, 9, MUTED, True))
            cl.addWidget(value)
            grid.addWidget(c, 0, i)

        layout.addLayout(grid)

        c = self.card()
        cl = QVBoxLayout(c)
        cl.setContentsMargins(20, 17, 20, 17)

        cl.addWidget(
            self.label("Daily Salah Progress", 15, WHITE, True)
        )

        self.progress = QProgressBar()
        self.progress.setRange(0, 5)
        self.progress.setFormat("%v / 5 prayers")
        cl.addWidget(self.progress)

        layout.addWidget(c)

        reminder = self.card()
        rl = QVBoxLayout(reminder)
        rl.setContentsMargins(20, 18, 20, 18)

        rl.addWidget(self.label("DAILY REMINDER", 10, GOLD, True))
        rl.addWidget(
            self.label("فَإِنَّ مَعَ الْعُسْرِ يُسْرًا", 25, WHITE, True)
        )
        rl.addWidget(
            self.label(
                "Indeed, with hardship comes ease. (Quran 94:5)",
                11, MUTED
            )
        )

        layout.addWidget(reminder)
        layout.addStretch()

        return self.scroll_page(page)

    def refresh_dashboard(self):

        today = date.today().isoformat()

        if not hasattr(self, "prayer_stat"):
            return

        done = db.execute(
            "SELECT COUNT(*) FROM prayers WHERE day=? AND done=1",
            (today,)
        ).fetchone()[0]

        total = db.execute(
            "SELECT COALESCE(SUM(count),0) FROM tasbeeh"
        ).fetchone()[0]

        entries = db.execute(
            "SELECT COUNT(*) FROM journal WHERE day=?",
            (today,)
        ).fetchone()[0]

        self.prayer_stat.setText(f"{done} / 5")
        self.tasbeeh_stat.setText(str(total))
        self.journal_stat.setText(str(entries))
        self.progress.setValue(done)

        self.date_label.setText(
            datetime.now().strftime("%A, %d %B %Y")
        )

        self.update_clock()

    def update_clock(self):
        now = datetime.now().strftime("%I:%M:%S %p")

        self.clock.setText(now)

        if hasattr(self, "dashboard_clock"):
            self.dashboard_clock.setText(now)

    # =================================================
    # PRAYER TRACKER
    # =================================================

    def build_prayers(self):

        page, layout = self.page_shell(
            "Prayer Tracker 🕌",
            "Keep track of your five daily prayers."
        )

        self.prayer_rows = {}

        for prayer in PRAYERS:

            c = self.card()
            row = QHBoxLayout(c)
            row.setContentsMargins(18, 15, 18, 15)

            name = self.label(prayer, 17, WHITE, True)
            status = self.label("Not marked", 11, MUTED)
            btn = self.button("Mark as prayed")

            btn.clicked.connect(
                lambda checked=False, p=prayer: self.toggle_prayer(p)
            )

            row.addWidget(name)
            row.addStretch()
            row.addWidget(status)
            row.addWidget(btn)

            layout.addWidget(c)

            self.prayer_rows[prayer] = (status, btn)

        layout.addStretch()
        return self.scroll_page(page)

    def load_prayers(self):

        today = date.today().isoformat()

        for prayer, (status, btn) in self.prayer_rows.items():

            result = db.execute(
                "SELECT done FROM prayers WHERE day=? AND prayer=?",
                (today, prayer)
            ).fetchone()

            done = bool(result[0]) if result else False

            status.setText(
                "✓ Completed" if done else "Not marked"
            )

            status.setStyleSheet(
                f"color:{GREEN if done else MUTED};"
            )

            btn.setText("Undo" if done else "Mark as prayed")

        self.refresh_dashboard()

    def toggle_prayer(self, prayer):

        today = date.today().isoformat()

        result = db.execute(
            "SELECT done FROM prayers WHERE day=? AND prayer=?",
            (today, prayer)
        ).fetchone()

        value = 0 if result and result[0] else 1

        db.execute(
            "INSERT OR REPLACE INTO prayers VALUES (?,?,?)",
            (today, prayer, value)
        )

        db.commit()
        self.load_prayers()

    # =================================================
    # TASBEEH
    # =================================================

    def build_tasbeeh(self):

        page, layout = self.page_shell(
            "Digital Tasbeeh 📿",
            "Remember Allah. One tap at a time."
        )

        self.dhikr_combo = QComboBox()
        self.dhikr_combo.addItems(DHIKR)
        self.dhikr_combo.currentTextChanged.connect(
            self.change_dhikr
        )

        layout.addWidget(self.dhikr_combo)

        c = self.card()
        box = QVBoxLayout(c)
        box.setContentsMargins(25, 30, 25, 30)
        box.setAlignment(Qt.AlignmentFlag.AlignCenter)

        box.addWidget(
            self.label("YOUR DHIKR", 10, GOLD, True),
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        self.dhikr_title = self.label(
            self.current_dhikr, 22, WHITE, True
        )
        box.addWidget(
            self.dhikr_title,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        self.count_label = self.label("0", 65, GREEN, True)

        box.addWidget(
            self.count_label,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        self.target_spin = QSpinBox()
        self.target_spin.setRange(1, 10000)
        self.target_spin.setValue(33)
        self.target_spin.setPrefix("Target: ")
        self.target_spin.setMaximumWidth(160)

        box.addWidget(
            self.target_spin,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        tap = self.button("＋   TAP TO COUNT", True)
        tap.setMinimumHeight(60)
        tap.clicked.connect(self.increment_tasbeeh)
        box.addWidget(tap)

        reset = self.button("Reset Counter")
        reset.clicked.connect(self.reset_tasbeeh)
        box.addWidget(reset)

        layout.addWidget(c)
        layout.addStretch()

        return self.scroll_page(page)

    def change_dhikr(self, name):
        self.current_dhikr = name
        self.load_tasbeeh()

    def load_tasbeeh(self):

        result = db.execute(
            "SELECT count FROM tasbeeh WHERE name=?",
            (self.current_dhikr,)
        ).fetchone()

        self.tasbeeh_count = result[0] if result else 0

        if hasattr(self, "count_label"):
            self.count_label.setText(str(self.tasbeeh_count))
            self.dhikr_title.setText(self.current_dhikr)

    def increment_tasbeeh(self):

        self.tasbeeh_count += 1

        db.execute(
            "INSERT OR REPLACE INTO tasbeeh(name,count) VALUES (?,?)",
            (self.current_dhikr, self.tasbeeh_count)
        )

        db.commit()

        self.count_label.setText(str(self.tasbeeh_count))
        self.refresh_dashboard()

        if self.tasbeeh_count == self.target_spin.value():
            QMessageBox.information(
                self, "MashaAllah", "You reached your target!"
            )

    def reset_tasbeeh(self):

        answer = QMessageBox.question(
            self,
            "Reset",
            "Reset this Tasbeeh counter?"
        )

        if answer == QMessageBox.StandardButton.Yes:

            self.tasbeeh_count = 0

            db.execute(
                "INSERT OR REPLACE INTO tasbeeh(name,count) VALUES (?,0)",
                (self.current_dhikr,)
            )

            db.commit()
            self.count_label.setText("0")
            self.refresh_dashboard()

    # =================================================
    # QURAN READER
    # =================================================

    def build_quran(self):

        page, layout = self.page_shell(
            "Quran Reader 📖",
            "Read selected short Surahs in Arabic."
        )

        self.surah_combo = QComboBox()
        self.surah_combo.addItems([
            "Al-Fatiha",
            "Al-Ikhlas",
            "Al-Falaq",
            "An-Nas"
        ])

        self.surah_combo.currentTextChanged.connect(self.show_surah)
        layout.addWidget(self.surah_combo)

        c = self.card()
        cl = QVBoxLayout(c)
        cl.setContentsMargins(20, 20, 20, 20)

        self.surah_heading = self.label(
            "Al-Fatiha", 20, GOLD, True
        )
        cl.addWidget(self.surah_heading)

        self.quran_display = QTextEdit()
        self.quran_display.setReadOnly(True)
        self.quran_display.setMinimumHeight(350)

        self.quran_display.setStyleSheet(
            f"font-size:25px;color:{GOLD};"
            "padding:15px;line-height:2;"
        )

        cl.addWidget(self.quran_display)

        layout.addWidget(c)
        layout.addStretch()

        self.show_surah("Al-Fatiha")

        return self.scroll_page(page)

    def show_surah(self, name):

        verses = {
            "Al-Fatiha": """بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ

الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ

الرَّحْمَٰنِ الرَّحِيمِ

مَالِكِ يَوْمِ الدِّينِ

إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ

اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ

صِرَاطَ الَّذِينَ أَنْعَمْتَ عَلَيْهِمْ
غَيْرِ الْمَغْضُوبِ عَلَيْهِمْ وَلَا الضَّالِّينَ""",

            "Al-Ikhlas": """قُلْ هُوَ اللَّهُ أَحَدٌ

اللَّهُ الصَّمَدُ

لَمْ يَلِدْ وَلَمْ يُولَدْ

وَلَمْ يَكُن لَّهُ كُفُوًا أَحَدٌ""",

            "Al-Falaq": """قُلْ أَعُوذُ بِرَبِّ الْفَلَقِ

مِن شَرِّ مَا خَلَقَ

وَمِن شَرِّ غَاسِقٍ إِذَا وَقَبَ

وَمِن شَرِّ النَّفَّاثَاتِ فِي الْعُقَدِ

وَمِن شَرِّ حَاسِدٍ إِذَا حَسَدَ""",

            "An-Nas": """قُلْ أَعُوذُ بِرَبِّ النَّاسِ

مَلِكِ النَّاسِ

إِلَٰهِ النَّاسِ

مِن شَرِّ الْوَسْوَاسِ الْخَنَّاسِ

الَّذِي يُوَسْوِسُ فِي صُدُورِ النَّاسِ

مِنَ الْجِنَّةِ وَالنَّاسِ"""
        }

        self.surah_heading.setText(name)
        self.quran_display.setPlainText(verses[name])

    # =================================================
    # DAILY DUAS
    # =================================================

    def build_duas(self):

        page, layout = self.page_shell(
            "Daily Duas 🤲",
            "Useful everyday supplications."
        )

        duas = [
            (
                "For knowledge",
                "رَبِّ زِدْنِي عِلْمًا",
                "My Lord, increase me in knowledge."
            ),
            (
                "Before sleeping",
                "بِاسْمِكَ اللَّهُمَّ أَمُوتُ وَأَحْيَا",
                "In Your name, O Allah, I die and I live."
            ),
            (
                "Seeking forgiveness",
                "أَسْتَغْفِرُ اللَّهَ",
                "I seek forgiveness from Allah."
            ),
            (
                "When waking up",
                "الْحَمْدُ لِلَّهِ الَّذِي أَحْيَانَا "
                "بَعْدَ مَا أَمَاتَنَا",
                "Praise belongs to Allah who gave us life "
                "after causing us to die."
            )
        ]

        for title, arabic, meaning in duas:

            c = self.card()
            cl = QVBoxLayout(c)
            cl.setContentsMargins(18, 17, 18, 17)

            cl.addWidget(self.label(title, 15, GOLD, True))
            cl.addWidget(self.label(arabic, 23, WHITE, True))
            cl.addWidget(self.label(meaning, 12, MUTED))

            layout.addWidget(c)

        layout.addStretch()
        return self.scroll_page(page)

    # =================================================
    # QIBLA CALCULATOR
    # =================================================

    def build_qibla(self):

        page, layout = self.page_shell(
            "Qibla Finder 🧭",
            "Calculate the direction toward the Kaaba."
        )

        layout.addWidget(
            self.label("Latitude", 12, GOLD, True)
        )

        self.latitude_input = QLineEdit(
            self.setting("latitude", "31.6130")
        )

        layout.addWidget(self.latitude_input)

        layout.addWidget(
            self.label("Longitude", 12, GOLD, True)
        )

        self.longitude_input = QLineEdit(
            self.setting("longitude", "65.7100")
        )

        layout.addWidget(self.longitude_input)

        calculate = self.button("Calculate Qibla", True)
        calculate.clicked.connect(self.calculate_qibla)
        layout.addWidget(calculate)

        self.qibla_result = self.label(
            "🕋\nEnter coordinates to calculate.",
            24, GOLD, True
        )

        self.qibla_result.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(self.qibla_result)

        layout.addWidget(self.label(
            "The result is a bearing clockwise from true north. "
            "Use a properly calibrated compass to physically "
            "orient your phone. This is not a live compass.",
            11, MUTED
        ))

        layout.addStretch()

        return self.scroll_page(page)

    def calculate_qibla(self):

        try:

            lat_deg = float(self.latitude_input.text())
            lon_deg = float(self.longitude_input.text())

            if not (
                -90 <= lat_deg <= 90
                and -180 <= lon_deg <= 180
            ):
                raise ValueError

            lat = math.radians(lat_deg)
            lon = math.radians(lon_deg)

            kaaba_lat = math.radians(21.4225)
            kaaba_lon = math.radians(39.8262)

            delta = kaaba_lon - lon

            x = math.sin(delta)

            y = (
                math.cos(lat) * math.tan(kaaba_lat)
                - math.sin(lat) * math.cos(delta)
            )

            bearing = (
                math.degrees(math.atan2(x, y)) + 360
            ) % 360

            directions = [
                "North", "North-East", "East", "South-East",
                "South", "South-West", "West", "North-West"
            ]

            direction = directions[
                round(bearing / 45) % 8
            ]

            self.qibla_result.setText(
                f"🕋\n{bearing:.1f}°\n{direction}"
            )

            self.save_setting("latitude", lat_deg)
            self.save_setting("longitude", lon_deg)

        except ValueError:

            QMessageBox.warning(
                self,
                "Invalid coordinates",
                "Please enter valid latitude and longitude."
            )

    # =================================================
    # ISLAMIC JOURNAL
    # =================================================

    def build_journal(self):

        page, layout = self.page_shell(
            "Islamic Journal ✎",
            "Write your thoughts, reflections and gratitude."
        )

        self.journal_input = QTextEdit()

        self.journal_input.setPlaceholderText(
            "Today I am grateful for...\n\n"
            "What I learned today...\n\n"
            "My goals for tomorrow..."
        )

        self.journal_input.setMinimumHeight(200)

        layout.addWidget(self.journal_input)

        save = self.button("Save journal entry", True)
        save.clicked.connect(self.save_journal)

        layout.addWidget(save)

        layout.addWidget(
            self.label("Recent entries", 16, GOLD, True)
        )

        self.journal_history = QTextEdit()
        self.journal_history.setReadOnly(True)
        self.journal_history.setMaximumHeight(210)

        layout.addWidget(self.journal_history)

        self.load_journal()

        layout.addStretch()

        return self.scroll_page(page)

    def save_journal(self):

        content = self.journal_input.toPlainText().strip()

        if not content:

            QMessageBox.warning(
                self, "Empty", "Write something first."
            )
            return

        db.execute(
            "INSERT INTO journal(day,content) VALUES (?,?)",
            (date.today().isoformat(), content)
        )

        db.commit()

        self.journal_input.clear()
        self.load_journal()
        self.refresh_dashboard()

        QMessageBox.information(
            self, "Saved", "Journal entry saved successfully."
        )

    def load_journal(self):

        records = db.execute(
            "SELECT day,content FROM journal "
            "ORDER BY id DESC LIMIT 10"
        ).fetchall()

        if not records:
            self.journal_history.setPlainText(
                "Your journal is empty. Start writing today!"
            )
            return

        output = []

        for day, content in records:
            output.append(
                f"{day}\n{content}\n"
                "────────────────────────"
            )

        self.journal_history.setPlainText("\n\n".join(output))

    # =================================================
    # SETTINGS
    # =================================================

    def build_settings(self):

        page, layout = self.page_shell(
            "Settings ⚙️",
            "Personalize your Deenly application."
        )

        layout.addWidget(
            self.label("Your name", 12, GOLD, True)
        )

        self.name_input = QLineEdit(
            self.setting("username", "Muslim")
        )

        layout.addWidget(self.name_input)

        layout.addWidget(
            self.label("Your city", 12, GOLD, True)
        )

        self.city_input = QLineEdit(
            self.setting("city", "Kandahar")
        )

        layout.addWidget(self.city_input)

        layout.addWidget(
            self.label("Prayer calculation preference", 12, GOLD, True)
        )

        self.method_combo = QComboBox()

        self.method_combo.addItems([
            "Karachi",
            "Muslim World League",
            "ISNA",
            "Egyptian",
            "Umm Al-Qura"
        ])

        self.method_combo.setCurrentText(
            self.setting("method", "Karachi")
        )

        layout.addWidget(self.method_combo)

        save = self.button("Save Settings", True)
        save.clicked.connect(self.save_settings)

        layout.addWidget(save)

        layout.addWidget(self.label(
            "Deenly stores your personal settings and activity "
            "in a local SQLite database on this computer.",
            11, MUTED
        ))

        layout.addStretch()

        return self.scroll_page(page)

    def save_settings(self):

        self.save_setting(
            "username",
            self.name_input.text().strip() or "Muslim"
        )

        self.save_setting(
            "city",
            self.city_input.text().strip()
        )

        self.save_setting(
            "method",
            self.method_combo.currentText()
        )

        QMessageBox.information(
            self,
            "Saved",
            "Your settings have been saved successfully."
        )

    # =================================================
    # CLOSE APPLICATION
    # =================================================

    def closeEvent(self, event):

        db.commit()
        db.close()

        event.accept()


# =====================================================
# START DEENLY
# =====================================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)

    window = Deenly()

    window.show()

    sys.exit(app.exec())