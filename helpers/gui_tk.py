import os
import re
import sys
import tempfile
from pathlib import Path
from datetime import date, datetime

import webbrowser
from urllib.parse import quote

import tkinter as tk
from tkinter import ttk, messagebox

from data.dates import (
    compute_effective_date,
    compute_maturity_date,
)
from helpers.floating_leg_info import allowed_payment_periods
from generate_ts import generate_doc
from helpers.input import get_data
from helpers.dataloader import build_payload
from data.dropdown_sources import get_underlying_options, get_underlyings_by_label
from data.sql import fetch_holidays_for_product

from data.dropdown_static import (
    CURRENCIES,
    COUNTERPARTY_A,
    COUNTERPARTY_B,
    MEMORY_OPTIONS,
    MATURITY,
    COUPON_PERIODS,
    FLOATING_RATES,
    PAYMENT_PERIODS,
)

# -------------------------
# Helpers
# -------------------------

def _today_str():
    d = date.today()
    return f"{d.day:02d} {d.strftime('%B %Y')}"

def _is_compounding_rate(rate: str) -> bool:
    """
    EURIBOR = non-compounding -> normal template
    Overnight rates (SOFR/SONIA/ESTR) = compounding -> compounding template
    """
    r = (rate or "").upper()
    if "EURIBOR" in r:
        return False
    if any(x in r for x in ("SOFR", "SONIA", "ESTR", "€STR", "ESTR")):
        return True
    return False  # default: treat unknown as non-compounding

def _safe_filename(s: str) -> str:
    s = re.sub(r'[<>:"/\\|?*]', "-", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:150]

def _temp_docx_path(title: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = _safe_filename(title or "TermSheet")
    temp_dir = Path(tempfile.gettempdir())
    return str(temp_dir / f"{name} - {stamp}.docx")

def make_searchable_combobox(cb: ttk.Combobox, full_values):
    full_values = list(full_values)
    cb._full_values = full_values
    cb.configure(values=full_values)
    cb.configure(state="normal")  # must be editable to keep typing

    popup = {"win": None, "lb": None}

    def _close_popup():
        if popup["win"] is not None:
            try:
                popup["win"].destroy()
            except tk.TclError:
                pass
        popup["win"] = None
        popup["lb"] = None

    def _open_popup(items):
        _close_popup()
        if not items:
            return

        win = tk.Toplevel(cb)
        win.wm_overrideredirect(True)
        win.attributes("-topmost", True)

        x = cb.winfo_rootx()
        y = cb.winfo_rooty() + cb.winfo_height()
        w = cb.winfo_width()
        win.geometry(f"{w}x200+{x}+{y}")

        lb = tk.Listbox(win, activestyle="none")
        lb.pack(fill="both", expand=True)

        for it in items[:200]:
            lb.insert("end", it)

        popup["win"] = win
        popup["lb"] = lb

        def _choose(_event=None):
            sel = lb.curselection()
            if not sel:
                return
            cb.set(lb.get(sel[0]))
            _close_popup()
            cb.event_generate("<<ComboboxSelected>>")

        lb.bind("<ButtonRelease-1>", _choose)
        lb.bind("<Return>", _choose)
        lb.bind("<Escape>", lambda e: (_close_popup(), "break"))

        # keep typing in combobox; don't steal focus
        cb.focus_set()

    def _filter(_event=None):
        typed = cb.get()

        # remember cursor so typing stays smooth
        try:
            cursor = cb.index(tk.INSERT)
        except tk.TclError:
            cursor = len(typed)

        if not typed:
            filtered = cb._full_values
        else:
            t = typed.lower()
            filtered = [v for v in cb._full_values if t in str(v).lower()]

        _open_popup(filtered)

        # restore cursor position
        try:
            cb.icursor(cursor)
        except tk.TclError:
            pass

    def _on_down(_event=None):
        # if popup open, move selection down
        if popup["lb"] is not None:
            lb = popup["lb"]
            n = lb.size()
            if n:
                cur = lb.curselection()
                idx = (cur[0] + 1) if cur else 0
                idx = min(idx, n - 1)
                lb.selection_clear(0, "end")
                lb.selection_set(idx)
                lb.activate(idx)
                lb.see(idx)
            return "break"

    def _on_up(_event=None):
        if popup["lb"] is not None:
            lb = popup["lb"]
            n = lb.size()
            if n:
                cur = lb.curselection()
                idx = (cur[0] - 1) if cur else 0
                idx = max(idx, 0)
                lb.selection_clear(0, "end")
                lb.selection_set(idx)
                lb.activate(idx)
                lb.see(idx)
            return "break"

    def _on_enter(_event=None):
        if popup["lb"] is not None:
            lb = popup["lb"]
            cur = lb.curselection()
            if cur:
                cb.set(lb.get(cur[0]))
                _close_popup()
                cb.event_generate("<<ComboboxSelected>>")
                return "break"
        _close_popup()

    def _on_escape(_event=None):
        _close_popup()
        return "break"

    def _on_focus_out(_event=None):
        cb.after(100, _close_popup)

    cb.bind("<KeyRelease>", _filter)
    cb.bind("<Down>", _on_down)
    cb.bind("<Up>", _on_up)
    cb.bind("<Return>", _on_enter)
    cb.bind("<Escape>", _on_escape)
    cb.bind("<FocusOut>", _on_focus_out)

# -------------------------
# Config
# -------------------------


BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))

TEMPLATE_PATH_NON_COMPOUNDING = BASE_DIR / "templates_assets" / "ts_swap_template_v1.docx"
TEMPLATE_PATH_COMPOUNDING = BASE_DIR / "templates_assets" / "ts_swap_template_v1 - Compounding.docx"

if not TEMPLATE_PATH_NON_COMPOUNDING.exists():
    raise FileNotFoundError(f"Template not found: {TEMPLATE_PATH_NON_COMPOUNDING}")

if not TEMPLATE_PATH_COMPOUNDING.exists():
    raise FileNotFoundError(f"Template not found: {TEMPLATE_PATH_COMPOUNDING}")


FIELDS = [
    ("settlement_currency", "Settlement currency"),
    ("notional_amount", "Notional amount"),
    ("counterparty_a", "Counterparty A"),
    ("counterparty_b", "Counterparty B"),
    ("maturity", "Maturity"),
    ("trade_date", "Trade date"),
    ("strike_date", "Strike date"),
    ("effective_date", "Effective date"),
    ("maturity_date", "Maturity date"),
    ("memory", "Memory"),
    ("obs_shift", "Observation shift"),
    ("offset_t", "Offset T+"),
    ("floating_rate", "Floating rate"),
    ("floating_payment_period", "Floating payment period"),
    ("spread", "Spread (bps)"),
    ("conditional_coupon", "Conditional coupon"),
    ("upfront", "Upfront (%)"),
    ("period", "Period"),
    ("trigger_level", "Trigger level"),
    ("coupon_barrier", "Coupon barrier"),
    ("redemption_barrier", "Redemption barrier"),
    ("underlyings", "Underlyings"),
]

DROPDOWN_FIELDS = {
    "settlement_currency": CURRENCIES,
    "counterparty_a": COUNTERPARTY_A,
    "counterparty_b": COUNTERPARTY_B,
    "memory": MEMORY_OPTIONS,
    "floating_payment_period": PAYMENT_PERIODS,
    "maturity": MATURITY,
    "floating_rate": FLOATING_RATES,
    "period": [p[0] for p in COUPON_PERIODS],
    "underlyings": [],
    # underlyings loaded lazily
}
REQUIRED_FIELDS = [
    "settlement_currency",
    "notional_amount",
    "counterparty_a",
    "counterparty_b",
    "trade_date",
    "strike_date",
    "maturity",
    "floating_rate",
    "floating_payment_period",
    "underlyings",
]
SECTIONS = [
    ("Deal", [
        ["settlement_currency", "notional_amount"],
        ["counterparty_a"],
        ["counterparty_b"],
        ["upfront"],
    ]),
    ("Dates", [
        ["trade_date",   "strike_date"],
        ["offset_t",     "effective_date"],
        ["maturity",     "maturity_date"],
    ]),
    ("Rates", [
        ["floating_rate",           "floating_payment_period"],
        ["spread",                  "obs_shift"],
    ]),
    ("Product", [
        ["memory",              "trigger_level"],
        ["period",              "coupon_barrier"],
        ["conditional_coupon",  "redemption_barrier"],
    ]),
    ("Underlyings", [
        ["underlyings"],
    ]),
]

LABEL_BY_KEY = dict(FIELDS)

# -------------------------
# Scrollable frame helper
# -------------------------

class ScrollableFrame(ttk.Frame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vsb.set)

        self.vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.content = ttk.Frame(self.canvas)
        self.window_id = self.canvas.create_window((0, 0), window=self.content, anchor="nw")

        self.content.bind("<Configure>", self._on_configure)
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_resize(self, event):
        self.canvas.itemconfigure(self.window_id, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

# -------------------------
# GUI
# -------------------------

class TermSheetGUI(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Term Sheet Generator — TS Swap")
        self.geometry("900x680")
        self.minsize(860, 600)

        self._init_styles()

        self.vars = {key: tk.StringVar() for key, _ in FIELDS}
        self._underlying_holidays: list[str] = []

        defaults = get_data()
        for key, _ in FIELDS:
            self.vars[key].set(defaults.get(key, ""))

        if not self.vars["trade_date"].get().strip():
            self.vars["trade_date"].set(_today_str())
        if not self.vars["strike_date"].get().strip():
            self.vars["strike_date"].set(_today_str())
        if not self.vars["offset_t"].get().strip():
            self.vars["offset_t"].set("5")
        if not self.vars["trigger_level"].get().strip():
            self.vars["trigger_level"].set("100")

        self._build()
        for w in self._widgets.values():
            if isinstance(w, ttk.Combobox):
                make_searchable_combobox(w, w["values"])
        # Lazy load underlyings (DB call happens HERE)
        u_cb = self._widgets.get("underlyings")
        if u_cb:
            opts = get_underlying_options()
            u_cb.configure(values=opts)
            make_searchable_combobox(u_cb, opts)

        self.vars["floating_rate"].trace_add("write", self._update_payment_periods)
        self.vars["floating_rate"].trace_add("write", self._update_obs_shift)
        self.vars["strike_date"].trace_add("write", self._recalc_dates)
        self.vars["offset_t"].trace_add("write", self._recalc_dates)
        self.vars["maturity"].trace_add("write", self._recalc_dates)
        self.vars["underlyings"].trace_add("write", self._update_holidays)

        self._recalc_dates()
        self._update_obs_shift()

    def _init_styles(self):
        style = ttk.Style(self)
        style.configure("Primary.TButton", font=("Segoe UI", 11, "bold"), padding=(18, 10))
        style.configure("Secondary.TButton", font=("Segoe UI", 10), padding=(14, 8))
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))

    def _build(self):
        outer = ttk.Frame(self, padding=14)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="OTC Term Sheet Generator", style="Header.TLabel").pack(anchor="w")

        self.scroll = ScrollableFrame(outer)
        self.scroll.pack(fill="both", expand=True)

        bottom = ttk.Frame(outer)
        bottom.pack(fill="x", pady=(12, 0))

        ttk.Button(bottom, text="Reset defaults", style="Secondary.TButton", command=self.on_reset).pack(side="left")

        ttk.Button(bottom, text="Report a bug", style="Secondary.TButton", command=self.on_report_bug).pack(
            side="right", padx=(0, 10))

        ttk.Button(bottom, text="Generate TS", style="Primary.TButton", command=self.on_generate).pack(side="right")

        self.status = tk.StringVar(value="Ready.")
        ttk.Label(outer, textvariable=self.status).pack(anchor="w", pady=(10, 0))

        self._widgets = {}

        for section_title, rows in SECTIONS:
            lf = ttk.LabelFrame(self.scroll.content, text=section_title, padding=(12, 8))
            lf.pack(fill="x", padx=10, pady=6)
            # widget columns expand; label columns are fixed-width
            lf.columnconfigure(1, weight=1)
            lf.columnconfigure(3, weight=1)

            for row_idx, row_keys in enumerate(rows):
                paired = len(row_keys) == 2
                w_width = 20 if paired else 42

                for col_pos, key in enumerate(row_keys):
                    lbl_col = col_pos * 2
                    wdg_col = col_pos * 2 + 1
                    lbl_padx = (18, 6) if col_pos > 0 else (0, 6)

                    ttk.Label(lf, text=LABEL_BY_KEY[key]).grid(
                        row=row_idx, column=lbl_col, sticky="w",
                        padx=lbl_padx, pady=3,
                    )

                    if key in DROPDOWN_FIELDS:
                        w = ttk.Combobox(lf, textvariable=self.vars[key],
                                         values=DROPDOWN_FIELDS[key], width=w_width)
                    else:
                        w = ttk.Entry(lf, textvariable=self.vars[key], width=w_width + 2)

                    if key in ("effective_date", "maturity_date"):
                        w.configure(state="readonly")

                    w.grid(row=row_idx, column=wdg_col, sticky="ew", pady=3, padx=(0, 4))
                    self._widgets[key] = w

                    if key == "notional_amount":
                        w.bind("<FocusOut>", lambda e: self.vars["notional_amount"].set(
                            f"{int(''.join(c for c in self.vars['notional_amount'].get() if c.isdigit())):,}"
                            if self.vars["notional_amount"].get().strip() else ""
                        ))

    def _collect_overrides(self):
        return {k: self.vars[k].get().strip() for k, _ in FIELDS}

    def _missing_required_fields(self):
        missing = []
        for key in REQUIRED_FIELDS:
            val = self.vars[key].get().strip()
            if not val:
                missing.append(LABEL_BY_KEY.get(key, key))
        return missing

    def _recalc_dates(self, *_):
        strike = self.vars["strike_date"].get().strip()
        maturity = self.vars["maturity"].get().strip()

        try:
            offset = int(self.vars["offset_t"].get() or 5)
        except ValueError:
            offset = 5

        if not strike:
            return

        h = self._underlying_holidays
        eff = compute_effective_date(strike, offset_bd=offset, holidays=h)
        self.vars["effective_date"].set(eff)

        if maturity:
            self.vars["maturity_date"].set(compute_maturity_date(eff, maturity, holidays=h))

    def _update_holidays(self, *_):
        label = self.vars["underlyings"].get().strip()
        if not label:
            self._underlying_holidays = []
            self._recalc_dates()
            return
        try:
            by_label = get_underlyings_by_label()
            u = by_label.get(label)
            if u is None:
                self._underlying_holidays = []
            elif u["kind"] == "FUND":
                self._underlying_holidays = fetch_holidays_for_product(fund_id=u["id"])
            elif u["kind"] == "BASKET":
                self._underlying_holidays = fetch_holidays_for_product(basket_id=u["id"])
            else:
                self._underlying_holidays = []
        except Exception:
            self._underlying_holidays = []
        self._recalc_dates()


    def on_report_bug(self):
        to = "j.brakel@vanlanschotkempen.com"
        subject = "Bug Report"

        body = (
            "Hi Jasper,\n\n"
            "I encountered a bug in the TS Swap Generator.\n\n"
            "Please fix:\n\n"
            "Thanks!"
        )

        url = f"mailto:{to}?subject={quote(subject)}&body={quote(body)}"
        webbrowser.open(url)


    def on_reset(self):
        defaults = get_data()
        for key, _ in FIELDS:
            self.vars[key].set(defaults.get(key, ""))
        self.vars["trade_date"].set(_today_str())
        self.vars["strike_date"].set(_today_str())
        self.vars["offset_t"].set("5")
        self.vars["trigger_level"].set("100%")
        self._recalc_dates()
        self.status.set("Reset to defaults.")

    def _update_payment_periods(self, *_):
        rate = self.vars["floating_rate"].get()
        periods = allowed_payment_periods(rate)
        cb = self._widgets.get("floating_payment_period")
        if cb:
            cb.configure(values=periods)
            if self.vars["floating_payment_period"].get() not in periods:
                self.vars["floating_payment_period"].set(periods[0] if len(periods) == 1 else "")

    def _update_obs_shift(self, *_):
        rate = (self.vars["floating_rate"].get() or "").upper()

        w = self._widgets.get("obs_shift")
        if not w:
            return

        if "EURIBOR" in rate:
            # blank + lock
            self.vars["obs_shift"].set("")
            w.configure(state="disabled")
        else:
            # unlock (and optionally set default)
            w.configure(state="normal")
            if not self.vars["obs_shift"].get().strip():
                self.vars["obs_shift"].set("5")

    def on_generate(self):
        missing = self._missing_required_fields()
        if missing:
            messagebox.showwarning(
                "Missing required fields",
                "Please fill in the following required fields:\n\n"
                + "\n".join(f"• {m}" for m in missing)
            )
            return
        overrides = self._collect_overrides()
        data = build_payload(overrides)

        path = _temp_docx_path(data.get("title"))
        try:

            rate = self.vars["floating_rate"].get()
            template = TEMPLATE_PATH_COMPOUNDING if _is_compounding_rate(rate) else TEMPLATE_PATH_NON_COMPOUNDING
            # in gui_tk.py, inside on_generate()


            generate_doc(template, path, data)

            self.status.set("Document generated. Click OK to open.")
            messagebox.showinfo("Done", "Document generated successfully.\n\nClick OK to open it.")
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("Generation error", str(e))


if __name__ == "__main__":
    TermSheetGUI().mainloop()