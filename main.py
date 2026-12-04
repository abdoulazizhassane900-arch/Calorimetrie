# -*- coding: utf-8 -*-
"""
Calorimétrie - Échanges thermiques et équilibre (version Kivy)
Application du Professeur Abdoul Aziz Hassane
Version améliorée : ergonomie guidée (Eau / Autre, Liquide / Solide),
valeurs pré-remplies modifiables, valeur en eau μ, θi, θf et Q final.
"""

import math
import os
import webbrowser

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle, Triangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex as hexc

# ───────────────────────── Constantes usuelles ───────────────
C_EAU_J_KG = 4180.0
C_GLACE_J_KG = 2100.0
C_VAPEUR_J_KG = 2010.0
LF_EAU_J_KG = 334000.0
LV_EAU_J_KG = 2257000.0
RHO_EAU_KG_L = 1.0  # 1 kg/L = 1 g/mL = 1000 kg/m^3

# ───────────────────────── Thème & Police ─────────────────────
BG = hexc("#0f172a")
CARD = hexc("#1e293b")
CARD_HOVER = hexc("#334155")
ACCENT = hexc("#6366f1")
ACCENT_HOVER = hexc("#818cf8")
TEXT = hexc("#f1f5f9")
MUTED = hexc("#94a3b8")
OK = hexc("#22c55e")
WARN = hexc("#f59e0b")
ERR = hexc("#f87171")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "logo.png")

# --- GESTION DE LA POLICE CAMBRIA ---
FONT_NAME = "Cambria"
FONT_PATH = os.path.join(BASE_DIR, "cambria.ttf")
if os.path.exists(FONT_PATH):
    LabelBase.register(name="Cambria", fn_regular=FONT_PATH)
else:
    # Si la police n'est pas trouvée, on utilise la police par défaut pour éviter un crash
    FONT_NAME = "Roboto"
# -------------------------------------

UNIT_OPTIONS = {
    "mass": [("g", 0.001), ("kg", 1.0), ("mg", 1e-6), ("t", 1000.0)],
    "vol_eau": [("mL", 0.001), ("cm³", 0.001), ("L", 1.0), ("m³", 1000.0)],
    "c_mass": [("J/(kg·K)", 1.0), ("J/(g·K)", 1000.0), ("kJ/(kg·K)", 1000.0)],
    "C_cal": [
        ("J/K", 1.0),
        ("kJ/K", 1000.0),
        ("g d'eau (μ)", C_EAU_J_KG * 0.001),
        ("kg d'eau (μ)", C_EAU_J_KG),
    ],
    "mu_water": [("g d'eau", 0.001), ("kg d'eau", 1.0)],
    "L_heat": [("J/kg", 1.0), ("kJ/kg", 1000.0), ("J/g", 1000.0), ("kJ/g", 1e6)],
    "energy": [("J", 1.0), ("kJ", 1000.0), ("MJ", 1e6)],
}

STATE_LABELS = {
    "eau": "Eau liquide",
    "glace": "Glace (eau solide)",
    "vapeur": "Vapeur d'eau",
    "solide": "Autre solide",
    "liquide": "Autre liquide",
}


def parse_num(text):
    x = float(text.strip().replace(",", ".").replace(" ", ""))
    if not math.isfinite(x):
        raise ValueError("nombre invalide")
    return x


def format_val(val):
    if val is None or not math.isfinite(val):
        return "Inconnu"
    if abs(val) < 1e-12:
        return "0"
    a = abs(val)
    if a >= 1e5 or a < 1e-3:
        mant, exp = f"{val:.3e}".split("e")
        mant = mant.rstrip("0").rstrip(".")
        exp = int(exp)
        if exp == 0:
            return mant
        return f"{mant} × 10[sup]{exp}[/sup]"
    if a < 1:
        return f"{val:.4f}".rstrip("0").rstrip(".")
    return f"{val:.2f}".rstrip("0").rstrip(".")


def format_temp(theta):
    if theta is None or not math.isfinite(theta):
        return "Inconnu"
    t_c = 0.0 if abs(theta) < 1e-9 else theta
    t_k = t_c + 273.15
    return f"{format_val(t_c)} °C ({format_val(t_k)} K)"


def paint(w, bg, border=None, radius=None):
    radius = radius or dp(14)
    with w.canvas.before:
        col = Color(*bg)
        rect = RoundedRectangle(pos=w.pos, size=w.size, radius=[radius])
        if border:
            Color(*border)
            ln = Line(rounded_rectangle=(w.x, w.y, w.width, w.height, radius),
                      width=dp(1.5))

    def upd(*_):
        rect.pos, rect.size = w.pos, w.size
        if border:
            ln.rounded_rectangle = (w.x, w.y, w.width, w.height, radius)

    w.bind(pos=upd, size=upd)
    return col


class RoundButton(ButtonBehavior, Label):
    def __init__(self, text, on_tap, bg=CARD, align="center",
                 font_size=15, height=48, **kw):
        super().__init__(text=text, color=TEXT, bold=True, markup=True,
                         font_size=sp(font_size), size_hint_y=None,
                         height=dp(height), halign=align, valign="middle",
                         font_name=FONT_NAME, padding=(dp(14), 0), **kw)
        self._bg = bg
        self._col = paint(self, bg)
        self.bind(size=lambda i, s: setattr(i, "text_size", s))
        self.bind(state=self._on_state)
        self.bind(on_release=lambda *_: on_tap())

    def set_bg(self, bg):
        self._bg = bg
        self._col.rgba = bg

    def _on_state(self, *_):
        if self.state == "down":
            self._col.rgba = CARD_HOVER if self._bg == CARD else ACCENT_HOVER
        else:
            self._col.rgba = self._bg


def lbl(text, size=14, color=TEXT, bold=False, halign="left", markup=False, **kw):
    l = Label(text=text, font_size=sp(size), color=color, bold=bold,
              halign=halign, valign="middle", markup=markup,
              size_hint_y=None, font_name=FONT_NAME, **kw)
    l.bind(width=lambda i, w: setattr(i, "text_size", (w, None)))
    l.bind(texture_size=lambda i, s: setattr(i, "height", max(s[1], dp(20))))
    return l


def entry(hint="", bg=CARD, fs=16, h=44, default=""):
    return TextInput(
        text=default, multiline=False, hint_text=hint, font_size=sp(fs),
        font_name=FONT_NAME,
        size_hint_y=None, height=dp(h),
        background_normal="", background_active="", background_disabled_normal="",
        background_color=bg, foreground_color=TEXT, hint_text_color=MUTED,
        disabled_foreground_color=MUTED,
        cursor_color=ACCENT_HOVER, padding=[dp(10), dp(10)],
    )


def scroll_list():
    sv = ScrollView(do_scroll_x=False, bar_width=dp(3))
    box = BoxLayout(orientation="vertical", size_hint_y=None,
                    spacing=dp(10), padding=[dp(14), dp(8), dp(14), dp(52)])
    box.bind(minimum_height=box.setter("height"))
    sv.add_widget(box)
    return sv, box


class Card(BoxLayout):
    def __init__(self, bg=CARD, border=None, orientation="vertical", **kw):
        super().__init__(orientation=orientation, size_hint_y=None,
                         padding=[dp(12), dp(10)], spacing=dp(8), **kw)
        self.bind(minimum_height=self.setter("height"))
        paint(self, bg, border, dp(12))


class KVRow(GridLayout):
    def __init__(self, left_txt, right_txt, bg=CARD, border=None, big=False, **kw):
        super().__init__(cols=2, size_hint_y=None,
                         padding=[dp(12), dp(8)], spacing=dp(8), **kw)
        self.bind(minimum_height=self.setter("height"))
        paint(self, bg, border, dp(10))
        self.add_widget(lbl(left_txt, 15 if big else 13,
                            TEXT if big else MUTED, bold=big,
                            markup=True, size_hint_x=0.48))
        self.add_widget(lbl(right_txt, 16 if big else 13,
                            ACCENT_HOVER if big else TEXT, bold=True,
                            halign="right", markup=True, size_hint_x=0.52))


class UnitOption(SpinnerOption):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = CARD_HOVER
        self.color = TEXT
        self.font_size = sp(14)
        self.font_name = FONT_NAME
        self.size_hint_y = None
        self.height = dp(42)


class UnitSpinner(Spinner):
    def __init__(self, names, width_dp=90, default_text=None, height=44, **kw):
        init_txt = default_text if default_text in names else names[0]
        # On force size_hint à None et on rend le fond totalement transparent
        super().__init__(text=init_txt, values=tuple(names),
                         size_hint=(None, None), width=dp(width_dp), height=dp(height),
                         background_normal="", background_down="",
                         background_disabled_normal="",
                         background_color=(0, 0, 0, 0),
                         color=MUTED, bold=False,
                         font_name=FONT_NAME, font_size=sp(14),
                         option_cls=UnitOption, **kw)

        # Flèche du menu déroulant
        with self.canvas.after:
            Color(*MUTED)
            self._tri = Triangle(points=[0, 0, 0, 0, 0, 0])
        self.bind(pos=self._arrow, size=self._arrow)

    def _arrow(self, *_):
        cx = self.right - dp(12)
        cy = self.center_y
        s = dp(4)
        self._tri.points = [cx - s, cy + s * 0.6, cx + s, cy + s * 0.6,
                            cx, cy - s * 0.6]


class SegmentedChoice(BoxLayout):
    def __init__(self, options, initial=None, on_change=None, height=40, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None,
                         height=dp(height), spacing=dp(6), **kw)
        self.options = options
        self.value = initial if initial is not None else options[0][0]
        self.on_change = on_change
        self._btns = {}
        for code, text in options:
            b = RoundButton(text, lambda c=code: self.select(c),
                            bg=ACCENT if code == self.value else BG,
                            font_size=13, height=height)
            self._btns[code] = b
            self.add_widget(b)

    def set_options(self, options, value=None):
        self.clear_widgets()
        self.options = options
        self._btns = {}
        self.value = value if value is not None else options[0][0]
        for code, text in options:
            b = RoundButton(text, lambda c=code: self.select(c),
                            bg=ACCENT if code == self.value else BG,
                            font_size=13, height=int(self.height / dp(1)))
            self._btns[code] = b
            self.add_widget(b)

    def select(self, code, notify=True):
        if code not in self._btns:
            return
        self.value = code
        for c, b in self._btns.items():
            b.set_bg(ACCENT if c == code else BG)
        if notify and self.on_change:
            self.on_change(code)


class ValUnitRow(BoxLayout):
    """Ligne de saisie unifiée : champ texte + séparateur + unité"""
    def __init__(self, label_txt, kind=None, fixed_unit="", default="",
                 hint="valeur", spin_w=95, **kw):
        super().__init__(orientation="vertical", size_hint_y=None,
                         spacing=dp(4), **kw)
        self.bind(minimum_height=self.setter("height"))
        self.kind = kind
        self.fixed_unit = fixed_unit
        self.spin = None

        self.title_lbl = lbl(label_txt, 13, MUTED, markup=True)
        self.add_widget(self.title_lbl)

        # Conteneur visuel unifié pour l'input et l'unité
        self.line = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(0))
        paint(self.line, BG, border=CARD_HOVER, radius=dp(8))

        self.inp = entry(hint, bg=(0, 0, 0, 0), fs=16, h=44, default=default)
        self.inp.size_hint_x = 1  # Prend tout l'espace restant
        self.line.add_widget(self.inp)

        if kind in UNIT_OPTIONS:
            names = [n for n, _ in UNIT_OPTIONS[kind]]
            self.spin = UnitSpinner(names, width_dp=spin_w, height=dp(44))
            self.line.add_widget(self.spin)

            # Ligne de séparation fine
            with self.line.canvas.after:
                Color(*CARD_HOVER)
                self.sep = Line(points=[], width=1)

            def update_sep(*_):
                if self.spin:
                    self.sep.points = [self.spin.x, self.line.y + dp(8), self.spin.x, self.line.top - dp(8)]

            self.line.bind(pos=update_sep, size=update_sep)
            self.spin.bind(pos=update_sep)

        elif fixed_unit:
            u_lbl = lbl(fixed_unit, 14, MUTED, halign="right",
                        markup=True, size_hint_x=None, width=dp(60))
            self.line.add_widget(u_lbl)

            with self.line.canvas.after:
                Color(*CARD_HOVER)
                self.sep = Line(points=[], width=1)

            def update_sep_f(*_):
                self.sep.points = [u_lbl.x, self.line.y + dp(8), u_lbl.x, self.line.top - dp(8)]

            self.line.bind(pos=update_sep_f, size=update_sep_f)
            u_lbl.bind(pos=update_sep_f)

        self.add_widget(self.line)

    def is_empty(self):
        return not self.inp.text.strip()

    def get_si(self, allow_negative=False, strict_positive=False):
        raw = self.inp.text.strip()
        if not raw:
            return None
        val = parse_num(raw)
        if self.spin:
            mult = dict(UNIT_OPTIONS[self.kind])[self.spin.text]
            val *= mult
        if strict_positive and val <= 0:
            raise ValueError("doit être strictement positive")
        if not allow_negative and val < 0:
            raise ValueError("ne peut pas être négative")
        return val


class BodyCard(Card):
    def __init__(self, index, on_remove, preset=None, **kw):
        super().__init__(bg=CARD, border=ACCENT_HOVER, **kw)
        self.on_remove = on_remove
        self._index = index

        top = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.title_lbl = lbl(f"Corps #{index}", 15, ACCENT_HOVER,
                             bold=True, markup=True)
        top.add_widget(self.title_lbl)
        self.btn_del = RoundButton("Supprimer", self._del_self, bg=CARD_HOVER,
                                   font_size=12, height=34, size_hint_x=None)
        self.btn_del.width = dp(92)
        top.add_widget(self.btn_del)
        self.add_widget(top)

        self.add_widget(lbl("1. Nature du corps :", 13, MUTED, bold=True))
        self.substance_seg = SegmentedChoice(
            [("water", "Eau (H[sub]2[/sub]O)"), ("other", "Autre corps")],
            initial="water",
            on_change=self._on_substance_change,
            height=40,
        )
        self.add_widget(self.substance_seg)

        self.add_widget(lbl("2. État initial :", 13, MUTED, bold=True))
        self.phase_seg = SegmentedChoice(
            [("liquide", "Liquide"), ("solide", "Solide"), ("vapeur", "Vapeur")],
            initial="liquide",
            on_change=self._on_phase_change,
            height=40,
        )
        self.add_widget(self.phase_seg)

        self.hint_auto_lbl = lbl(
            "Valeurs usuelles de l'eau pré-remplies (modifiables selon l'exercice).",
            12, OK, markup=True
        )
        self.add_widget(self.hint_auto_lbl)

        self.add_widget(lbl("3. Quantité et température initiale :", 13, MUTED, bold=True))

        # Barre unifiée pour Masse/Volume + Input + Unité
        q_box = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(0))
        paint(q_box, BG, border=CARD_HOVER, radius=dp(8))

        self.qty_mode_spin = UnitSpinner(["Masse", "Volume"], width_dp=80, height=44)
        self.qty_inp = entry("ex. 200 ou 0.2", (0, 0, 0, 0), 16, 44)
        self.qty_inp.size_hint_x = 1
        self.qty_unit_spin = UnitSpinner(
            [n for n, _ in UNIT_OPTIONS["mass"]], width_dp=60, height=44
        )
        q_box.add_widget(self.qty_mode_spin)
        q_box.add_widget(self.qty_inp)
        q_box.add_widget(self.qty_unit_spin)

        # Séparateurs visuels pour q_box
        with q_box.canvas.after:
            Color(*CARD_HOVER)
            self.q_sep1 = Line(points=[], width=1)
            self.q_sep2 = Line(points=[], width=1)

        def update_q_seps(*_):
            self.q_sep1.points = [self.qty_mode_spin.x + self.qty_mode_spin.width, q_box.y + dp(8), self.qty_mode_spin.x + self.qty_mode_spin.width, q_box.top - dp(8)]
            self.q_sep2.points = [self.qty_unit_spin.x, q_box.y + dp(8), self.qty_unit_spin.x, q_box.top - dp(8)]

        q_box.bind(pos=update_q_seps, size=update_q_seps)
        self.qty_mode_spin.bind(pos=update_q_seps)
        self.qty_unit_spin.bind(pos=update_q_seps)

        self.add_widget(q_box)

        self.temp_row = ValUnitRow(
            "Température initiale θ[sub]i[/sub] (vide si inconnue) :",
            fixed_unit="°C", hint="ex. 20 ou -18", default=""
        )
        self.add_widget(self.temp_row)

        self.thermal_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        self.thermal_box.bind(minimum_height=self.thermal_box.setter("height"))
        self.add_widget(self.thermal_box)

        self.c_row = ValUnitRow(
            "Chaleur massique c :",
            kind="c_mass", hint="ex. 4180", spin_w=100
        )
        self.lf_row = ValUnitRow(
            "Chaleur latente de fusion L[sub]f[/sub] :",
            kind="L_heat", hint="ex. 334 kJ/kg", spin_w=90
        )
        self.lv_row = ValUnitRow(
            "Chaleur latente de vaporisation L[sub]v[/sub] :",
            kind="L_heat", hint="ex. 2257 kJ/kg", spin_w=90
        )

        self.qty_mode_spin.bind(text=self._sync_qty_units)
        self._apply_water_defaults()
        self._rebuild_thermal_fields()

        if preset:
            self.apply_preset(preset)

    def _current_state_code(self):
        sub = self.substance_seg.value
        ph = self.phase_seg.value
        if sub == "water":
            if ph == "solide":
                return "glace"
            if ph == "vapeur":
                return "vapeur"
            return "eau"
        return "solide" if ph == "solide" else "liquide"

    def _on_substance_change(self, sub):
        if sub == "water":
            self.phase_seg.set_options(
                [("liquide", "Liquide"), ("solide", "Solide"), ("vapeur", "Vapeur")],
                value=self.phase_seg.value if self.phase_seg.value in ("liquide", "solide", "vapeur") else "liquide"
            )
            self.hint_auto_lbl.text = "Valeurs usuelles de l'eau pré-remplies (modifiables selon l'exercice)."
            self.hint_auto_lbl.color = OK
            self._apply_water_defaults()
        else:
            ph_val = "solide" if self.phase_seg.value == "solide" else "liquide"
            self.phase_seg.set_options(
                [("liquide", "Liquide"), ("solide", "Solide")],
                value=ph_val
            )
            self.hint_auto_lbl.text = "Autre substance : entrez la chaleur massique c (et L[sub]f[/sub] ou L[sub]v[/sub] si besoin)."
            self.hint_auto_lbl.color = MUTED
            self._clear_water_defaults()
        self._sync_state_ui()
        self._rebuild_thermal_fields()
        self.set_index(self._index)

    def _on_phase_change(self, _):
        if self.substance_seg.value == "water":
            self._apply_water_defaults()
        self._sync_state_ui()
        self._rebuild_thermal_fields()
        self.set_index(self._index)

    def _apply_water_defaults(self):
        ph = self.phase_seg.value
        self.c_row.spin.text = "J/(kg·K)"
        if ph == "solide":
            self.c_row.inp.text = "2100"
            self.lf_row.spin.text = "kJ/kg"
            self.lf_row.inp.text = "334"
        elif ph == "vapeur":
            self.c_row.inp.text = "2010"
            self.lv_row.spin.text = "kJ/kg"
            self.lv_row.inp.text = "2257"
        else:
            self.c_row.inp.text = "4180"
            self.lv_row.spin.text = "kJ/kg"
            self.lv_row.inp.text = "2257"

    def _clear_water_defaults(self):
        if self.c_row.inp.text.strip() in ("4180", "2100", "2010"):
            self.c_row.inp.text = ""
        if self.lf_row.inp.text.strip() in ("334", "334000"):
            self.lf_row.inp.text = ""
        if self.lv_row.inp.text.strip() in ("2257", "2257000"):
            self.lv_row.inp.text = ""

    def _rebuild_thermal_fields(self):
        self.thermal_box.clear_widgets()
        ph = self.phase_seg.value
        self.thermal_box.add_widget(self.c_row)
        if ph == "solide":
            self.thermal_box.add_widget(self.lf_row)
        else:
            self.thermal_box.add_widget(self.lv_row)

    def apply_preset(self, p):
        st_code = p.get("state", "eau")
        if st_code in ("eau", "glace", "vapeur"):
            self.substance_seg.select("water", notify=True)
            ph = "solide" if st_code == "glace" else ("vapeur" if st_code == "vapeur" else "liquide")
            self.phase_seg.select(ph, notify=True)
        else:
            self.substance_seg.select("other", notify=True)
            self.phase_seg.select("solide" if st_code == "solide" else "liquide", notify=True)

        self.qty_mode_spin.text = "Masse"
        self._sync_qty_units()
        m_g = p["mass"] * 1000.0
        if m_g >= 1000.0 and abs(m_g % 1000.0) < 1e-6:
            self.qty_unit_spin.text = "kg"
            self.qty_inp.text = f"{p['mass']:.6g}"
        else:
            self.qty_unit_spin.text = "g"
            self.qty_inp.text = f"{m_g:.6g}"

        if p.get("theta_i") is not None:
            self.temp_row.inp.text = f"{p['theta_i']:.6g}"
        else:
            self.temp_row.inp.text = ""

        if p.get("c") is not None:
            self.c_row.spin.text = "J/(kg·K)"
            self.c_row.inp.text = f"{p['c']:.6g}"
        if p.get("Lf") is not None and self.phase_seg.value == "solide":
            self.lf_row.spin.text = "kJ/kg"
            self.lf_row.inp.text = f"{p['Lf'] / 1000.0:.6g}"
        if p.get("Lv") is not None and self.phase_seg.value != "solide":
            self.lv_row.spin.text = "kJ/kg"
            self.lv_row.inp.text = f"{p['Lv'] / 1000.0:.6g}"

    def set_index(self, idx):
        self._index = idx
        st = self._current_state_code()
        self.title_lbl.text = f"Corps #{idx} · {STATE_LABELS[st]}"

    def _del_self(self):
        self.on_remove(self)

    def _sync_qty_units(self, *_):
        prev = self.qty_unit_spin.text
        if self.qty_mode_spin.text == "Volume":
            names = [n for n, _ in UNIT_OPTIONS["vol_eau"]]
        else:
            names = [n for n, _ in UNIT_OPTIONS["mass"]]
        self.qty_unit_spin.values = tuple(names)
        if prev not in names:
            self.qty_unit_spin.text = names[0]

    def _sync_state_ui(self, *_):
        st = self._current_state_code()
        if st in ("eau", "liquide"):
            self.qty_mode_spin.disabled = False
            self.qty_mode_spin.opacity = 1.0
        else:
            self.qty_mode_spin.text = "Masse"
            self.qty_mode_spin.disabled = True
            self.qty_mode_spin.opacity = 0.45
        self._sync_qty_units()

    def parse_body(self, idx, allow_missing=None):
        allow_missing = allow_missing or set()
        st = self._current_state_code()

        raw_q = self.qty_inp.text.strip()
        if not raw_q:
            if "mass" in allow_missing:
                mass_kg = None
            else:
                raise ValueError(f"Corps #{idx} : indiquez la masse ou le volume.")
        else:
            q_val = parse_num(raw_q)
            if q_val <= 0:
                raise ValueError(f"Corps #{idx} : la masse ou le volume doit être > 0.")
            if self.qty_mode_spin.text == "Volume":
                vol_L = q_val * dict(UNIT_OPTIONS["vol_eau"])[self.qty_unit_spin.text]
                mass_kg = vol_L * RHO_EAU_KG_L
            else:
                mass_kg = q_val * dict(UNIT_OPTIONS["mass"])[self.qty_unit_spin.text]

        if self.temp_row.is_empty():
            if "theta_i" in allow_missing:
                theta_i = None
            else:
                raise ValueError(f"Corps #{idx} : indiquez la température initiale θi.")
        else:
            theta_i = parse_num(self.temp_row.inp.text)

        c_custom = self.c_row.get_si(strict_positive=True)
        if c_custom is not None:
            c_val = c_custom
        elif "c" in allow_missing:
            c_val = None
        else:
            if st == "eau":
                c_val = C_EAU_J_KG
            elif st == "glace":
                c_val = C_GLACE_J_KG
            elif st == "vapeur":
                c_val = C_VAPEUR_J_KG
            else:
                raise ValueError(
                    f"Corps #{idx} ({STATE_LABELS[st]}) : renseignez la chaleur massique c."
                )

        lf_custom = self.lf_row.get_si(strict_positive=True)
        if lf_custom is not None:
            lf_val = lf_custom
        elif "Lf" in allow_missing:
            lf_val = None
        else:
            lf_val = LF_EAU_J_KG

        lv_custom = self.lv_row.get_si(strict_positive=True)
        if lv_custom is not None:
            lv_val = lv_custom
        elif "Lv" in allow_missing:
            lv_val = None
        else:
            lv_val = LV_EAU_J_KG

        return {
            "index": idx,
            "state": st,
            "mass": mass_kg,
            "theta_i": theta_i,
            "c": c_val,
            "Lf": lf_val,
            "Lv": lv_val,
        }


# ───────────────────────── Physique & Résolution ──────────────

def _initial_heat_above_ref(b):
    st = b["state"]
    m = b["mass"]
    ti = b["theta_i"]
    if st in ("eau", "glace", "vapeur"):
        if st == "glace":
            if ti <= 0.0:
                return -m * b["Lf"] + m * b["c"] * ti
            return m * C_EAU_J_KG * ti
        if st == "eau":
            if ti <= 100.0:
                return m * b["c"] * ti
            return m * C_EAU_J_KG * 100.0 + m * b["Lv"] + m * C_VAPEUR_J_KG * (ti - 100.0)
        if st == "vapeur":
            if ti >= 100.0:
                return m * C_EAU_J_KG * 100.0 + m * b["Lv"] + m * b["c"] * (ti - 100.0)
            return m * C_EAU_J_KG * ti
    return m * b["c"] * ti


def _final_heat_above_ref_at(b, theta_eq, frac_liq_at_0=1.0, frac_vap_at_100=0.0):
    st = b["state"]
    m = b["mass"]
    if st in ("eau", "glace", "vapeur"):
        if theta_eq < 0.0:
            c_g = b["c"] if st == "glace" and b["c"] else C_GLACE_J_KG
            return -m * b["Lf"] + m * c_g * theta_eq
        if abs(theta_eq) < 1e-12:
            return -m * b["Lf"] + frac_liq_at_0 * m * b["Lf"]
        if theta_eq < 100.0:
            c_e = b["c"] if st == "eau" and b["c"] else C_EAU_J_KG
            return m * c_e * theta_eq
        if abs(theta_eq - 100.0) < 1e-12:
            c_e = b["c"] if st == "eau" and b["c"] else C_EAU_J_KG
            return m * c_e * 100.0 + frac_vap_at_100 * m * b["Lv"]
        c_e = b["c"] if st == "eau" and b["c"] else C_EAU_J_KG
        c_v = b["c"] if st == "vapeur" and b["c"] else C_VAPEUR_J_KG
        return m * c_e * 100.0 + m * b["Lv"] + m * c_v * (theta_eq - 100.0)
    return m * b["c"] * theta_eq


def solve_equilibrium(bodies, C_cal=0.0, theta_cal=None, Q_ext=0.0):
    if not bodies:
        raise ValueError("Ajoutez au moins un corps.")

    has_cal = C_cal > 0.0 and theta_cal is not None
    cal_H0 = C_cal * theta_cal if has_cal else 0.0

    H_total = Q_ext + (cal_H0 if has_cal else 0.0)
    for b in bodies:
        H_total += _initial_heat_above_ref(b)

    water_bodies = [b for b in bodies if b["state"] in ("eau", "glace", "vapeur")]
    other_bodies = [b for b in bodies if b["state"] not in ("eau", "glace", "vapeur")]

    m_w_tot = sum(b["mass"] for b in water_bodies)
    lf_eff = next((wb["Lf"] for wb in water_bodies if wb["state"] == "glace"), None)
    if lf_eff is None and water_bodies:
        lf_eff = water_bodies[0]["Lf"]
    lf_eff = lf_eff or LF_EAU_J_KG

    lv_eff = next((wb["Lv"] for wb in water_bodies if wb["state"] in ("eau", "vapeur")), None)
    if lv_eff is None and water_bodies:
        lv_eff = water_bodies[0]["Lv"]
    lv_eff = lv_eff or LV_EAU_J_KG

    c_eau_eff = next((wb["c"] for wb in water_bodies if wb["state"] == "eau"), C_EAU_J_KG)
    c_glace_eff = next((wb["c"] for wb in water_bodies if wb["state"] == "glace"), C_GLACE_J_KG)
    c_vap_eff = next((wb["c"] for wb in water_bodies if wb["state"] == "vapeur"), C_VAPEUR_J_KG)

    C_sens_ice = m_w_tot * c_glace_eff
    C_sens_liq = m_w_tot * c_eau_eff
    C_sens_vap = m_w_tot * c_vap_eff
    C_other = sum(ob["mass"] * ob["c"] for ob in other_bodies) + (C_cal if has_cal else 0.0)

    H_at_0_all_ice = -m_w_tot * lf_eff
    H_at_0_all_liq = 0.0
    H_at_100_all_liq = C_sens_liq * 100.0 + C_other * 100.0
    H_at_100_all_vap = H_at_100_all_liq + m_w_tot * lv_eff

    phase_note = ""
    m_ice_f = 0.0
    m_liq_f = 0.0
    m_vap_f = 0.0
    frac_liq_0 = 1.0
    frac_vap_100 = 0.0

    if m_w_tot > 0:
        if H_total < H_at_0_all_ice:
            denom = C_sens_ice + C_other
            theta_eq = (H_total + m_w_tot * lf_eff) / denom if denom > 0 else 0.0
            m_ice_f = m_w_tot
            frac_liq_0 = 0.0
        elif H_total <= H_at_0_all_liq:
            theta_eq = 0.0
            frac_liq_0 = (H_total - H_at_0_all_ice) / (m_w_tot * lf_eff) if m_w_tot * lf_eff > 0 else 1.0
            frac_liq_0 = max(0.0, min(1.0, frac_liq_0))
            m_liq_f = m_w_tot * frac_liq_0
            m_ice_f = m_w_tot - m_liq_f
            phase_note = (
                f"Palier de fusion/solidification à 0 °C : "
                f"{format_val(m_ice_f * 1000)} g de glace et {format_val(m_liq_f * 1000)} g d'eau liquide."
            )
        elif H_total < H_at_100_all_liq:
            denom = C_sens_liq + C_other
            theta_eq = H_total / denom if denom > 0 else 0.0
            m_liq_f = m_w_tot
        elif H_total <= H_at_100_all_vap:
            theta_eq = 100.0
            frac_vap_100 = (H_total - H_at_100_all_liq) / (m_w_tot * lv_eff) if m_w_tot * lv_eff > 0 else 0.0
            frac_vap_100 = max(0.0, min(1.0, frac_vap_100))
            m_vap_f = m_w_tot * frac_vap_100
            m_liq_f = m_w_tot - m_vap_f
            phase_note = (
                f"Palier d'ébullition/condensation à 100 °C : "
                f"{format_val(m_liq_f * 1000)} g d'eau liquide et {format_val(m_vap_f * 1000)} g de vapeur."
            )
        else:
            denom = C_sens_vap + C_other
            num = H_total - (C_sens_liq * 100.0 + m_w_tot * lv_eff)
            theta_eq = num / denom if denom > 0 else 100.0
            m_vap_f = m_w_tot
            frac_vap_100 = 1.0
    else:
        theta_eq = H_total / C_other if C_other > 0 else 0.0

    per_body = []
    for b in bodies:
        h_init = _initial_heat_above_ref(b)
        h_fin = _final_heat_above_ref_at(b, theta_eq, frac_liq_0, frac_vap_100)
        q_i = h_fin - h_init
        per_body.append({
            "index": b["index"],
            "label": f"Corps #{b['index']} ({STATE_LABELS[b['state']]})",
            "Q": q_i,
        })

    q_cal = C_cal * (theta_eq - theta_cal) if has_cal else 0.0
    q_cedee = sum(-item["Q"] for item in per_body if item["Q"] < 0) + (-q_cal if q_cal < 0 else 0.0)
    q_recue = sum(item["Q"] for item in per_body if item["Q"] > 0) + (q_cal if q_cal > 0 else 0.0)

    next_bodies = []
    if m_ice_f > 1e-9:
        next_bodies.append({
            "state": "glace", "mass": m_ice_f, "theta_i": theta_eq,
            "c": c_glace_eff, "Lf": lf_eff, "Lv": lv_eff,
        })
    if m_liq_f > 1e-9:
        next_bodies.append({
            "state": "eau", "mass": m_liq_f, "theta_i": theta_eq,
            "c": c_eau_eff, "Lf": lf_eff, "Lv": lv_eff,
        })
    if m_vap_f > 1e-9:
        next_bodies.append({
            "state": "vapeur", "mass": m_vap_f, "theta_i": theta_eq,
            "c": c_vap_eff, "Lf": lf_eff, "Lv": lv_eff,
        })
    for ob in other_bodies:
        next_bodies.append({
            "state": ob["state"], "mass": ob["mass"], "theta_i": theta_eq,
            "c": ob["c"], "Lf": ob["Lf"], "Lv": ob["Lv"],
        })

    return {
        "theta_eq": theta_eq,
        "phase_note": phase_note,
        "m_ice_f": m_ice_f,
        "m_liq_f": m_liq_f,
        "m_vap_f": m_vap_f,
        "per_body": per_body,
        "Q_cal": q_cal,
        "Q_cedee": q_cedee,
        "Q_recue": q_recue,
        "Q_tot_abs": q_recue,
        "has_cal": has_cal,
        "C_cal": C_cal if has_cal else 0.0,
        "mu_cal": (C_cal / C_EAU_J_KG) if has_cal else 0.0,
        "theta_cal_init": theta_cal,
        "Q_ext": Q_ext,
        "input_bodies": bodies,
        "next_bodies": next_bodies,
    }


def solve_multi_body_unknown(target_var, bodies, target_body_idx, C_cal=0.0,
                             theta_cal=None, theta_eq=None, Q_ext=0.0):
    if theta_eq is None:
        raise ValueError("Indiquez la température finale d'équilibre θ_éq.")

    has_cal = C_cal is not None and C_cal > 0.0 and theta_cal is not None

    if target_var == "Q_final":
        per_body_q = []
        total_q = 0.0
        for b in bodies:
            frac_0 = 1.0 if theta_eq >= 0 else 0.0
            frac_100 = 1.0 if theta_eq > 100 else 0.0
            q_i = _final_heat_above_ref_at(b, theta_eq, frac_0, frac_100) - _initial_heat_above_ref(b)
            per_body_q.append({"index": b["index"], "label": f"Corps #{b['index']} ({STATE_LABELS[b['state']]})", "Q": q_i})
            total_q += q_i
        q_cal = C_cal * (theta_eq - theta_cal) if has_cal else 0.0
        total_q += q_cal
        return {"per_body": per_body_q, "Q_cal": q_cal, "has_cal": has_cal, "Q_total": total_q}

    sum_Q_known = 0.0
    if has_cal and target_var not in ("C_cal", "mu"):
        sum_Q_known += C_cal * (theta_eq - theta_cal)

    target_b = None
    for b in bodies:
        if b["index"] == target_body_idx and target_var not in ("C_cal", "mu"):
            target_b = b
            continue
        frac_0 = 1.0 if theta_eq >= 0 else 0.0
        frac_100 = 0.0
        h_init = _initial_heat_above_ref(b)
        h_fin = _final_heat_above_ref_at(b, theta_eq, frac_0, frac_100)
        sum_Q_known += (h_fin - h_init)

    q_target = Q_ext - sum_Q_known

    if target_var in ("C_cal", "mu"):
        if theta_cal is None:
            raise ValueError("Indiquez la température initiale du calorimètre θ_cal.")
        dt = theta_eq - theta_cal
        if abs(dt) < 1e-12:
            raise ValueError("θ_éq et θ_cal sont égales : impossible de diviser par zéro.")
        sum_all_bodies = 0.0
        for b in bodies:
            h_init = _initial_heat_above_ref(b)
            h_fin = _final_heat_above_ref_at(b, theta_eq, 1.0, 0.0)
            sum_all_bodies += (h_fin - h_init)
        c_cal_val = (Q_ext - sum_all_bodies) / dt
        if c_cal_val < 0:
            raise ValueError(f"Capacité trouvée négative ({c_cal_val:.2f} J/K) : vérifiez les données.")
        if target_var == "mu":
            return c_cal_val / C_EAU_J_KG
        return c_cal_val

    if target_b is None:
        raise ValueError("Sélectionnez le corps cible.")

    st = target_b["state"]

    if target_var == "theta_i":
        m = target_b["mass"]
        if m is None or m <= 0:
            raise ValueError("Renseignez la masse du corps cible.")
        h_fin = _final_heat_above_ref_at(target_b, theta_eq, 1.0, 0.0)
        h_init_req = h_fin - q_target

        if st == "glace":
            c_g = target_b["c"] or C_GLACE_J_KG
            lf = target_b["Lf"] or LF_EAU_J_KG
            return (h_init_req + m * lf) / (m * c_g)
        elif st == "eau":
            c_e = target_b["c"] or C_EAU_J_KG
            return h_init_req / (m * c_e)
        elif st == "vapeur":
            c_v = target_b["c"] or C_VAPEUR_J_KG
            lv = target_b["Lv"] or LV_EAU_J_KG
            return 100.0 + (h_init_req - m * C_EAU_J_KG * 100.0 - m * lv) / (m * c_v)
        else:
            c_val = target_b["c"]
            if c_val is None or c_val <= 0:
                raise ValueError("Renseignez la chaleur massique c du corps cible.")
            return h_init_req / (m * c_val)

    if target_var == "mass":
        unit_b = dict(target_b)
        unit_b["mass"] = 1.0
        q_unit = _final_heat_above_ref_at(unit_b, theta_eq, 1.0, 0.0) - _initial_heat_above_ref(unit_b)
        if abs(q_unit) < 1e-12:
            raise ValueError("Variation d'énergie unitaire nulle : impossible de calculer la masse.")
        m_val = q_target / q_unit
        if m_val <= 0:
            raise ValueError(f"Masse trouvée négative ou nulle ({m_val:.4f} kg) : vérifiez les températures.")
        return m_val

    if target_var == "c":
        m = target_b["mass"]
        ti = target_b["theta_i"]
        if m is None or ti is None:
            raise ValueError("Renseignez la masse et la température initiale du corps cible.")
        if st == "glace" and theta_eq >= 0:
            dt_g = 0.0 - ti
            if abs(dt_g) < 1e-12:
                raise ValueError("La glace est déjà à 0 °C : sa chaleur massique n'intervient pas.")
            rem = q_target - m * target_b["Lf"] - m * C_EAU_J_KG * theta_eq
            c_val = rem / (m * dt_g)
        else:
            dt = theta_eq - ti
            if abs(dt) < 1e-12:
                raise ValueError("Température initiale égale à θ_éq : impossible de calculer c.")
            c_val = q_target / (m * dt)
        if c_val <= 0:
            raise ValueError(f"Chaleur massique trouvée négative ({c_val:.2f} J/(kg·K)) : vérifiez les données.")
        return c_val

    if target_var == "Lf":
        m = target_b["mass"]
        ti = target_b["theta_i"]
        if m is None or ti is None:
            raise ValueError("Renseignez la masse et la température initiale de la glace.")
        c_g = target_b["c"] or C_GLACE_J_KG
        lf_val = (q_target - m * c_g * (0.0 - ti) - m * C_EAU_J_KG * theta_eq) / m
        if lf_val <= 0:
            raise ValueError(f"Chaleur latente trouvée négative ({lf_val:.2f} J/kg) : vérifiez les données.")
        return lf_val

    if target_var == "Lv":
        m = target_b["mass"]
        ti = target_b["theta_i"]
        if m is None or ti is None:
            raise ValueError("Renseignez la masse et la température initiale de la vapeur.")
        c_v = target_b["c"] or C_VAPEUR_J_KG
        lv_val = (m * c_v * (100.0 - ti) + m * C_EAU_J_KG * (theta_eq - 100.0) - q_target) / m
        if lv_val <= 0:
            raise ValueError(f"Chaleur latente trouvée négative ({lv_val:.2f} J/kg) : vérifiez les données.")
        return lv_val

    raise ValueError("Grandeur cible non prise en charge.")


def solve_single_body_formula(target_key, knowns):
    k = dict(knowns)
    if "dT" not in k and "theta_i" in k and "theta_f" in k:
        k["dT"] = k["theta_f"] - k["theta_i"]

    if "C_cal" not in k and "mu" in k:
        k["C_cal"] = k["mu"] * C_EAU_J_KG

    if target_key == "Q":
        if "C_cal" in k and "dT" in k:
            return k["C_cal"] * k["dT"]
        if "m" in k and "c" in k and "dT" in k:
            return k["m"] * k["c"] * k["dT"]
        if "m" in k and "L" in k:
            return k["m"] * k["L"]

    if target_key == "m":
        if "Q" in k and "c" in k and "dT" in k and abs(k["c"] * k["dT"]) > 1e-12:
            return k["Q"] / (k["c"] * k["dT"])
        if "Q" in k and "L" in k and abs(k["L"]) > 1e-12:
            return k["Q"] / k["L"]

    if target_key == "c":
        if "Q" in k and "m" in k and "dT" in k and abs(k["m"] * k["dT"]) > 1e-12:
            return k["Q"] / (k["m"] * k["dT"])

    if target_key == "C_cal":
        if "mu" in knowns:
            return knowns["mu"] * C_EAU_J_KG
        if "Q" in k and "dT" in k and abs(k["dT"]) > 1e-12:
            return k["Q"] / k["dT"]

    if target_key == "mu":
        if "C_cal" in knowns:
            return knowns["C_cal"] / C_EAU_J_KG
        if "Q" in k and "dT" in k and abs(k["dT"]) > 1e-12:
            return (k["Q"] / k["dT"]) / C_EAU_J_KG

    if target_key == "L":
        if "Q" in k and "m" in k and abs(k["m"]) > 1e-12:
            return k["Q"] / k["m"]

    if target_key == "dT":
        if "theta_i" in k and "theta_f" in k:
            return k["theta_f"] - k["theta_i"]
        if "Q" in k and "C_cal" in k and abs(k["C_cal"]) > 1e-12:
            return k["Q"] / k["C_cal"]
        if "Q" in k and "m" in k and "c" in k and abs(k["m"] * k["c"]) > 1e-12:
            return k["Q"] / (k["m"] * k["c"])

    if target_key == "theta_f":
        if "theta_i" in k:
            if "dT" in k:
                return k["theta_i"] + k["dT"]
            if "Q" in k and "C_cal" in k and abs(k["C_cal"]) > 1e-12:
                return k["theta_i"] + k["Q"] / k["C_cal"]
            if "Q" in k and "m" in k and "c" in k and abs(k["m"] * k["c"]) > 1e-12:
                return k["theta_i"] + k["Q"] / (k["m"] * k["c"])

    if target_key == "theta_i":
        if "theta_f" in k:
            if "dT" in k:
                return k["theta_f"] - k["dT"]
            if "Q" in k and "C_cal" in k and abs(k["C_cal"]) > 1e-12:
                return k["theta_f"] - k["Q"] / k["C_cal"]
            if "Q" in k and "m" in k and "c" in k and abs(k["m"] * k["c"]) > 1e-12:
                return k["theta_f"] - k["Q"] / (k["m"] * k["c"])

    return None


# ───────────────────────── Animation ──────────────────────────

class ThermoAnimation(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.phase = 0.0
        self._ev = Clock.schedule_interval(self._tick, 1 / 30)
        self.bind(pos=self._draw, size=self._draw)

    def stop(self):
        self._ev.cancel()

    def _tick(self, dt):
        self.phase += 2.2 * dt
        self._draw()

    def _draw(self, *_):
        self.canvas.clear()
        cx, cy = self.center
        m = min(self.size)
        if m < 10:
            return
        r_big = m * 0.34
        r_small = m * 0.14
        pulse = 0.5 + 0.5 * math.sin(self.phase)
        with self.canvas:
            Color(*MUTED)
            Line(circle=(cx, cy, r_big), width=1)
            Color(0.95, 0.35, 0.25)
            Ellipse(pos=(cx - r_big * 0.45 - r_small, cy - r_small),
                    size=(2 * r_small, 2 * r_small))
            Color(0.20, 0.65, 0.95)
            Ellipse(pos=(cx + r_big * 0.45 - r_small, cy - r_small),
                    size=(2 * r_small, 2 * r_small))
            Color(*ACCENT_HOVER)
            rad_q = dp(4) + pulse * dp(5)
            Line(points=[cx - r_big * 0.2, cy, cx + r_big * 0.2, cy], width=1.5)
            Color(*OK)
            Ellipse(pos=(cx - rad_q, cy - rad_q), size=(2 * rad_q, 2 * rad_q))


# ───────────────────────── Application Kivy ───────────────────

class CalorimetrieApp(App):
    title = "Calorimétrie"
    icon = "icon.png"

    def build(self):
        Window.clearcolor = BG
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self._on_key)
        self.back_action = None
        self.anim = None
        self.body_cards = []
        self.step_history = []
        self.root_box = BoxLayout(orientation="vertical",
                                  padding=[0, dp(24), 0, 0])
        self.show_splash()
        return self.root_box

    def _on_key(self, window, key, *args):
        if key == 27 and self.back_action:
            self.back_action()
            return True
        return False

    def _clear(self):
        if self.anim:
            self.anim.stop()
            self.anim = None
        self.body_cards = []
        self.root_box.clear_widgets()

    def header(self, title, back):
        self.back_action = back
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                        padding=[dp(14), dp(8), dp(14), 0], spacing=dp(6))
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(RoundButton("< Retour", back, height=40, font_size=14,
                                   size_hint_x=None, width=dp(110)))
        box.add_widget(lbl(title, 20, bold=True, markup=True))
        self.root_box.add_widget(box)

    # ── Accueil ───────────────────────────────────────────────

    def show_splash(self):
        self._clear()
        self.back_action = None
        sv, box = scroll_list()

        logo_candidates = [
            LOGO_PATH,
            os.path.join(os.getcwd(), "logo.png"),
            "/storage/emulated/0/python/logo.png",
        ]
        found_logo = next((p for p in logo_candidates if os.path.exists(p)), None)

        if found_logo:
            logo = Image(source=found_logo, size_hint_y=None, height=dp(220),
                         allow_stretch=True, keep_ratio=True)
            box.add_widget(logo)
        else:
            box.add_widget(lbl(
                "[b]Logo Calorimétrie[/b]\nPlacez logo.png à côté de main.py",
                15, MUTED, halign="center", markup=True
            ))

        box.add_widget(lbl("Calorimétrie & Échanges Thermiques", 22,
                           bold=True, halign="center"))

        importance = (
            "[b]Bienvenue sur l'application du Professeur Abdoul Aziz Hassane[/b]\n\n"
            "Outil pédagogique conçu pour les classes de "
            "Terminale Sciences Exactes (TSE) et Terminale Sciences Expérimentales (TSExp).\n\n"
            "• Choix guidé : Eau (valeurs pré-remplies modifiables) ou Autre corps (Solide / Liquide)\n"
            "• Équilibre thermique avec N corps, calorimètre (C[sub]cal[/sub] ou valeur en eau μ) et étapes successives\n"
            "• Calcul direct : θ[sub]i[/sub], θ[sub]f[/sub], Δθ, Q final, m, c, C[sub]cal[/sub], μ, L[sub]f[/sub], L[sub]v[/sub]\n\n"
            "Un outil rigoureux et simple pour réussir en Physique-Chimie !"
        )
        lbl_imp = lbl(importance, 14, TEXT, markup=True)
        lbl_imp.text_size = (Window.width - dp(28), None)
        box.add_widget(lbl_imp)
        box.add_widget(Widget(size_hint_y=None, height=dp(10)))

        box.add_widget(RoundButton("Contacter sur WhatsApp : +223 69 25 72 30",
                                   self.open_whatsapp, bg=OK, height=48))
        box.add_widget(RoundButton("ENTRER", self.show_menu, bg=ACCENT,
                                   height=56, font_size=19))

        self.root_box.add_widget(sv)

    def open_whatsapp(self):
        webbrowser.open("https://wa.me/22369257230")

    # ── Menu principal ────────────────────────────────────────

    def show_menu(self):
        self._clear()
        self.step_history = []
        self.back_action = self.show_splash
        top = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        top.add_widget(lbl("Calorimétrie", 22, bold=True))
        self.anim = ThermoAnimation()
        top.add_widget(self.anim)
        top.add_widget(RoundButton("Équilibre thermique (N corps & étapes)",
                                   self.show_equilibrium, bg=ACCENT, height=56))
        top.add_widget(RoundButton("Calculer une grandeur inconnue",
                                   self.show_inverse_menu, height=56))
        top.add_widget(RoundButton("< Retour à l'accueil", self.show_splash,
                                   height=44, font_size=14))
        self.root_box.add_widget(top)

    # ── Mode 1 : Équilibre thermique (N corps + étapes successives) ──

    def show_equilibrium(self):
        self._clear()
        self.step_history = []
        self.header("Équilibre thermique (N corps)", self.show_menu)
        sv, box = scroll_list()

        box.add_widget(lbl(
            "Indiquez le calorimètre (C[sub]cal[/sub] ou valeur en eau μ) puis chaque corps. "
            "Vous pouvez charger un exemple rapide ou saisir votre propre exercice.",
            13, MUTED, markup=True
        ))

        ex_bar = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        ex_bar.add_widget(RoundButton("Ex: Eau + Glace", lambda: self._load_example("eau_glace"),
                                      bg=CARD_HOVER, font_size=12, height=36))
        ex_bar.add_widget(RoundButton("Ex: Eau + Métal", lambda: self._load_example("eau_metal"),
                                      bg=CARD_HOVER, font_size=12, height=36))
        box.add_widget(ex_bar)

        cal_card = Card(bg=CARD)
        cal_card.add_widget(lbl("Calorimètre et apports externes (optionnels)",
                                14, ACCENT_HOVER, bold=True))
        self.cal_C = ValUnitRow(
            "Capacité C[sub]cal[/sub] ou valeur en eau μ (choisir l'unité à droite) :",
            kind="C_cal", hint="0 si négligeable", spin_w=120
        )
        self.cal_T = ValUnitRow("Température initiale du calorimètre θ[sub]cal[/sub] :",
                                fixed_unit="°C", hint="défaut : θi du 1er corps")
        self.q_ext = ValUnitRow("Chaleur fournie / perdue Q[sub]ext[/sub] :",
                                kind="energy", hint="ex. 670 J ou -500 J",
                                default="0", spin_w=70)
        cal_card.add_widget(self.cal_C)
        cal_card.add_widget(self.cal_T)
        cal_card.add_widget(self.q_ext)
        box.add_widget(cal_card)

        self.bodies_box = BoxLayout(orientation="vertical", size_hint_y=None,
                                    spacing=dp(10))
        self.bodies_box.bind(minimum_height=self.bodies_box.setter("height"))
        box.add_widget(self.bodies_box)

        self.body_cards = []
        self._add_body_card()
        self._add_body_card()

        box.add_widget(RoundButton("+ Ajouter un corps", self._add_body_card,
                                   bg=CARD_HOVER, height=46))
        box.add_widget(RoundButton("Calculer l'équilibre", self._calc_equilibrium,
                                   bg=ACCENT, height=54))

        self.eq_err = lbl("", 14, ERR, markup=True)
        box.add_widget(self.eq_err)

        self.eq_res_box = BoxLayout(orientation="vertical", size_hint_y=None,
                                    spacing=dp(8))
        self.eq_res_box.bind(minimum_height=self.eq_res_box.setter("height"))
        box.add_widget(self.eq_res_box)

        self.root_box.add_widget(sv)

    def _load_example(self, kind):
        self.eq_err.text = ""
        self.eq_res_box.clear_widgets()
        while len(self.body_cards) > 2:
            c = self.body_cards.pop()
            self.bodies_box.remove_widget(c)
        while len(self.body_cards) < 2:
            self._add_body_card()

        if kind == "eau_glace":
            self.cal_C.spin.text = "g d'eau (μ)"
            self.cal_C.inp.text = "20"
            self.cal_T.inp.text = "25"
            self.q_ext.inp.text = "0"
            self.body_cards[0].apply_preset({"state": "eau", "mass": 0.25, "theta_i": 25})
            self.body_cards[1].apply_preset({"state": "glace", "mass": 0.05, "theta_i": -10})
        else:
            self.cal_C.spin.text = "J/K"
            self.cal_C.inp.text = "120"
            self.cal_T.inp.text = "20"
            self.q_ext.inp.text = "0"
            self.body_cards[0].apply_preset({"state": "eau", "mass": 0.3, "theta_i": 20})
            self.body_cards[1].apply_preset({"state": "solide", "mass": 0.15, "theta_i": 95, "c": 385})

    def _add_body_card(self):
        idx = len(self.body_cards) + 1
        card = BodyCard(idx, self._remove_body_card)
        self.body_cards.append(card)
        self.bodies_box.add_widget(card)
        self._reindex_bodies()

    def _remove_body_card(self, card):
        if len(self.body_cards) <= 1:
            self.eq_err.text = "Il faut au moins un corps dans le système."
            return
        self.body_cards.remove(card)
        self.bodies_box.remove_widget(card)
        self._reindex_bodies()

    def _reindex_bodies(self):
        for i, c in enumerate(self.body_cards, start=1):
            c.set_index(i)

    def _calc_equilibrium(self):
        self.eq_err.text = ""
        self.eq_res_box.clear_widgets()
        try:
            bodies = []
            for i, c in enumerate(self.body_cards, start=1):
                bodies.append(c.parse_body(i))

            c_cal = self.cal_C.get_si(strict_positive=False) or 0.0
            if self.cal_T.inp.text.strip():
                t_cal = parse_num(self.cal_T.inp.text)
            else:
                t_cal = bodies[0]["theta_i"] if c_cal > 0 else None

            q_ext = 0.0
            if self.q_ext.inp.text.strip():
                q_ext = parse_num(self.q_ext.inp.text)
                if self.q_ext.spin:
                    q_ext *= dict(UNIT_OPTIONS["energy"])[self.q_ext.spin.text]

            res = solve_equilibrium(bodies, C_cal=c_cal, theta_cal=t_cal, Q_ext=q_ext)
        except ValueError as exc:
            self.eq_err.text = f"Erreur : {exc}"
            return

        self.step_history = [res]
        self._render_equilibrium_results(self.eq_res_box, res, show_next_prompt=True)

    def _render_equilibrium_results(self, parent, res, show_next_prompt=True):
        parent.add_widget(lbl("Température d'équilibre :", 15, ACCENT_HOVER, bold=True))
        parent.add_widget(KVRow("Température finale θ[sub]f[/sub] (θ[sub]éq[/sub])",
                                format_temp(res["theta_eq"]),
                                bg=CARD_HOVER, border=ACCENT_HOVER, big=True))
        if res["phase_note"]:
            parent.add_widget(lbl(res["phase_note"], 13, OK, markup=True))

        has_water_mass = (res["m_ice_f"] > 1e-9 or res["m_liq_f"] > 1e-9 or res["m_vap_f"] > 1e-9)
        if has_water_mass:
            parent.add_widget(lbl("État final eau / glace / vapeur :", 15, OK, bold=True))
            if res["m_ice_f"] > 1e-9:
                parent.add_widget(KVRow("Masse de glace finale",
                                        f"{format_val(res['m_ice_f'] * 1000)} g ({format_val(res['m_ice_f'])} kg)"))
            if res["m_liq_f"] > 1e-9:
                parent.add_widget(KVRow("Masse d'eau liquide finale",
                                        f"{format_val(res['m_liq_f'] * 1000)} g ({format_val(res['m_liq_f'])} kg)"))
            if res["m_vap_f"] > 1e-9:
                parent.add_widget(KVRow("Masse de vapeur finale",
                                        f"{format_val(res['m_vap_f'] * 1000)} g ({format_val(res['m_vap_f'])} kg)"))

        parent.add_widget(lbl("Quantités de chaleur finales échangées :",
                                15, ACCENT_HOVER, bold=True, markup=True))
        for item in res["per_body"]:
            q = item["Q"]
            parent.add_widget(KVRow(item["label"],
                                    f"{format_val(q)} J ({format_val(q / 1000.0)} kJ)"))
        if res["has_cal"]:
            qc = res["Q_cal"]
            parent.add_widget(KVRow("Calorimètre",
                                    f"{format_val(qc)} J ({format_val(qc / 1000.0)} kJ)"))
            parent.add_widget(KVRow("Valeur en eau du calorimètre μ",
                                    f"{format_val(res['mu_cal'] * 1000)} g d'eau ({format_val(res['C_cal'])} J/K)"))

        parent.add_widget(KVRow(
            "Chaleur totale échangée |Q|",
            f"{format_val(res['Q_tot_abs'])} J ({format_val(res['Q_tot_abs'] / 1000.0)} kJ)",
            bg=CARD_HOVER
        ))

        if show_next_prompt:
            prompt_card = Card(bg=CARD, border=OK)
            prompt_card.add_widget(lbl(
                "Souhaitez-vous ajouter un autre corps dans ce calorimètre à l'équilibre, "
                "ou l'exercice s'arrête-t-il là ?",
                14, TEXT, bold=True
            ))
            prompt_card.add_widget(RoundButton(
                "+ Oui, ajouter un nouveau corps (étape suivante)",
                lambda: self.show_next_step_page(res),
                bg=ACCENT, height=48
            ))
            prompt_card.add_widget(RoundButton(
                "Non, ça s'arrête là (Voir le bilan final)",
                self.show_final_summary_page,
                bg=OK, height=48
            ))
            parent.add_widget(prompt_card)

    def show_next_step_page(self, prev_res):
        self._clear()
        step_num = len(self.step_history) + 1
        self.header(f"Étape {step_num} : Ajout d'un nouveau corps", self.show_equilibrium)
        sv, box = scroll_list()

        init_card = Card(bg=CARD, border=OK)
        init_card.add_widget(lbl(
            f"Données initiales issues de l'étape {step_num - 1} :",
            15, OK, bold=True
        ))
        init_card.add_widget(KVRow("Température initiale de l'ensemble",
                                   format_temp(prev_res["theta_eq"])))
        if prev_res["has_cal"]:
            init_card.add_widget(KVRow(
                "Calorimètre conservé",
                f"C[sub]cal[/sub] = {format_val(prev_res['C_cal'])} J/K à {format_val(prev_res['theta_eq'])} °C"
            ))
        for idx_b, nb in enumerate(prev_res["next_bodies"], start=1):
            init_card.add_widget(KVRow(
                f"Existant #{idx_b} : {STATE_LABELS[nb['state']]}",
                f"{format_val(nb['mass'] * 1000)} g à {format_val(nb['theta_i'])} °C"
            ))
        box.add_widget(init_card)

        goal_card = Card(bg=CARD, border=ACCENT_HOVER)
        goal_card.add_widget(lbl(
            "Que voulez-vous calculer à cette étape ?",
            15, ACCENT_HOVER, bold=True
        ))
        self.next_goal_options = [
            ("eq", "Température finale d'équilibre (θ[sub]f[/sub]) et Q"),
            ("mass", "Masse nécessaire du nouveau corps (m)"),
            ("theta_i", "Température initiale du nouveau corps (θ[sub]i[/sub])"),
            ("c", "Chaleur massique du nouveau corps (c)"),
            ("Lf", "Chaleur latente de fusion L[sub]f[/sub] (si solide)"),
            ("Lv", "Chaleur latente de vaporisation L[sub]v[/sub] (si liquide)"),
        ]
        self.next_goal_code = "eq"
        self.next_goal_btn = RoundButton(
            f"{self.next_goal_options[0][1]}   ▾",
            self._open_next_goal_modal,
            bg=ACCENT, height=48, font_size=14
        )
        goal_card.add_widget(self.next_goal_btn)

        self.next_teq_holder = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.next_teq_holder.bind(minimum_height=self.next_teq_holder.setter("height"))
        goal_card.add_widget(self.next_teq_holder)

        self.next_teq_row = ValUnitRow(
            "Température finale d'équilibre visée / mesurée θ[sub]f[/sub] :",
            fixed_unit="°C", hint="ex. 25"
        )

        self.next_qext_row = ValUnitRow(
            "Apport externe éventuel Q[sub]ext[/sub] (0 par défaut) :",
            kind="energy", default="0", spin_w=70
        )
        goal_card.add_widget(self.next_qext_row)
        box.add_widget(goal_card)

        box.add_widget(lbl("Informations sur le nouveau corps ajouté :", 15, TEXT, bold=True))
        self.new_body_card = BodyCard(len(prev_res["next_bodies"]) + 1, lambda *_: None)
        self.new_body_card.btn_del.disabled = True
        self.new_body_card.btn_del.opacity = 0
        box.add_widget(self.new_body_card)

        self._sync_next_goal_ui()

        box.add_widget(RoundButton(
            "Calculer cette étape",
            lambda: self._run_next_step(prev_res),
            bg=ACCENT, height=54
        ))

        self.next_err = lbl("", 14, ERR, markup=True)
        box.add_widget(self.next_err)

        self.next_out_box = BoxLayout(orientation="vertical", size_hint_y=None,
                                      spacing=dp(8))
        self.next_out_box.bind(minimum_height=self.next_out_box.setter("height"))
        box.add_widget(self.next_out_box)

        self.root_box.add_widget(sv)

    def _open_next_goal_modal(self):
        modal = ModalView(size_hint=(0.92, None), height=dp(420),
                          background_color=(0, 0, 0, 0.65), auto_dismiss=True)
        box = Card(bg=CARD, border=ACCENT_HOVER)
        box.add_widget(lbl("Choisissez la grandeur à calculer :", 16, ACCENT_HOVER, bold=True))
        for code, txt in self.next_goal_options:
            active = (code == self.next_goal_code)

            def _pick(c=code, t=txt):
                self.next_goal_code = c
                self.next_goal_btn.text = f"{t}   ▾"
                self._sync_next_goal_ui()
                modal.dismiss()

            box.add_widget(RoundButton(
                txt, _pick, bg=ACCENT if active else CARD_HOVER,
                align="left", font_size=14, height=46
            ))
        box.add_widget(RoundButton("Fermer", modal.dismiss, bg=BG, font_size=13, height=40))
        modal.add_widget(box)
        modal.open()

    def _sync_next_goal_ui(self):
        self.next_teq_holder.clear_widgets()
        if self.next_goal_code != "eq":
            self.next_teq_holder.add_widget(self.next_teq_row)

    def _get_next_goal_code(self):
        return self.next_goal_code

    def _run_next_step(self, prev_res):
        self.next_err.text = ""
        self.next_out_box.clear_widgets()
        goal = self._get_next_goal_code()

        try:
            q_ext = 0.0
            if self.next_qext_row.inp.text.strip():
                q_ext = parse_num(self.next_qext_row.inp.text)
                if self.next_qext_row.spin:
                    q_ext *= dict(UNIT_OPTIONS["energy"])[self.next_qext_row.spin.text]

            base_bodies = []
            for idx, nb in enumerate(prev_res["next_bodies"], start=1):
                b_copy = dict(nb)
                b_copy["index"] = idx
                base_bodies.append(b_copy)

            new_idx = len(base_bodies) + 1
            allow_miss = set() if goal == "eq" else {goal}
            new_b = self.new_body_card.parse_body(new_idx, allow_missing=allow_miss)
            all_bodies = base_bodies + [new_b]

            c_cal = prev_res["C_cal"] if prev_res["has_cal"] else 0.0
            t_cal = prev_res["theta_eq"] if prev_res["has_cal"] else None

            if goal == "eq":
                res = solve_equilibrium(all_bodies, C_cal=c_cal, theta_cal=t_cal, Q_ext=q_ext)
                self.step_history.append(res)
                self._render_equilibrium_results(self.next_out_box, res, show_next_prompt=True)
            else:
                if self.next_teq_row.is_empty():
                    raise ValueError("Indiquez la température finale d'équilibre θ_f.")
                teq_target = parse_num(self.next_teq_row.inp.text)
                val = solve_multi_body_unknown(
                    goal, all_bodies, new_idx,
                    C_cal=c_cal, theta_cal=t_cal,
                    theta_eq=teq_target, Q_ext=q_ext
                )
                new_b[goal] = val
                if goal == "theta_i" and new_b["state"] in ("eau", "glace", "vapeur") and new_b["c"] is None:
                    new_b["c"] = C_GLACE_J_KG if new_b["state"] == "glace" else C_EAU_J_KG
                res = solve_equilibrium(all_bodies, C_cal=c_cal, theta_cal=t_cal, Q_ext=q_ext)
                self.step_history.append(res)

                self._render_unknown_result_card(self.next_out_box, goal, val, new_idx)
                self._render_equilibrium_results(self.next_out_box, res, show_next_prompt=True)

        except ValueError as exc:
            self.next_err.text = f"Erreur : {exc}"

    def show_final_summary_page(self):
        self._clear()
        self.header("Bilan Final de l'Exercice", self.show_menu)
        sv, box = scroll_list()

        if not self.step_history:
            box.add_widget(lbl("Aucun calcul enregistré.", 15, MUTED))
            self.root_box.add_widget(sv)
            return

        last_res = self.step_history[-1]

        hero = Card(bg=CARD_HOVER, border=OK)
        hero.add_widget(lbl("RÉSULTAT FINAL", 17, OK, bold=True))
        hero.add_widget(KVRow("Température finale d'équilibre θ[sub]f[/sub]",
                              format_temp(last_res["theta_eq"]),
                              bg=CARD, border=ACCENT_HOVER, big=True))
        if last_res["phase_note"]:
            hero.add_widget(lbl(last_res["phase_note"], 13, OK, markup=True))
        if last_res["m_ice_f"] > 1e-9:
            hero.add_widget(KVRow("Glace restante à la fin",
                                  f"{format_val(last_res['m_ice_f'] * 1000)} g ({format_val(last_res['m_ice_f'])} kg)"))
        if last_res["m_liq_f"] > 1e-9:
            hero.add_widget(KVRow("Eau liquide finale",
                                  f"{format_val(last_res['m_liq_f'] * 1000)} g ({format_val(last_res['m_liq_f'])} kg)"))
        if last_res["m_vap_f"] > 1e-9:
            hero.add_widget(KVRow("Vapeur finale",
                                  f"{format_val(last_res['m_vap_f'] * 1000)} g ({format_val(last_res['m_vap_f'])} kg)"))
        box.add_widget(hero)

        for idx_s, st_res in enumerate(self.step_history, start=1):
            st_card = Card(bg=CARD)
            st_card.add_widget(lbl(f"Étape {idx_s} — Données saisies et bilans :",
                                   15, ACCENT_HOVER, bold=True))
            if st_res["has_cal"]:
                st_card.add_widget(KVRow(
                    "Calorimètre",
                    f"C = {format_val(st_res['C_cal'])} J/K (μ = {format_val(st_res['mu_cal']*1000)} g) | θ[sub]i[/sub] = {format_val(st_res['theta_cal_init'])} °C"
                ))
            for b in st_res["input_bodies"]:
                st_card.add_widget(KVRow(
                    f"Corps #{b['index']} ({STATE_LABELS[b['state']]})",
                    f"m = {format_val(b['mass'] * 1000)} g | θ[sub]i[/sub] = {format_val(b['theta_i'])} °C"
                ))
            st_card.add_widget(KVRow(
                f"Équilibre atteint (Étape {idx_s})",
                format_temp(st_res["theta_eq"])
            ))
            for item in st_res["per_body"]:
                st_card.add_widget(KVRow(
                    f"Chaleur {item['label']}",
                    f"{format_val(item['Q'])} J"
                ))
            if st_res["has_cal"]:
                st_card.add_widget(KVRow(
                    "Chaleur calorimètre",
                    f"{format_val(st_res['Q_cal'])} J"
                ))
            box.add_widget(st_card)

        box.add_widget(RoundButton("Nouvel exercice", self.show_equilibrium,
                                   bg=ACCENT, height=52))
        box.add_widget(RoundButton("Retour au menu principal", self.show_menu,
                                   bg=CARD_HOVER, height=48))
        self.root_box.add_widget(sv)

    # ── Mode 2 : Calculer une grandeur inconnue ──

    def show_inverse_menu(self):
        self._clear()
        self.header("Quelle grandeur calculer ?", self.show_menu)
        sv, box = scroll_list()

        box.add_widget(lbl("1) Formules sur un corps seul (avec θ[sub]i[/sub] et θ[sub]f[/sub]) :",
                           14, ACCENT_HOVER, bold=True, markup=True))
        single_targets = [
            ("theta_i", "Température initiale (θ[sub]i[/sub])"),
            ("theta_f", "Température finale (θ[sub]f[/sub])"),
            ("dT", "Variation de température (Δθ = θ[sub]f[/sub] - θ[sub]i[/sub])"),
            ("Q", "Quantité de chaleur finale (Q)"),
            ("m", "Masse (m)"),
            ("c", "Chaleur massique (c)"),
            ("C_cal", "Capacité calorifique du calorimètre (C[sub]cal[/sub])"),
            ("mu", "Valeur en eau du calorimètre (μ)"),
            ("L", "Chaleur latente (L[sub]f[/sub] ou L[sub]v[/sub])"),
        ]
        for key, label_txt in single_targets:
            box.add_widget(RoundButton(label_txt,
                                       lambda k=key: self.show_single_inverse_form(k),
                                       align="left", font_size=15, height=46))

        box.add_widget(lbl("2) Inconnue dans un calorimètre à N corps :",
                           14, OK, bold=True))
        multi_targets = [
            ("theta_f_eq", "Température finale d'équilibre (θ[sub]f[/sub] / θ[sub]éq[/sub])"),
            ("Q_final", "Quantité de chaleur finale échangée (Q)"),
            ("theta_i", "Température initiale θ[sub]i[/sub] d'un des corps"),
            ("mass", "Masse m d'un des corps"),
            ("c", "Chaleur massique c d'un des corps"),
            ("C_cal", "Capacité calorifique du calorimètre C[sub]cal[/sub]"),
            ("mu", "Valeur en eau du calorimètre μ"),
            ("Lf", "Chaleur latente de fusion L[sub]f[/sub]"),
            ("Lv", "Chaleur latente de vaporisation L[sub]v[/sub]"),
        ]
        for key, label_txt in multi_targets:
            if key == "theta_f_eq":
                box.add_widget(RoundButton(label_txt,
                                           lambda *_: self.show_equilibrium(),
                                           align="left", font_size=15, height=46))
            else:
                box.add_widget(RoundButton(label_txt,
                                           lambda k=key: self.show_multi_inverse_form(k),
                                           align="left", font_size=15, height=46))

        self.root_box.add_widget(sv)

    def show_single_inverse_form(self, target_key):
        self._clear()
        self.header("Calcul sur un corps", self.show_inverse_menu)
        sv, box = scroll_list()
        box.add_widget(lbl(
            "Renseignez les données connues : vous pouvez entrer directement θ[sub]i[/sub] "
            "et θ[sub]f[/sub] (ou Δθ), ainsi que C[sub]cal[/sub] ou la valeur en eau μ.",
            13, MUTED, markup=True
        ))
        self.single_fields = {}
        specs = [
            ("theta_i", "Température initiale θ[sub]i[/sub]", None, "°C"),
            ("theta_f", "Température finale θ[sub]f[/sub]", None, "°C"),
            ("dT", "Variation Δθ (optionnel si θ[sub]i[/sub] et θ[sub]f[/sub] sont remplis)", None, "°C / K"),
            ("Q", "Quantité de chaleur Q", "energy", ""),
            ("m", "Masse m", "mass", ""),
            ("c", "Chaleur massique c", "c_mass", ""),
            ("C_cal", "Capacité calorifique C[sub]cal[/sub]", "C_cal", ""),
            ("mu", "Valeur en eau du calorimètre μ", "mu_water", ""),
            ("L", "Chaleur latente L", "L_heat", ""),
        ]
        for k, name, kind, fu in specs:
            if k == target_key:
                continue
            row = ValUnitRow(name, kind=kind, fixed_unit=fu, spin_w=110)
            self.single_fields[k] = row
            box.add_widget(row)

        box.add_widget(RoundButton("Calculer",
                                   lambda: self._run_single_inverse(target_key),
                                   bg=ACCENT, height=52))
        self.single_out = BoxLayout(orientation="vertical", size_hint_y=None,
                                    spacing=dp(6))
        self.single_out.bind(minimum_height=self.single_out.setter("height"))
        box.add_widget(self.single_out)
        self.root_box.add_widget(sv)

    def _run_single_inverse(self, target_key):
        self.single_out.clear_widgets()
        knowns = {}
        try:
            for k, row in self.single_fields.items():
                if row.is_empty():
                    continue
                if row.kind in UNIT_OPTIONS:
                    knowns[k] = row.get_si(allow_negative=(k in ("Q",)))
                else:
                    knowns[k] = parse_num(row.inp.text)
        except ValueError as exc:
            self.single_out.add_widget(lbl(f"Valeur invalide : {exc}", 14, ERR))
            return

        ans = solve_single_body_formula(target_key, knowns)
        if ans is None:
            self.single_out.add_widget(lbl(
                "Données insuffisantes ou incompatibles pour calculer cette grandeur.",
                14, ERR
            ))
            return

        if target_key in ("theta_i", "theta_f"):
            txt = format_temp(ans)
        elif target_key == "dT":
            txt = f"{format_val(ans)} °C ({format_val(ans)} K)"
        elif target_key == "Q":
            txt = f"{format_val(ans)} J ({format_val(ans / 1000.0)} kJ)"
        elif target_key == "m":
            txt = f"{format_val(ans)} kg ({format_val(ans * 1000.0)} g)"
        elif target_key == "c":
            txt = f"{format_val(ans)} J/(kg·K) ({format_val(ans / 1000.0)} J/(g·K))"
        elif target_key == "C_cal":
            txt = f"{format_val(ans)} J/K (μ = {format_val((ans / C_EAU_J_KG) * 1000)} g d'eau)"
        elif target_key == "mu":
            txt = f"{format_val(ans * 1000.0)} g d'eau ({format_val(ans)} kg)"
        else:
            txt = f"{format_val(ans)} J/kg ({format_val(ans / 1000.0)} kJ/kg)"

        self.single_out.add_widget(KVRow("Résultat", txt, bg=CARD_HOVER,
                                         border=ACCENT_HOVER, big=True))

    def show_multi_inverse_form(self, target_var):
        self._clear()
        self.header("Inconnue parmi N corps", self.show_inverse_menu)
        sv, box = scroll_list()

        box.add_widget(lbl(
            "Ajoutez tous les corps du calorimètre (laissez vide la valeur recherchée sur le corps cible), "
            "indiquez la température finale θ[sub]f[/sub] (θ[sub]éq[/sub]) et lancez le calcul.",
            13, MUTED, markup=True
        ))

        top_card = Card(bg=CARD)
        self.m_teq_row = ValUnitRow("Température finale mesurée θ[sub]f[/sub] (θ[sub]éq[/sub]) :",
                                    fixed_unit="°C", hint="ex. 24.2")
        self.m_ccal_row = ValUnitRow(
            "Calorimètre C[sub]cal[/sub] ou μ (laisser vide si recherché, 0 si négligeable) :",
            kind="C_cal", hint="0 ou valeur", spin_w=130
        )
        self.m_tcal_row = ValUnitRow(
            "Température initiale du calorimètre θ[sub]cal[/sub] :",
            fixed_unit="°C", hint="défaut : θi du 1er corps"
        )
        self.m_qext_row = ValUnitRow(
            "Chaleur externe éventuelle Q[sub]ext[/sub] :",
            kind="energy", default="0", spin_w=70
        )
        top_card.add_widget(self.m_teq_row)
        top_card.add_widget(self.m_ccal_row)
        top_card.add_widget(self.m_tcal_row)
        top_card.add_widget(self.m_qext_row)

        if target_var not in ("C_cal", "mu", "Q_final"):
            top_card.add_widget(lbl("Numéro du corps portant l'inconnue :", 13, ACCENT_HOVER, bold=True))
            self.m_target_idx_spin = UnitSpinner(["Corps #1", "Corps #2"], width_dp=140, height=42)
            top_card.add_widget(self.m_target_idx_spin)
        else:
            self.m_target_idx_spin = None

        box.add_widget(top_card)

        self.m_bodies_box = BoxLayout(orientation="vertical", size_hint_y=None,
                                      spacing=dp(10))
        self.m_bodies_box.bind(minimum_height=self.m_bodies_box.setter("height"))
        box.add_widget(self.m_bodies_box)

        self.body_cards = []
        self._add_multi_body_card()
        self._add_multi_body_card()

        box.add_widget(RoundButton("+ Ajouter un corps", self._add_multi_body_card,
                                   bg=CARD_HOVER, height=46))
        box.add_widget(RoundButton("Calculer l'inconnue",
                                   lambda: self._run_multi_inverse(target_var),
                                   bg=ACCENT, height=54))

        self.m_err = lbl("", 14, ERR, markup=True)
        box.add_widget(self.m_err)

        self.m_out_box = BoxLayout(orientation="vertical", size_hint_y=None,
                                   spacing=dp(6))
        self.m_out_box.bind(minimum_height=self.m_out_box.setter("height"))
        box.add_widget(self.m_out_box)

        self.root_box.add_widget(sv)

    def _add_multi_body_card(self):
        idx = len(self.body_cards) + 1
        card = BodyCard(idx, self._remove_multi_body_card)
        self.body_cards.append(card)
        self.m_bodies_box.add_widget(card)
        self._sync_multi_indices()

    def _remove_multi_body_card(self, card):
        if len(self.body_cards) <= 1:
            self.m_err.text = "Il faut au moins un corps."
            return
        self.body_cards.remove(card)
        self.m_bodies_box.remove_widget(card)
        self._sync_multi_indices()

    def _sync_multi_indices(self):
        for i, c in enumerate(self.body_cards, start=1):
            c.set_index(i)
        if self.m_target_idx_spin:
            opts = [f"Corps #{i}" for i in range(1, len(self.body_cards) + 1)]
            prev = self.m_target_idx_spin.text
            self.m_target_idx_spin.values = tuple(opts)
            if prev not in opts:
                self.m_target_idx_spin.text = opts[0]

    def _run_multi_inverse(self, target_var):
        self.m_err.text = ""
        self.m_out_box.clear_widgets()
        try:
            if self.m_teq_row.is_empty():
                raise ValueError("Indiquez la température finale d'équilibre θ_f.")
            teq = parse_num(self.m_teq_row.inp.text)

            target_idx = 1
            if self.m_target_idx_spin:
                target_idx = int(self.m_target_idx_spin.text.replace("Corps #", ""))

            bodies = []
            for i, c in enumerate(self.body_cards, start=1):
                allow = {target_var} if (target_var not in ("C_cal", "mu", "Q_final") and i == target_idx) else set()
                bodies.append(c.parse_body(i, allow_missing=allow))

            c_cal = None if target_var in ("C_cal", "mu") else (self.m_ccal_row.get_si() or 0.0)
            if self.m_tcal_row.inp.text.strip():
                t_cal = parse_num(self.m_tcal_row.inp.text)
            else:
                first_ti = next((b["theta_i"] for b in bodies if b["theta_i"] is not None), teq)
                t_cal = first_ti

            q_ext = 0.0
            if self.m_qext_row.inp.text.strip():
                q_ext = parse_num(self.m_qext_row.inp.text)
                if self.m_qext_row.spin:
                    q_ext *= dict(UNIT_OPTIONS["energy"])[self.m_qext_row.spin.text]

            ans = solve_multi_body_unknown(
                target_var, bodies, target_idx,
                C_cal=c_cal, theta_cal=t_cal, theta_eq=teq, Q_ext=q_ext
            )
            self._render_unknown_result_card(self.m_out_box, target_var, ans, target_idx)
        except ValueError as exc:
            self.m_err.text = f"Erreur : {exc}"

    def _render_unknown_result_card(self, parent, target_var, val, target_idx):
        if target_var == "Q_final":
            parent.add_widget(lbl("Quantités de chaleur finales :", 15, ACCENT_HOVER, bold=True))
            for item in val["per_body"]:
                q = item["Q"]
                parent.add_widget(KVRow(item["label"], f"{format_val(q)} J ({format_val(q / 1000.0)} kJ)"))
            if val["has_cal"]:
                qc = val["Q_cal"]
                parent.add_widget(KVRow("Calorimètre", f"{format_val(qc)} J ({format_val(qc / 1000.0)} kJ)"))
            qt = val["Q_total"]
            parent.add_widget(KVRow("Somme algébrique Q[sub]total[/sub]",
                                    f"{format_val(qt)} J ({format_val(qt / 1000.0)} kJ)",
                                    bg=CARD_HOVER, border=ACCENT_HOVER, big=True))
            return

        if target_var == "theta_i":
            label_res = f"Température initiale θ[sub]i[/sub] (Corps #{target_idx})"
            txt_res = format_temp(val)
        elif target_var == "mass":
            label_res = f"Masse recherchée (Corps #{target_idx})"
            txt_res = f"{format_val(val * 1000)} g ({format_val(val)} kg)"
        elif target_var == "c":
            label_res = f"Chaleur massique c (Corps #{target_idx})"
            txt_res = f"{format_val(val)} J/(kg·K) ({format_val(val / 1000)} J/(g·K))"
        elif target_var == "C_cal":
            label_res = "Capacité calorifique du calorimètre C[sub]cal[/sub]"
            txt_res = f"{format_val(val)} J/K (μ = {format_val((val / C_EAU_J_KG) * 1000)} g d'eau)"
        elif target_var == "mu":
            label_res = "Valeur en eau du calorimètre μ"
            txt_res = f"{format_val(val * 1000)} g d'eau ({format_val(val)} kg | C[sub]cal[/sub] = {format_val(val * C_EAU_J_KG)} J/K)"
        elif target_var == "Lf":
            label_res = f"Chaleur latente de fusion L[sub]f[/sub] (Corps #{target_idx})"
            txt_res = f"{format_val(val)} J/kg ({format_val(val / 1000)} kJ/kg)"
        else:
            label_res = f"Chaleur latente de vaporisation L[sub]v[/sub] (Corps #{target_idx})"
            txt_res = f"{format_val(val)} J/kg ({format_val(val / 1000)} kJ/kg)"

        parent.add_widget(KVRow(label_res, txt_res, bg=CARD_HOVER,
                                border=ACCENT_HOVER, big=True))


if __name__ == "__main__":
    CalorimetrieApp().run()