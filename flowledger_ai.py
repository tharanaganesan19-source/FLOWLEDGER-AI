# -*- coding: utf-8 -*-
"""FLOWLEDGER AI - Streamlit Community Cloud deployment."""

import sqlite3
import streamlit as st
import pandas as pd
import pdfplumber
import re
from io import BytesIO
from datetime import datetime

import os

# ---------------- PAGE + THEME ----------------
st.set_page_config(page_title="FLOWLEDGER AI", page_icon="💼", layout="wide")

st.markdown("""
<style>
.stApp { background:#ffffff; color:#172033; }
section[data-testid="stSidebar"] { background:#f3f6fb; }
h1,h2,h3,p,label,div[data-testid="stMetricValue"] { color:#172033; }
.stButton > button, .stDownloadButton > button {
    background:#2457d6; color:white; border:0; border-radius:9px;
    padding: .55rem 1rem; font-weight:600;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background:#173fa5; color:white; border:0;
}
[data-testid="stForm"] { border:1px solid #e3e8f0; border-radius:12px; padding:16px; }
</style>
""", unsafe_allow_html=True)

# ---------------- DATABASE (KEEP EXISTING DB) ----------------
DB = "flowledger.db"

def connect_db():
    return sqlite3.connect(DB, check_same_thread=False)

def setup_database():
    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor TEXT,
                invoice_no TEXT UNIQUE,
                invoice_date TEXT,
                amount REAL,
                status TEXT DEFAULT 'Pending'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL,
                category TEXT,
                created_at TEXT
            )
        """)
        conn.commit()

def get_data(table):
    if table not in ("invoices", "expenses"):
        raise ValueError("Invalid table")
    with connect_db() as conn:
        return pd.read_sql_query(f"SELECT * FROM {table} ORDER BY id DESC", conn)

setup_database()

def money(value):
    return f"₹{float(value):,.2f}"

# ---------------- LANGUAGES ----------------
LANGUAGES = {
    "English": "en-IN", "தமிழ் (Tamil)": "ta-IN", "हिन्दी (Hindi)": "hi-IN",
    "తెలుగు (Telugu)": "te-IN", "മലയാളം (Malayalam)": "ml-IN",
    "ಕನ್ನಡ (Kannada)": "kn-IN", "Français (French)": "fr-FR",
    "Español (Spanish)": "es-ES"
}
LANG_TEXT = {
    "English": {
        "dashboard":"Dashboard", "upload":"Invoice Upload", "expenses":"Expense Management",
        "approvals":"Approvals", "insights":"AI Finance Insights", "reports":"Reports",
        "welcome":"AI-powered finance operations workspace",
        "assistant":"FLOWLEDGER AI Assistant", "ask":"Type a command or question",
        "send":"Send", "voice":"Voice input", "help":"Try: show dashboard, total expenses, pending invoices, add expense 500 travel"
    },
    "தமிழ் (Tamil)": {
        "dashboard":"டாஷ்போர்டு", "upload":"விலைப்பட்டியல் பதிவேற்றம்", "expenses":"செலவு மேலாண்மை",
        "approvals":"ஒப்புதல்கள்", "insights":"நிதி நுண்ணறிவு", "reports":"அறிக்கைகள்",
        "welcome":"AI ஆதரவு நிதி செயல்பாட்டு தளம்",
        "assistant":"FLOWLEDGER AI உதவியாளர்", "ask":"கட்டளை அல்லது கேள்வியை உள்ளிடவும்",
        "send":"அனுப்பு", "voice":"குரல் உள்ளீடு", "help":"முயற்சிக்கவும்: dashboard, total expenses, pending invoices"
    },
    "हिन्दी (Hindi)": {
        "dashboard":"डैशबोर्ड", "upload":"इनवॉइस अपलोड", "expenses":"खर्च प्रबंधन",
        "approvals":"अनुमोदन", "insights":"वित्तीय जानकारी", "reports":"रिपोर्ट",
        "welcome":"AI-संचालित वित्त संचालन मंच",
        "assistant":"FLOWLEDGER AI सहायक", "ask":"कमांड या सवाल लिखें",
        "send":"भेजें", "voice":"वॉइस इनपुट", "help":"उदाहरण: show dashboard, total expenses, pending invoices"
    },
    "తెలుగు (Telugu)": {
        "dashboard":"డ్యాష్‌బోర్డ్", "upload":"ఇన్వాయిస్ అప్‌లోడ్", "expenses":"ఖర్చుల నిర్వహణ",
        "approvals":"ఆమోదాలు", "insights":"ఆర్థిక విశ్లేషణ", "reports":"నివేదికలు",
        "welcome":"AI ఆధారిత ఆర్థిక కార్యకలాపాల వేదిక",
        "assistant":"FLOWLEDGER AI సహాయకుడు", "ask":"ఆదేశం లేదా ప్రశ్న టైప్ చేయండి",
        "send":"పంపండి", "voice":"వాయిస్ ఇన్‌పుట్", "help":"ఉదాహరణ: show dashboard, total expenses, pending invoices"
    },
    "മലയാളം (Malayalam)": {
        "dashboard":"ഡാഷ്ബോർഡ്", "upload":"ഇൻവോയ്സ് അപ്‌ലോഡ്", "expenses":"ചെലവ് മാനേജ്മെന്റ്",
        "approvals":"അംഗീകാരങ്ങൾ", "insights":"ഫിനാൻസ് ഇൻസൈറ്റുകൾ", "reports":"റിപ്പോർട്ടുകൾ",
        "welcome":"AI അടിസ്ഥാനമാക്കിയുള്ള ഫിനാൻസ് പ്ലാറ്റ്ഫോം",
        "assistant":"FLOWLEDGER AI അസിസ്റ്റന്റ്", "ask":"കമാൻഡ് അല്ലെങ്കിൽ ചോദ്യം ടൈപ്പ് ചെയ്യുക",
        "send":"അയയ്ക്കുക", "voice":"വോയ്സ് ഇൻപുട്ട്", "help":"ഉദാഹരണം: show dashboard, total expenses, pending invoices"
    },
    "ಕನ್ನಡ (Kannada)": {
        "dashboard":"ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "upload":"ಇನ್‌ವಾಯ್ಸ್ ಅಪ್‌ಲೋಡ್", "expenses":"ವೆಚ್ಚ ನಿರ್ವಹಣೆ",
        "approvals":"ಅನುಮೋದನೆಗಳು", "insights":"ಹಣಕಾಸು ಒಳನೋಟಗಳು", "reports":"ವರದಿಗಳು",
        "welcome":"AI ಆಧಾರಿತ ಹಣಕಾಸು ಕಾರ್ಯ ವೇದಿಕೆ",
        "assistant":"FLOWLEDGER AI ಸಹಾಯಕ", "ask":"ಆಜ್ಞೆ ಅಥವಾ ಪ್ರಶ್ನೆ ಟೈಪ್ ಮಾಡಿ",
        "send":"ಕಳುಹಿಸಿ", "voice":"ಧ್ವನಿ ಇನ್‌ಪುಟ್", "help":"ಉದಾಹರಣೆ: show dashboard, total expenses, pending invoices"
    },
    "Français (French)": {
        "dashboard":"Tableau de bord", "upload":"Importer une facture", "expenses":"Gestion des dépenses",
        "approvals":"Approbations", "insights":"Analyses financières", "reports":"Rapports",
        "welcome":"Espace de gestion financière alimenté par l’IA",
        "assistant":"Assistant FLOWLEDGER AI", "ask":"Saisissez une commande ou une question",
        "send":"Envoyer", "voice":"Entrée vocale", "help":"Exemple : show dashboard, total expenses, pending invoices"
    },
    "Español (Spanish)": {
        "dashboard":"Panel", "upload":"Subir factura", "expenses":"Gestión de gastos",
        "approvals":"Aprobaciones", "insights":"Análisis financiero", "reports":"Informes",
        "welcome":"Espacio de operaciones financieras con IA",
        "assistant":"Asistente FLOWLEDGER AI", "ask":"Escribe un comando o pregunta",
        "send":"Enviar", "voice":"Entrada de voz", "help":"Ejemplo: show dashboard, total expenses, pending invoices"
    }
}


def extract_invoice(uploaded_file):
    with pdfplumber.open(BytesIO(uploaded_file.getvalue())) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)

    if not text.strip():
        raise ValueError("No readable text found in PDF. This PDF may need OCR.")

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # Extract vendor
    vendor = "Not found"
    for i, line in enumerate(lines):
        if "SAMPLE TAX INVOICE" in line.upper() and i + 1 < len(lines):
            vendor = lines[i + 1]
            break

    if vendor == "Not found":
        for line in lines[:8]:
            if len(line) > 2 and not re.search(
                r"invoice|date|gst|tax", line, re.I
            ):
                vendor = line
                break

    # Extract invoice number
    m = re.search(
        r"Invoice\s*(?:No|Number)\.?\s*[:#-]?\s*([A-Za-z0-9/-]+)",
        text, re.I
    )
    invoice_no = m.group(1) if m else "Not found"

    # Extract invoice date
    m = re.search(
        r"Invoice\s*Date\s*[:\-]?\s*([0-9]{1,2}[-/][A-Za-z0-9]+[-/][0-9]{2,4}|[0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4})",
        text, re.I
    )
    invoice_date = m.group(1) if m else "Not found"

    # Extract invoice total using multiple common labels
    amount = 0.0
    labels = [
        r"grand\s*total",
        r"total\s*amount",
        r"amount\s*payable",
        r"net\s*amount",
        r"total\s*due",
        r"balance\s*due",
        r"invoice\s*total",
        r"total"
    ]

    number_pattern = r"(?:₹|Rs\.?|INR)?\s*([\d,]+(?:\.\d{1,2})?)"

    for label in labels:
        pattern = rf"{label}\s*[:\-]?\s*{number_pattern}"
        match = re.search(pattern, text, re.I)

        if match:
            value = float(match.group(1).replace(",", ""))
            if value > 0:
                amount = value
                break

        # Also check when the amount appears on the next line
        for i, line in enumerate(lines):
            if re.search(rf"\b{label}\b", line, re.I):
                candidates = [line]
                if i + 1 < len(lines):
                    candidates.append(lines[i + 1])

                for candidate in candidates:
                    values = re.findall(
                        r"(?:₹|Rs\.?|INR)?\s*([\d,]+(?:\.\d{1,2})?)",
                        candidate, re.I
                    )
                    for value in values:
                        parsed = float(value.replace(",", ""))
                        if parsed > 0:
                            amount = parsed
                            break

                if amount > 0:
                    break

        if amount > 0:
            break

    return vendor, invoice_no, invoice_date, amount, text


# ---------------- ASSISTANT COMMANDS ----------------

from deep_translator import GoogleTranslator

def assistant_reply(command, selected_language):
    language_codes = {
        "English": "en",
        "தமிழ் (Tamil)": "ta",
        "हिन्दी (Hindi)": "hi",
        "తెలుగు (Telugu)": "te",
        "മലയാളം (Malayalam)": "ml",
        "ಕನ್ನಡ (Kannada)": "kn",
        "Français (French)": "fr",
        "Español (Spanish)": "es"
    }

    target = language_codes[selected_language]

    try:
        # Translate the user's command into English for processing
        english_command = GoogleTranslator(
            source="auto", target="en"
        ).translate(command)

        q = english_command.lower().strip()

        invoices = get_data("invoices")
        expenses = get_data("expenses")

        if "dashboard" in q:
            reply = "You can open the Dashboard using the Navigation menu."

        elif "pending" in q or "approval" in q:
            n = int((invoices["status"] == "Pending").sum()) if len(invoices) else 0
            reply = f"There are {n} pending invoice approvals."

        elif "invoice" in q and ("total" in q or "count" in q):
            reply = f"You have {len(invoices)} invoice records."

        elif "expense" in q and any(x in q for x in ["total", "amount", "spend"]):
            total = float(expenses["amount"].sum()) if len(expenses) else 0
            reply = f"Your recorded expenses total {money(total)}."

        elif "highest" in q and "category" in q:
            if not len(expenses):
                reply = "No expenses have been recorded yet."
            else:
                totals = expenses.groupby("category")["amount"].sum()
                reply = f"Your highest spending category is {totals.idxmax()}, at {money(totals.max())}."

        elif "help" in q or "what can you do" in q:
            reply = "I can summarize expenses, count invoices, check pending approvals and help with finance operations."

        else:
            reply = "I can help with finance summaries. Try asking for total expenses, pending invoices or invoice count."

        # Translate the assistant's response into the selected language
        if target != "en":
            reply = GoogleTranslator(
                source="en", target=target
            ).translate(reply)

        return reply

    except Exception as error:
        return (
            "Translation service is unavailable. Please check your internet connection. "
            f"Details: {error}"
        )


# ---------------- SIDEBAR / NAVIGATION ----------------
st.sidebar.title("💼 FLOWLEDGER AI")
language = st.sidebar.selectbox("🌐 Language / மொழி", list(LANGUAGES.keys()), index=0)
T = LANG_TEXT[language]
PAGES = [T["dashboard"], T["upload"], T["expenses"], T["approvals"], T["insights"], T["reports"]]
PAGE_KEYS = ["Dashboard", "Invoice Upload", "Expense Management", "Approvals", "AI Finance Insights", "Reports"]
page_label = st.sidebar.radio("Navigation", PAGES)
page = PAGE_KEYS[PAGES.index(page_label)]

st.title("💼 FLOWLEDGER AI")
st.caption(T["welcome"])

# ---------------- AI ASSISTANT PANEL ----------------
with st.expander("🤖 " + T["assistant"], expanded=True):
    st.write(T["help"])
    try:
        from streamlit_mic_recorder import speech_to_text
        spoken = speech_to_text(
            language=LANGUAGES[language],
            start_prompt="🎙️ " + T["voice"],
            stop_prompt="⏹️ Stop",
            just_once=True,
            key="flowledger_voice"
        )
        st.write("Recognized voice:", spoken)
    except Exception as e:
        spoken = None
        st.error(f"Voice input error: {e}")
    typed = st.text_input(T["ask"], key="assistant_command")
    command = spoken or typed

    if st.button(T["send"], key="assistant_send") and command:
        reply = assistant_reply(command, language)
        st.session_state["assistant_last_reply"] = reply

    if st.session_state.get("assistant_last_reply"):
        st.info(st.session_state["assistant_last_reply"])
        try:
            from gtts import gTTS
            import tempfile
            tts_lang = LANGUAGES[language].split("-")[0]
            audio = gTTS(st.session_state["assistant_last_reply"], lang=tts_lang)
            audio_buffer = BytesIO()
            audio.write_to_fp(audio_buffer)
            st.audio(audio_buffer.getvalue(), format="audio/mp3")
        except Exception:
            st.caption("Spoken response is unavailable until gTTS is installed and internet access is available.")

# ---------------- DASHBOARD ----------------
if page == "Dashboard":
    st.header("📊 " + T["dashboard"])
    invoices = get_data("invoices")
    expenses = get_data("expenses")
    total = len(invoices)
    pending = int((invoices["status"] == "Pending").sum()) if total else 0
    approved = int((invoices["status"] == "Approved").sum()) if total else 0
    rejected = int((invoices["status"] == "Rejected").sum()) if total else 0
    expense_total = float(expenses["amount"].sum()) if len(expenses) else 0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Invoices", total)
    c2.metric("Pending Approvals", pending)
    c3.metric("Approved Invoices", approved)
    c4.metric("Total Expenses", money(expense_total))
    st.divider()
    if total:
        st.subheader("Invoice Records")
        st.dataframe(invoices, use_container_width=True)
        st.bar_chart(invoices["status"].value_counts())
    else:
        st.info("Upload your first invoice to begin.")
    if len(expenses):
        st.subheader("Expense Analytics")
        chart = expenses.groupby("category")["amount"].sum().reset_index()
        st.bar_chart(chart, x="category", y="amount")

# ---------------- INVOICE UPLOAD ----------------
elif page == "Invoice Upload":
    st.header("📄 " + T["upload"])
    uploaded_file = st.file_uploader("Upload invoice PDF", type=["pdf"])
    if uploaded_file and st.button("🤖 Extract Invoice Details"):
        try:
            vendor, invoice_no, invoice_date, amount, extracted_text = extract_invoice(uploaded_file)
            st.session_state["invoice_result"] = {
                "vendor": vendor, "invoice_no": invoice_no, "invoice_date": invoice_date,
                "amount": amount, "text": extracted_text
            }
        except Exception as exc:
            st.error(f"PDF extraction error: {exc}")
    if "invoice_result" in st.session_state:
        data = st.session_state["invoice_result"]
        st.subheader("Extracted Invoice Details")
        st.write("**Vendor:**", data["vendor"])
        st.write("**Invoice Number:**", data["invoice_no"])
        st.write("**Invoice Date:**", data["invoice_date"])
        st.write("**Total Amount:**", money(data["amount"]))
        with st.expander("View Extracted PDF Text"):
            st.text(data["text"])
        if st.button("Save Invoice for Approval"):
            errors = []
            if data["vendor"] == "Not found": errors.append("Vendor name missing")
            if data["invoice_no"] == "Not found": errors.append("Invoice number missing")
            if data["invoice_date"] == "Not found": errors.append("Invoice date missing")
            if data["amount"] <= 0: errors.append("Invalid invoice amount")
            if errors:
                st.error("Invoice validation failed: " + ", ".join(errors))
            else:
                try:
                    with connect_db() as conn:
                        conn.execute("""INSERT INTO invoices
                            (vendor, invoice_no, invoice_date, amount, status)
                            VALUES (?, ?, ?, ?, 'Pending')""",
                            (data["vendor"], data["invoice_no"], data["invoice_date"], data["amount"]))
                        conn.commit()
                    st.success("Invoice saved and sent to Approval Centre.")
                    del st.session_state["invoice_result"]
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.warning("Duplicate invoice detected. It was not saved.")

# ---------------- EXPENSE MANAGEMENT ----------------
elif page == "Expense Management":
    st.header("💰 " + T["expenses"])
    with st.form("expense_form"):
        amount = st.number_input("Expense Amount (₹)", min_value=0.0, step=100.0)
        category = st.selectbox("Expense Category", ["Office", "Travel", "Food", "Software", "Marketing", "Other"])
        submitted = st.form_submit_button("Review Expense")
    if submitted:
        if amount <= 0:
            st.warning("Enter an amount greater than zero.")
        else:
            st.session_state["expense_pending"] = {"amount": amount, "category": category}
    if st.session_state.get("expense_pending"):
        item = st.session_state["expense_pending"]
        st.warning(f"Confirm saving {money(item['amount'])} under {item['category']}?")
        yes, no = st.columns(2)
        if yes.button("Confirm and Save"):
            with connect_db() as conn:
                conn.execute("INSERT INTO expenses (amount, category, created_at) VALUES (?, ?, ?)",
                             (item["amount"], item["category"], datetime.now().isoformat(timespec="seconds")))
                conn.commit()
            del st.session_state["expense_pending"]
            st.success("Expense saved successfully.")
            st.rerun()
        if no.button("Cancel"):
            del st.session_state["expense_pending"]
            st.info("Expense was not saved.")
            st.rerun()
    expenses = get_data("expenses")
    if len(expenses):
        st.subheader("Expense Records")
        st.dataframe(expenses, use_container_width=True)
        st.metric("Total Expenses", money(expenses["amount"].sum()))

# ---------------- APPROVALS ----------------
elif page == "Approvals":
    st.header("✅ " + T["approvals"])
    invoices = get_data("invoices")
    if invoices.empty:
        st.info("No invoices available.")
    else:
        for _, invoice in invoices.iterrows():
            with st.container(border=True):
                st.write("**Vendor:**", invoice["vendor"])
                st.write("**Invoice Number:**", invoice["invoice_no"])
                st.write("**Date:**", invoice["invoice_date"])
                st.write("**Amount:**", money(invoice["amount"]))
                st.write("**Status:**", invoice["status"])
                if invoice["status"] == "Pending":
                    c1, c2 = st.columns(2)
                    if c1.button("Approve", key=f"approve_{invoice['id']}"):
                        with connect_db() as conn:
                            conn.execute("UPDATE invoices SET status='Approved' WHERE id=?", (int(invoice["id"]),))
                            conn.commit()
                        st.success("Invoice approved.")
                        st.rerun()
                    if c2.button("Reject", key=f"reject_{invoice['id']}"):
                        with connect_db() as conn:
                            conn.execute("UPDATE invoices SET status='Rejected' WHERE id=?", (int(invoice["id"]),))
                            conn.commit()
                        st.warning("Invoice rejected.")
                        st.rerun()

# ---------------- FINANCE INSIGHTS ----------------
elif page == "AI Finance Insights":
    st.header("🤖 " + T["insights"])
    invoices = get_data("invoices")
    expenses = get_data("expenses")
    if invoices.empty and expenses.empty:
        st.info("Add records to generate finance insights.")
    if not invoices.empty:
        pending = int((invoices["status"] == "Pending").sum())
        st.metric("Total Invoice Value", money(invoices["amount"].sum()))
        st.write("Pending:", pending, "| Approved:", int((invoices["status"] == "Approved").sum()),
                 "| Rejected:", int((invoices["status"] == "Rejected").sum()))
        if pending: st.warning(f"{pending} invoice(s) need approval.")
        else: st.success("No pending invoice approvals.")
    if not expenses.empty:
        totals = expenses.groupby("category")["amount"].sum()
        st.write("Total expenses:", money(expenses["amount"].sum()))
        st.write("Highest spending category:", totals.idxmax(), "—", money(totals.max()))
    st.caption("Finance insights are rule-based summaries, not predictions from a trained ML model.")

# ---------------- REPORTS ----------------
elif page == "Reports":
    st.header("📁 " + T["reports"])
    invoices = get_data("invoices")
    expenses = get_data("expenses")
    if not invoices.empty:
        st.subheader("Invoice Report")
        st.dataframe(invoices, use_container_width=True)
        st.download_button("Download Invoice CSV", invoices.to_csv(index=False).encode("utf-8"),
                           "flowledger_invoices.csv", "text/csv")
    else:
        st.info("No invoice records available.")
    if not expenses.empty:
        st.subheader("Expense Report")
        st.dataframe(expenses, use_container_width=True)
        st.download_button("Download Expense CSV", expenses.to_csv(index=False).encode("utf-8"),
                           "flowledger_expenses.csv", "text/csv")
    else:
        st.info("No expense records available.")

st.sidebar.divider()
st.sidebar.caption("FLOWLEDGER AI | Hackathon Edition")
