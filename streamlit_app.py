import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timezone, timedelta
import random
import hashlib
import plotly.express as px
from fpdf import FPDF
import json
import base64
import os
import io
import re
import cv2
import tempfile
from PIL import Image
from groq import Groq
from streamlit_calendar import calendar

# --- STREAMLIT UI SETUP ---
st.set_page_config(page_title="PAICHI BUSINESS", layout="wide")

# --- CONFIG ---
WEB_APP_URL = (
    st.secrets.get("WEB_APP_URL")
    or st.secrets.get("FINANCE_FORM_API")
    or st.secrets.get("SHEET_WEB_APP_URL")
    or ""
).strip()

FINANCE_CSV_URL = (st.secrets.get("FINANCE_CSV_URL") or "").strip()
STOCK_CSV_URL = (st.secrets.get("STOCK_CSV_URL") or "").strip()

USER_PINS = {"admin": "1234", "shop1": "1111"}
GROQ_API_KEY = (st.secrets.get("GROQ_API_KEY") or "").strip()

AGENT_MODEL = (st.secrets.get("AGENT_MODEL") or "openai/gpt-oss-120b").strip()

VISION_MODELS = [
    (st.secrets.get("VISION_MODEL") or "").strip(),
    "qwen/qwen3.8-27b",
    "llama-3.2-11b-vision-preview",
    "llama-3.2-90b-vision-preview",
]
VISION_MODELS = [m for m in VISION_MODELS if m]

# --- PREMIUM 3D PURPLE GLASS STYLING ---
st.markdown("""
    <style>
    /* Background Gradient */
    .stApp {
        background: radial-gradient(circle at 10% 10%, #4c1d95 0%, #1e1035 40%, #0f0518 100%) !important;
        color: #ffffff !important;
    }

    /* Sidebar Glassmorphism */
    [data-testid="stSidebar"] {
        background: rgba(30, 16, 53, 0.85) !important;
        backdrop-filter: blur(16px) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.1) !important;
    }

    /* 3D Glossy Purple Buttons */
    div.stButton > button {
        background: linear-gradient(180deg, #a855f7 0%, #6d28d9 100%) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.4) !important;
        border-radius: 12px !important;
        font-weight: 800 !important;
        box-shadow: 0 5px 0 #4c1d95, 0 10px 20px rgba(109, 40, 217, 0.4) !important;
        transition: all 0.15s ease !important;
    }
    div.stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 7px 0 #4c1d95, 0 14px 24px rgba(109, 40, 217, 0.6) !important;
    }
    div.stButton > button:active {
        transform: translateY(3px) !important;
        box-shadow: 0 2px 0 #4c1d95 !important;
    }

    /* Download Buttons Text Color Fix */
    div.stDownloadButton > button {
        background: linear-gradient(180deg, #c084fc 0%, #7e22ce 100%) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.4) !important;
        border-radius: 12px !important;
        font-weight: 800 !important;
        box-shadow: 0 5px 0 #581c87, 0 10px 20px rgba(126, 34, 206, 0.4) !important;
    }
    div.stDownloadButton > button p {
        color: #ffffff !important;
    }

    /* File Uploader Text Color Fix */
    [data-testid="stFileUploader"] section button {
        color: #000000 !important;
        background-color: #ffffff !important;
        border: 1px solid #a855f7 !important;
    }
    [data-testid="stFileUploader"] section div {
        color: #000000 !important;
    }

    /* Neon Glass Metric Cards */
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(76, 29, 149, 0.8) 0%, rgba(30, 16, 53, 0.9) 100%) !important;
        backdrop-filter: blur(12px) !important;
        padding: 20px !important;
        border-radius: 20px !important;
        border: 1px solid rgba(168, 85, 247, 0.4) !important;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.6), inset 0 1px 1px rgba(255, 255, 255, 0.2) !important;
        transform: perspective(1000px) rotateX(2deg);
        transition: all 0.3s ease !important;
    }
    div[data-testid="stMetric"]:hover {
        transform: perspective(1000px) rotateX(0deg) translateY(-5px) !important;
        box-shadow: 0 15px 40px rgba(168, 85, 247, 0.3) !important;
    }
    div[data-testid="stMetric"] label, div[data-testid="stMetric"] div {
        color: #ffffff !important; 
    }

    /* Glowing Hero Banner */
    .banner {
        background: linear-gradient(135deg, rgba(109, 40, 217, 0.6) 0%, rgba(30, 16, 53, 0.9) 100%) !important;
        backdrop-filter: blur(20px) !important;
        padding: 35px !important;
        border-radius: 24px !important;
        border: 1px solid rgba(168, 85, 247, 0.5) !important;
        border-left: 8px solid #c084fc !important;
        text-align: center !important;
        margin-bottom: 25px !important;
        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.7), inset 0 2px 2px rgba(255, 255, 255, 0.2) !important;
        position: relative;
        overflow: hidden;
    }
    .banner::before {
        content: '';
        position: absolute;
        top: -50%; left: -50%; width: 200%; height: 200%;
        background: radial-gradient(circle, rgba(192, 132, 252, 0.15) 0%, transparent 60%);
        animation: pulse 4s infinite;
    }
    @keyframes pulse {
        0% { transform: scale(1); opacity: 0.5; }
        50% { transform: scale(1.1); opacity: 0.8; }
        100% { transform: scale(1); opacity: 0.5; }
    }
    .banner .b-label {
        color: #e9d5ff !important;
        font-size: 22px !important;
        letter-spacing: 2px;
        text-transform: uppercase;
    }
    .banner .b-value {
        color: #ffffff !important;
        font-size: 55px !important;
        font-weight: 900 !important;
        text-shadow: 0 0 20px rgba(192, 132, 252, 0.6), 0 5px 10px rgba(0,0,0,0.5);
    }

    /* Text Styles */
    h1, h2, h3, p, label, span { 
        color: #ffffff !important; 
        font-weight: bold !important; 
    }
    </style>
""", unsafe_allow_html=True)

if "auth" not in st.session_state:
    st.session_state.auth, st.session_state.user = False, ""
if "messages" not in st.session_state:
    st.session_state.messages = []
if "scanned_bill_df" not in st.session_state:
    st.session_state.scanned_bill_df = None


def flash_success(msg):
    st.session_state["_flash"] = msg


def show_flash():
    msg = st.session_state.pop("_flash", None)
    if msg:
        st.success(msg)


def _has_valid_url(url: str) -> bool:
    return bool(url and "YOUR_" not in url and url.startswith("http"))


def _append_cache_buster(url: str) -> str:
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}r={random.randint(1, 99999)}"


def _make_auth_token(role_name: str) -> str:
    secret_salt = (st.secrets.get("AUTH_SECRET") or GROQ_API_KEY or "paichi_default_salt").strip()
    pin_val = USER_PINS.get(role_name, "")
    raw = f"{role_name}:{pin_val}:{secret_salt}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]


qp_user = str(st.query_params.get("u", "")).strip().lower()
qp_tok = str(st.query_params.get("tok", "")).strip()

if not st.session_state.auth and qp_user in USER_PINS and qp_tok == _make_auth_token(qp_user):
    st.session_state.auth = True
    st.session_state.user = qp_user


# --- GOOGLE APPS SCRIPT / SHEET HELPERS ---
def post_to_sheet(payload: dict) -> bool:
    if not _has_valid_url(WEB_APP_URL) or "/exec" not in WEB_APP_URL:
        st.error("❌ Secrets-ൽ ശരിയായ Apps Script Web App URL (.../exec) നൽകിയിട്ടില്ല.")
        return False
    try:
        r = requests.post(WEB_APP_URL, json=payload, timeout=20, allow_redirects=True)
        r.raise_for_status()
        res = r.json()
        if isinstance(res, dict) and res.get("ok"):
            return True
        st.error(f"❌ Sheet Error: {res.get('error', res) if isinstance(res, dict) else res}")
        return False
    except Exception as e:
        st.error(f"❌ Submission failed: {e}")
        return False


def _clean_finance_df(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Date", "Shop", "Item", "Debit", "Credit"]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)
    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]
    if "Shop Name" in out.columns and "Shop" not in out.columns:
        out.rename(columns={"Shop Name": "Shop"}, inplace=True)
    for c in cols:
        if c not in out.columns:
            out[c] = "" if c in ["Date", "Shop", "Item"] else 0.0
    out["Shop"] = out["Shop"].astype(str).str.strip().replace({"": "Shop 1", "nan": "Shop 1"})
    out["Debit"] = pd.to_numeric(out["Debit"], errors="coerce").fillna(0.0)
    out["Credit"] = pd.to_numeric(out["Credit"], errors="coerce").fillna(0.0)
    return out[cols]


def _clean_stock_df(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Date", "Item", "Quantity", "Type"]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)
    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]
    for c in cols:
        if c not in out.columns:
            out[c] = "" if c in ["Date", "Item", "Type"] else 0.0
    out["Quantity"] = pd.to_numeric(out["Quantity"], errors="coerce").fillna(0.0)
    return out[cols]


@st.cache_data(ttl=5)
def load_finance_data():
    cols = ["Date", "Shop", "Item", "Debit", "Credit"]
    err_msg = None

    if _has_valid_url(WEB_APP_URL) and "/exec" in WEB_APP_URL:
        try:
            r = requests.get(_append_cache_buster(WEB_APP_URL), params={"type": "finance"}, timeout=20, allow_redirects=True)
            r.raise_for_status()
            data = r.json()
            if isinstance(data, dict) and data.get("ok"):
                return _clean_finance_df(pd.DataFrame(data.get("rows", []))), None
            err_msg = f"Apps Script error: {data.get('error', data) if isinstance(data, dict) else data}"
        except Exception as e:
            err_msg = f"Web App read error: {e}"
    else:
        err_msg = "WEB_APP_URL (.../exec) Secrets-ൽ സെറ്റ് ചെയ്തിട്ടില്ല."

    if _has_valid_url(FINANCE_CSV_URL) and "output=csv" in FINANCE_CSV_URL:
        try:
            df_csv = pd.read_csv(_append_cache_buster(FINANCE_CSV_URL))
            return _clean_finance_df(df_csv), None
        except Exception as e:
            err_msg = f"{err_msg} | CSV fallback error: {e}"

    return pd.DataFrame(columns=cols), err_msg


@st.cache_data(ttl=5)
def load_stock_data():
    cols = ["Date", "Item", "Quantity", "Type"]
    if _has_valid_url(WEB_APP_URL) and "/exec" in WEB_APP_URL:
        try:
            r = requests.get(_append_cache_buster(WEB_APP_URL), params={"type": "stock"}, timeout=20, allow_redirects=True)
            r.raise_for_status()
            data = r.json()
            if isinstance(data, dict) and data.get("ok"):
                return _clean_stock_df(pd.DataFrame(data.get("rows", [])))
        except Exception:
            pass

    if _has_valid_url(STOCK_CSV_URL) and "output=csv" in STOCK_CSV_URL:
        try:
            return _clean_stock_df(pd.read_csv(_append_cache_buster(STOCK_CSV_URL)))
        except Exception:
            pass

    return pd.DataFrame(columns=cols)


def execute_add_finance(shop, item, amount, t_type):
    amt = float(amount)
    payload = {
        "action": "add_finance",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "shop": shop,
        "item": item,
        "debit": amt if t_type == "Debit" else 0.0,
        "credit": 0.0 if t_type == "Debit" else amt,
    }
    if post_to_sheet(payload):
        load_finance_data.clear()
        return "Success"
    return "Failed"


def execute_add_stock(item_name, qty, stock_type):
    payload = {
        "action": "add_stock",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "item": item_name,
        "quantity": float(qty),
        "type": stock_type,
    }
    if post_to_sheet(payload):
        load_stock_data.clear()
        return "Success"
    return "Failed"


def execute_add_feedback(shop, feedback, rating):
    payload = {
        "action": "add_feedback",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "shop": shop,
        "feedback": feedback,
        "rating": int(rating),
    }
    return "Success" if post_to_sheet(payload) else "Failed"


# --- GROQ VISION HELPER WITH MODEL FALLBACK ---
def _call_groq_vision_with_fallback(client, content_list, max_tokens=900, temperature=0.1):
    if not VISION_MODELS:
        raise RuntimeError("No vision model configured.")
    last_err = None
    for model_name in VISION_MODELS:
        try:
            return client.chat.completions.create(
                model=model_name,
                temperature=temperature,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": content_list}],
            )
        except Exception as e:
            last_err = e
            err_str = str(e).lower()
            if any(k in err_str for k in [
                "404", "400", "model_not_found", "does not exist",
                "decommissioned", "no longer supported", "invalid_request_error"
            ]):
                continue
            raise
    raise last_err


# --- MULTI-ITEM BILL SCANNER HELPER ---
def extract_bill_items_from_image(image_bytes: bytes, default_shop: str = "Shop 1", default_type: str = "Debit"):
    if not GROQ_API_KEY:
        return [], "Groq API Key ലഭ്യമല്ല!"
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img.thumbnail((1280, 1280))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        b64_img = base64.b64encode(buf.getvalue()).decode("utf-8")

        client = Groq(api_key=GROQ_API_KEY)
        prompt = (
            "Extract EVERY expense or sale line item from this bill/receipt/handwritten note image. "
            "Do NOT include grand total / subtotal / tax summary lines unless they are standalone items. "
            "Translate Malayalam or other language item names into clear English (keep concise). "
            "Return ONLY a valid JSON array (no markdown, no explanation) in this format:\n"
            '[{"item": "Sugar", "amount": 120, "type": "Debit"}]'
        )

        resp = _call_groq_vision_with_fallback(
            client,
            [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
            ],
            max_tokens=900,
            temperature=0.1,
        )

        raw_txt = (resp.choices[0].message.content or "").strip()
        match = re.search(r"\[.*\]", raw_txt, re.DOTALL)
        if not match:
            return [], "ബില്ലിൽ നിന്ന് ഐറ്റങ്ങൾ വേർതിരിക്കാൻ സാധിച്ചില്ല."

        arr = json.loads(match.group(0))
        cleaned = []
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        for row in arr:
            if not isinstance(row, dict):
                continue
            name = str(row.get("item", "")).strip()
            amt_raw = re.sub(r"[^0-9.]", "", str(row.get("amount", 0)))
            amt = float(amt_raw) if amt_raw else 0.0
            row_type = "Credit" if str(row.get("type", default_type)).strip().lower() == "credit" else "Debit"
            if default_type in ["Debit", "Credit"]:
                row_type = default_type
            if name and amt > 0:
                cleaned.append({
                    "Date": now_str,
                    "Shop": default_shop,
                    "Item": name,
                    "Amount": amt,
                    "Type": row_type,
                })
        return cleaned, None
    except Exception as e:
        return [], f"Bill Scan Error: {str(e)}"


# --- EXPORT & CALENDAR HELPERS ---
def _find_unicode_font():
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def generate_pdf(df, title, columns):
    pdf = FPDF()
    pdf.add_page()
    font_path = _find_unicode_font()
    has_unicode = False
    if font_path:
        try:
            pdf.add_font("UFont", "", font_path)
            has_unicode = True
        except Exception:
            has_unicode = False

    pdf.set_font("UFont" if has_unicode else "Helvetica", size=14)
    pdf.cell(190, 10, txt=title, ln=True, align="C")
    pdf.ln(8)
    pdf.set_font("UFont" if has_unicode else "Helvetica", size=9)

    width_map = {"Date": 34, "Shop": 24, "Item": 72, "Debit": 30, "Credit": 30}
    col_widths = [width_map.get(col, 190 / len(columns)) for col in columns]

    for col, w in zip(columns, col_widths):
        pdf.cell(w, 10, txt=str(col), border=1, align="C")
    pdf.ln()
    pdf.set_font("UFont" if has_unicode else "Helvetica", size=8.5)

    def _safe(v):
        s = str(v)
        return s if has_unicode else s.encode("ascii", "ignore").decode("ascii")

    for _, row in df.iterrows():
        for col, w in zip(columns, col_widths):
            txt = _safe(row[col])
            if col == "Item" and len(txt) > 38:
                txt = txt[:35] + "..."
            pdf.cell(w, 9, txt=txt, border=1)
        pdf.ln()
    return bytes(pdf.output())


def generate_excel_bytes(df: pd.DataFrame, sheet_name: str = "Sheet1") -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
    return buf.getvalue()


def generate_vision_pdf(report_text):
    pdf = FPDF()
    pdf.add_page()
    font_path = _find_unicode_font()
    has_unicode = False
    if font_path:
        try:
            pdf.add_font("UFont", "", font_path)
            has_unicode = True
        except Exception:
            pass

    pdf.set_font("UFont" if has_unicode else "Helvetica", size=14)
    pdf.cell(190, 10, txt="CCTV AI Vision Report", ln=True, align="C")
    pdf.ln(10)
    pdf.set_font("UFont" if has_unicode else "Helvetica", size=10)

    try:
        if has_unicode:
            pdf.multi_cell(0, 10, txt=report_text)
        else:
            safe_text = report_text.encode("ascii", "ignore").decode("ascii")
            pdf.multi_cell(0, 10, txt=safe_text)
    except Exception:
        pdf.multi_cell(0, 10, txt="Error generating PDF content.")
    return bytes(pdf.output())


def build_ics_content(title: str, event_date, message: str = "") -> str:
    clean_title = re.sub(r"[\r\n]+", " ", (title or "Business Reminder").strip())
    clean_msg = (message or clean_title).replace("\\", "\\\\").replace("\r\n", "\\n").replace("\n", "\\n")
    parsed = pd.to_datetime(str(event_date).strip(), errors="coerce")
    base_date = parsed.date() if not pd.isna(parsed) else datetime.now().date()
    end_date = base_date + timedelta(days=1)
    uid = f"{base_date.strftime('%Y%m%d')}-{abs(hash(clean_title)) % 10**8}@paichibusiness.app"
    dtstamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//PAICHI BUSINESS//Calendar//EN\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:{uid}\r\n"
        f"DTSTAMP:{dtstamp}\r\n"
        f"DTSTART;VALUE=DATE:{base_date.strftime('%Y%m%d')}\r\n"
        f"DTEND;VALUE=DATE:{end_date.strftime('%Y%m%d')}\r\n"
        f"SUMMARY:{clean_title}\r\n"
        f"DESCRIPTION:{clean_msg}\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )


# --- AI AGENT TOOLS & VISION ---
tools = [
    {
        "type": "function",
        "function": {
            "name": "add_finance",
            "description": "ഒരു പുതിയ സാമ്പത്തിക ഇടപാട് (Debit/Credit) ചേർക്കുക.",
            "parameters": {
                "type": "object",
                "properties": {
                    "shop": {"type": "string", "enum": ["Shop 1", "Shop 2"]},
                    "item": {"type": "string"},
                    "amount": {"type": "number"},
                    "type": {"type": "string", "enum": ["Debit", "Credit"]},
                },
                "required": ["shop", "item", "amount", "type"],
            },
        },