"""Presentation helpers for the CardVision frontend.

Everything visual lives here so ``app.py`` stays focused on flow/state:
  * inject_css            - one big <style> block (theme, panels, card, badges)
  * detect_brand          - guess Visa/Mastercard/Amex/... from the digits
  * format_card_number    - group/mask digits for the on-card display
  * luhn_valid            - Luhn checksum
  * expiry_status         - empty / invalid / expired / valid
  * render_card           - the live credit-card visual (HTML/CSS)
  * render_card_from_fields / render_status / number_badges / expiry_badge
"""
from __future__ import annotations

import datetime as _dt
import html
import re

REQUIRED_FIELDS = ("card_number", "card_holder", "expiry")

# --------------------------------------------------------------------------- #
# Validation / formatting helpers
# --------------------------------------------------------------------------- #
def digits_only(text: str) -> str:
    return re.sub(r"\D", "", text or "")


def detect_brand(number: str):
    """Return (brand_key, brand_label) from a digit string."""
    d = digits_only(number)
    if d.startswith("4"):
        return "visa", "VISA"
    if d[:2] in ("34", "37"):
        return "amex", "AMEX"
    if (d[:2] in {str(n) for n in range(51, 56)}) or (
        d[:4].isdigit() and 2221 <= int(d[:4] or 0) <= 2720
    ):
        return "mastercard", "Mastercard"
    if d.startswith("6011") or d.startswith("65") or (
        d[:3].isdigit() and 644 <= int(d[:3] or 0) <= 649
    ):
        return "discover", "Discover"
    return "unknown", "CARD"


def _group(s: str, sizes):
    out, i = [], 0
    for n in sizes:
        if i >= len(s):
            break
        out.append(s[i:i + n])
        i += n
    if i < len(s):
        out.append(s[i:])
    return " ".join(out)


def format_card_number(number: str, brand_key: str, mask: bool = False) -> str:
    d = digits_only(number)
    if not d:
        return "•••• •••• •••• ••••"
    if mask and len(d) > 8:
        d = d[:4] + "•" * (len(d) - 8) + d[-4:]
    sizes = [4, 6, 5] if brand_key == "amex" else [4, 4, 4, 4, 3]
    return _group(d, sizes)


def luhn_valid(number: str) -> bool:
    d = digits_only(number)
    if len(d) < 12:
        return False
    total, alt = 0, False
    for ch in reversed(d):
        n = int(ch)
        if alt:
            n *= 2
            if n > 9:
                n -= 9
        total += n
        alt = not alt
    return total % 10 == 0


def expiry_status(expiry: str) -> str:
    s = (expiry or "").strip()
    if not s:
        return "empty"
    d = digits_only(s)
    if len(d) < 3:
        return "invalid"
    mm = int(d[:2])
    rest = d[2:]
    if len(rest) == 2:
        yy = 2000 + int(rest)
    elif len(rest) == 4:
        yy = int(rest)
    else:
        return "invalid"
    if not 1 <= mm <= 12:
        return "invalid"
    today = _dt.date.today()
    return "expired" if (yy, mm) < (today.year, today.month) else "valid"


# --------------------------------------------------------------------------- #
# HTML fragments
# --------------------------------------------------------------------------- #
def render_card(number: str, holder: str, expiry: str, mask: bool = False) -> str:
    brand_key, brand_label = detect_brand(number)
    num = format_card_number(number, brand_key, mask)
    holder_disp = html.escape((holder or "YOUR NAME").upper()[:24])
    expiry_disp = html.escape(expiry.strip() or "MM/YY")
    return f"""
    <div class="cc-card cc-{brand_key}">
      <div class="cc-shine"></div>
      <div class="cc-row cc-top">
        <div class="cc-chip"></div>
        <div class="cc-brand">{html.escape(brand_label)}</div>
      </div>
      <div class="cc-number">{html.escape(num)}</div>
      <div class="cc-row cc-bottom">
        <div class="cc-group">
          <div class="cc-label">Card Holder</div>
          <div class="cc-value">{holder_disp}</div>
        </div>
        <div class="cc-group cc-exp">
          <div class="cc-label">Expires</div>
          <div class="cc-value">{expiry_disp}</div>
        </div>
      </div>
    </div>"""


def render_card_from_fields(fields: dict, mask: bool = False) -> str:
    g = lambda k: fields.get(k, {}).get("value", "")
    return render_card(g("card_number"), g("card_holder"), g("expiry"), mask)


def render_status(fields: dict, message: str) -> str:
    labels = [("card_number", "Card Number"), ("card_holder", "Card Holder"), ("expiry", "Expiry")]
    rows = []
    for key, label in labels:
        got = key in fields
        icon = "✓" if got else "○"
        cls = "ok" if got else "wait"
        val = html.escape(fields.get(key, {}).get("value", "")) if got else ""
        rows.append(
            f'<div class="cv-check cv-{cls}"><span class="cv-ic">{icon}</span>'
            f'<span class="cv-name">{label}</span><span class="cv-val">{val}</span></div>'
        )
    captured = sum(1 for k in REQUIRED_FIELDS if k in fields)
    pct = int(captured / len(REQUIRED_FIELDS) * 100)
    return (
        f'<div class="cv-status"><div class="cv-status-msg">{html.escape(message)}</div>'
        + "".join(rows)
        + f'<div class="cv-bar"><div class="cv-bar-fill" style="width:{pct}%"></div></div>'
        f'<div class="cv-count">{captured}/3 fields captured</div></div>'
    )


def number_badges(number: str) -> str:
    d = digits_only(number)
    brand_key, brand_label = detect_brand(number)
    pills = [f'<span class="cv-badge cv-brand-{brand_key}">{html.escape(brand_label)}</span>']
    if len(d) >= 12:
        if luhn_valid(d):
            pills.append('<span class="cv-badge cv-ok">✓ Luhn valid</span>')
        else:
            pills.append('<span class="cv-badge cv-bad">✗ Luhn failed</span>')
    if d:
        pills.append(f'<span class="cv-badge cv-muted">{len(d)} digits</span>')
    return '<div class="cv-badges">' + "".join(pills) + "</div>"


def expiry_badge(expiry: str) -> str:
    state = expiry_status(expiry)
    m = {
        "valid": ("cv-ok", "✓ Valid"),
        "expired": ("cv-bad", "✗ Expired"),
        "invalid": ("cv-bad", "✗ Invalid format"),
        "empty": ("cv-muted", "MM/YY"),
    }
    cls, txt = m[state]
    return f'<div class="cv-badges"><span class="cv-badge {cls}">{txt}</span></div>'


def idle_preview(fields: dict | None = None) -> str:
    captured = sum(1 for k in REQUIRED_FIELDS if (fields or {}).get(k))
    if captured:
        tip = f"Last extraction got {captured}/3 fields — upload again or edit manually."
    else:
        tip = "Upload a card image, then press <b>Extract fields</b>."
    return (
        '<div class="cv-preview-idle"><div class="cv-preview-icon">📤</div>'
        f'<div class="cv-preview-text">{tip}</div></div>'
    )


# --------------------------------------------------------------------------- #
# Theme
# --------------------------------------------------------------------------- #
def inject_css() -> str:
    return """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

:root{
  --bg:#0a0e1a; --panel:rgba(255,255,255,.045); --panel-br:rgba(255,255,255,.09);
  --txt:#e9edf6; --muted:#8b93a7; --accent:#6d8bff; --accent2:#22d3a6;
  --ok:#22d3a6; --bad:#ff6b81;
}
.stApp{
  background:
    radial-gradient(900px 500px at 12% -8%, rgba(109,139,255,.18), transparent 60%),
    radial-gradient(820px 480px at 100% 0%, rgba(34,211,166,.13), transparent 55%),
    linear-gradient(180deg,#0a0e1a 0%,#0b1020 100%);
  color:var(--txt);
  font-family:'Inter',system-ui,sans-serif;
}
#MainMenu, footer, header{visibility:hidden;}
.block-container{padding-top:2.2rem; max-width:1180px;}

/* hero */
.cv-hero{margin-bottom:1.4rem;}
.cv-hero-badge{
  display:inline-block; font-size:.72rem; font-weight:700; letter-spacing:.14em;
  color:var(--accent2); background:rgba(34,211,166,.12);
  border:1px solid rgba(34,211,166,.3); padding:.28rem .7rem; border-radius:999px;
}
.cv-hero-title{
  font-size:3rem; font-weight:800; line-height:1.05; margin:.5rem 0 .2rem;
  background:linear-gradient(92deg,#fff 10%,#9bb0ff 55%,#22d3a6 100%);
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent;
}
.cv-hero-sub{color:var(--muted); font-size:1.02rem; max-width:680px; margin:0;}

.cv-panel-title{
  font-weight:700; font-size:.78rem; letter-spacing:.16em; text-transform:uppercase;
  color:var(--muted); margin:.2rem 0 .8rem;
}

/* credit card visual */
.cc-card{
  position:relative; width:100%; aspect-ratio:1.586/1; border-radius:18px; overflow:hidden;
  padding:7% 7.5%; color:#fff; box-shadow:0 24px 50px -20px rgba(0,0,0,.7), inset 0 1px 0 rgba(255,255,255,.16);
  display:flex; flex-direction:column; justify-content:space-between;
  background:linear-gradient(135deg,#3a4a6b,#1c2438); transition:background .5s ease;
}
.cc-unknown{background:linear-gradient(135deg,#4a4f73,#23263b);}
.cc-visa{background:linear-gradient(135deg,#1a2a6c,#2a5298 60%,#1f6fb2);}
.cc-mastercard{background:linear-gradient(135deg,#3a1c1c,#7a2b2b 55%,#c0392b);}
.cc-amex{background:linear-gradient(135deg,#0e6e6e,#16a085 60%,#1f8fb2);}
.cc-discover{background:linear-gradient(135deg,#5a3a12,#e08a1e 70%,#f0a13a);}
.cc-shine{
  position:absolute; inset:0; pointer-events:none;
  background:linear-gradient(120deg,transparent 30%,rgba(255,255,255,.22) 48%,transparent 60%);
  transform:translateX(-30%); animation:cc-sheen 6s ease-in-out infinite;
}
@keyframes cc-sheen{0%,70%{transform:translateX(-60%);}100%{transform:translateX(140%);}}
.cc-row{display:flex; justify-content:space-between; align-items:center; z-index:1;}
.cc-chip{
  width:46px; height:34px; border-radius:7px;
  background:linear-gradient(135deg,#f7e7a6,#d4af37 55%,#b8860b);
  box-shadow:inset 0 0 0 1px rgba(0,0,0,.18), inset 0 -4px 8px rgba(0,0,0,.2);
}
.cc-brand{font-weight:800; font-size:1.25rem; font-style:italic; letter-spacing:.04em; text-shadow:0 1px 3px rgba(0,0,0,.4);}
.cc-number{
  z-index:1; font-family:'JetBrains Mono',monospace; font-weight:700;
  font-size:clamp(1.05rem,3.1vw,1.7rem); letter-spacing:.08em; text-shadow:0 2px 6px rgba(0,0,0,.45);
}
.cc-label{font-size:.6rem; letter-spacing:.12em; text-transform:uppercase; opacity:.7;}
.cc-value{font-family:'JetBrains Mono',monospace; font-weight:600; font-size:.98rem; margin-top:2px;}
.cc-exp{text-align:right;}

/* live preview / status */
.cv-preview-idle{
  margin-top:1rem; border:1.5px dashed var(--panel-br); border-radius:16px;
  background:var(--panel); padding:2.2rem 1rem; text-align:center;
}
.cv-preview-icon{font-size:2.4rem; opacity:.85;}
.cv-preview-text{color:var(--muted); margin-top:.5rem;}
.cv-status{
  margin-top:1rem; background:var(--panel); border:1px solid var(--panel-br);
  border-radius:16px; padding:1rem 1.1rem;
}
.cv-status-msg{font-weight:600; margin-bottom:.7rem;}
.cv-check{display:flex; align-items:center; gap:.6rem; padding:.34rem 0; font-size:.92rem;}
.cv-check .cv-ic{width:1.3rem; text-align:center; font-weight:800;}
.cv-check .cv-name{color:var(--muted);}
.cv-check .cv-val{margin-left:auto; font-family:'JetBrains Mono',monospace; color:var(--txt);}
.cv-ok .cv-ic{color:var(--ok);} .cv-wait .cv-ic{color:var(--muted);}
.cv-bar{height:7px; border-radius:999px; background:rgba(255,255,255,.08); margin-top:.7rem; overflow:hidden;}
.cv-bar-fill{height:100%; border-radius:999px; background:linear-gradient(90deg,var(--accent),var(--accent2)); transition:width .35s ease;}
.cv-count{font-size:.74rem; color:var(--muted); margin-top:.4rem; text-align:right;}

/* badges */
.cv-badges{display:flex; flex-wrap:wrap; gap:.4rem; margin:-.4rem 0 .9rem;}
.cv-badge{font-size:.72rem; font-weight:600; padding:.2rem .55rem; border-radius:999px; border:1px solid transparent;}
.cv-ok{color:var(--ok); background:rgba(34,211,166,.12); border-color:rgba(34,211,166,.3);}
.cv-bad{color:var(--bad); background:rgba(255,107,129,.12); border-color:rgba(255,107,129,.3);}
.cv-muted{color:var(--muted); background:rgba(255,255,255,.06); border-color:var(--panel-br);}
.cv-brand-visa{color:#9bc0ff; background:rgba(42,82,152,.25); border-color:rgba(42,82,152,.5);}
.cv-brand-mastercard{color:#ff9a8a; background:rgba(192,57,43,.2); border-color:rgba(192,57,43,.45);}
.cv-brand-amex{color:#7fe3d6; background:rgba(22,160,133,.2); border-color:rgba(22,160,133,.45);}
.cv-brand-discover{color:#f3c27a; background:rgba(224,138,30,.2); border-color:rgba(224,138,30,.45);}
.cv-brand-unknown{color:var(--muted); background:rgba(255,255,255,.06); border-color:var(--panel-br);}

/* inputs + buttons */
.stTextInput input{
  background:#ffffff!important; color:#000000!important;
  border:1px solid var(--panel-br)!important; border-radius:11px!important;
  font-family:'JetBrains Mono',monospace!important;
}
.stTextInput input::placeholder{color:#8a8a8a!important;}
.stTextInput input:focus{border-color:var(--accent)!important; box-shadow:0 0 0 2px rgba(109,139,255,.25)!important;}
.stButton>button{
  border-radius:11px; font-weight:700; border:1px solid var(--panel-br);
  background:var(--panel); color:var(--txt); transition:transform .12s ease, box-shadow .2s ease;
}
.stButton>button:hover{transform:translateY(-1px);}
.stButton>button[kind="primary"]{
  background:linear-gradient(92deg,var(--accent),#7c5cff); border:none;
  box-shadow:0 10px 24px -10px rgba(109,139,255,.8);
}
</style>
"""
