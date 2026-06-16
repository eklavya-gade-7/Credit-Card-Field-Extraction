"""CardVision - Streamlit frontend (image-upload mode).

Run:  streamlit run frontend/app.py

Flow:
  * Upload a photo of a card's front.
  * It's sent to the FastAPI backend (/extract), which runs YOLO (locate the
    card + fields) + PaddleOCR + cleaning and returns {card_number, card_holder, expiry}.
  * The values populate the form and the on-card visual.
"""
from __future__ import annotations

import streamlit as st

import ui
from scanner import REQUIRED_FIELDS, check_health, extract_image

st.set_page_config(page_title="CardVision — Card Reader", page_icon="💳", layout="wide")
st.markdown(ui.inject_css(), unsafe_allow_html=True)

# --- session state ---------------------------------------------------------
for key, val in {"card_number": "", "card_holder": "", "expiry": ""}.items():
    st.session_state.setdefault(key, val)

# Apply extracted values BEFORE the input widgets are instantiated.
if "_scan_result" in st.session_state:
    result = st.session_state.pop("_scan_result")
    for key in REQUIRED_FIELDS:
        if result.get(key):
            st.session_state[key] = result[key]
    captured = sum(1 for k in REQUIRED_FIELDS if result.get(k))
    st.toast(f"Extracted {captured}/3 fields.", icon="✅")
if "_scan_error" in st.session_state:
    st.toast(st.session_state.pop("_scan_error"), icon="⚠️")

# --- sidebar ---------------------------------------------------------------
with st.sidebar:
    st.markdown("## 💳 CardVision")
    st.caption("Credit-card field extractor")
    st.markdown("### ⚙️ Settings")
    mask = st.toggle("Mask card number", value=False, help="Show only the first and last 4 digits.")
    backend_url = st.text_input("Backend URL", "http://localhost:8000")

    healthy = check_health(backend_url)
    st.markdown(f"**Backend:** {'🟢 reachable' if healthy else '🔴 unreachable'}")

    st.divider()
    if st.button("🧹 Clear fields", use_container_width=True):
        for key in REQUIRED_FIELDS:
            st.session_state[key] = ""
        st.rerun()

# --- hero ------------------------------------------------------------------
st.markdown(
    """
    <div class="cv-hero">
      <span class="cv-hero-badge">● OCR PIPELINE</span>
      <h1 class="cv-hero-title">CardVision</h1>
      <p class="cv-hero-sub">Upload a photo of a card's front — a YOLO model locates the fields,
      PaddleOCR reads them, and the values drop into the form automatically.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

left, right = st.columns([1.0, 1.0], gap="large")

# --- left: upload + preview ------------------------------------------------
with left:
    st.markdown('<div class="cv-panel-title">Upload card image</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader("Card front image", type=["jpg", "jpeg", "png", "webp"],
                                label_visibility="collapsed")
    if uploaded is not None:
        st.image(uploaded, caption=uploaded.name, use_container_width=True)
    else:
        st.markdown(ui.idle_preview(), unsafe_allow_html=True)

    extract_clicked = st.button("🔍 Extract fields", type="primary",
                                use_container_width=True, disabled=uploaded is None)

    have = {k: {"value": st.session_state[k]} for k in REQUIRED_FIELDS if st.session_state[k]}
    msg = "Latest extraction:" if have else "Upload an image, then Extract."
    st.markdown(ui.render_status(have, msg), unsafe_allow_html=True)

# --- right: card visual + form ---------------------------------------------
with right:
    st.markdown('<div class="cv-panel-title">Card details</div>', unsafe_allow_html=True)
    st.markdown(
        ui.render_card(st.session_state.card_number, st.session_state.card_holder,
                       st.session_state.expiry, mask),
        unsafe_allow_html=True,
    )
    st.text_input("Card number", key="card_number", placeholder="4242 4242 4242 4242")
    st.markdown(ui.number_badges(st.session_state.card_number), unsafe_allow_html=True)
    st.text_input("Card holder name", key="card_holder", placeholder="ALEX MORGAN")
    st.text_input("Expiry (MM/YY)", key="expiry", placeholder="08/27")
    st.markdown(ui.expiry_badge(st.session_state.expiry), unsafe_allow_html=True)
    save_clicked = st.button("💾 Save", use_container_width=True)

# --- extract handler -------------------------------------------------------
if extract_clicked and uploaded is not None:
    with st.spinner("Running detection + OCR…"):
        fields = extract_image(
            backend_url, uploaded.getvalue(),
            filename=uploaded.name, content_type=uploaded.type or "image/jpeg",
        )
    if fields:
        st.session_state["_scan_result"] = {k: v["value"] for k, v in fields.items()}
    else:
        st.session_state["_scan_error"] = "No fields extracted — check the image and that the backend is running."
    st.rerun()

# --- save handler ----------------------------------------------------------
if save_clicked:
    problems = []
    if not ui.luhn_valid(st.session_state.card_number):
        problems.append("card number")
    if not st.session_state.card_holder.strip():
        problems.append("card holder")
    if ui.expiry_status(st.session_state.expiry) != "valid":
        problems.append("expiry")

    if problems:
        st.warning("Please fix: " + ", ".join(problems))
    else:
        st.success("Card details validated ✓")
        st.balloons()
        digits = ui.digits_only(st.session_state.card_number)
        st.markdown(
            f"**Saved (demo):** •••• •••• •••• {digits[-4:]} · "
            f"{st.session_state.card_holder.upper()} · {st.session_state.expiry}"
        )

with st.expander("🔒 Handling card data responsibly"):
    st.markdown(
        "- This is a **demo / educational** tool. Don't put real card data through it in production "
        "without proper controls.\n"
        "- **Never store the full PAN or the CVV.** PCI-DSS forbids storing CVV at all.\n"
        "- For real payments, send the number straight to a payment processor to **tokenize** it, "
        "and keep only the token + last 4 digits.\n"
        "- Run the backend over HTTPS and don't log raw card numbers."
    )
