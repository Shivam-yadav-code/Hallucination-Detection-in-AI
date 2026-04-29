import streamlit as st
import requests
import json
import re
import time

st.set_page_config(page_title="Hallucination Detector", page_icon="🔍", layout="centered")

# basic styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600&display=swap');
html, body, [class*="css"] { font-family: 'Poppins', sans-serif; }
.stApp { background-color: #0d1117; color: #c9d1d9; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 800px; }
.stButton > button {
    background-color: #238636; color: white; border: none;
    border-radius: 8px; padding: 10px 20px; font-weight: 600;
}
.stButton > button:hover { background-color: #2ea043; }
.stTextArea textarea, .stTextInput input {
    background-color: #161b22 !important; color: #c9d1d9 !important;
    border: 1px solid #30363d !important; border-radius: 8px !important;
}
.result-box {
    background: #161b22; border: 1px solid #30363d;
    border-radius: 10px; padding: 16px; margin-bottom: 12px;
}
.supported   { color: #3fb950; font-weight: 600; }
.contradicted{ color: #f85149; font-weight: 600; }
.unverifiable{ color: #d29922; font-weight: 600; }
[data-testid="metric-container"] {
    background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 10px;
}
</style>
""", unsafe_allow_html=True)

# ---------- config ----------
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
API_KEY  = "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"
MODEL    = "llama-3.3-70b-versatile"

PROMPT_NO_SOURCE = """You are a fact-checking assistant.
Read the text and extract 3 to 8 factual claims. Check each one.

Reply ONLY as JSON like this (no extra text):
{"claims":[{"claim":"...","verdict":"SUPPORTED","confidence":80,"evidence":"..."}],"trustScore":70,"summary":"..."}

verdict = SUPPORTED, CONTRADICTED, or UNVERIFIABLE
trustScore = 0 to 100"""

PROMPT_WITH_SOURCE = """You are a fact-checking assistant.
You will get:
1. AI TEXT - text to check
2. REFERENCE - trusted document to compare against

Check each claim in the AI text against the reference document.

Reply ONLY as JSON (no extra text):
{"claims":[{"claim":"...","verdict":"SUPPORTED","confidence":80,"evidence":"..."}],"trustScore":70,"summary":"..."}

verdict = SUPPORTED (reference confirms), CONTRADICTED (reference denies), UNVERIFIABLE (not in reference)"""


# ---------- helper functions ----------

def extract_pdf(file_bytes):
    try:
        import fitz
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        all_text = ""
        for page in doc:
            all_text += page.get_text() + "\n"
        return all_text.strip()[:7000]
    except:
        return ""

def read_file(uploaded):
    data = uploaded.read()
    if uploaded.name.endswith(".pdf"):
        return extract_pdf(data)
    return data.decode("utf-8", errors="ignore")[:7000]

def clean_html(raw):
    # remove scripts and styles
    raw = re.sub(r'<script.*?</script>', ' ', raw, flags=re.S|re.I)
    raw = re.sub(r'<style.*?</style>',  ' ', raw, flags=re.S|re.I)
    raw = re.sub(r'<[^>]+>', ' ', raw)
    raw = raw.replace('&nbsp;', ' ').replace('&amp;', '&')
    raw = re.sub(r'\s+', ' ', raw)
    return raw.strip()[:7000]

def get_url_text(url):
    try:
        proxy = "https://api.allorigins.win/get?url=" + requests.utils.quote(url)
        r = requests.get(proxy, timeout=12)
        if r.ok:
            data = r.json()
            return clean_html(data.get("contents", "")), ""
    except Exception as e:
        return "", str(e)
    return "", "Could not fetch the URL."

def analyze_text(ai_text, trusted=""):
    if trusted:
        system_msg = PROMPT_WITH_SOURCE
        user_msg   = f"AI TEXT:\n{ai_text[:4000]}\n\nREFERENCE:\n{trusted[:4000]}"
    else:
        system_msg = PROMPT_NO_SOURCE
        user_msg   = f"Check this text:\n{ai_text[:6000]}"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    body = {
        "model": MODEL,
        "temperature": 0.1,
        "max_tokens": 1200,
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user",   "content": user_msg}
        ]
    }

    resp = requests.post(GROQ_URL, headers=headers, json=body, timeout=30)

    if resp.status_code == 429:
        raise Exception("Rate limit hit. Wait a moment and try again.")
    if not resp.ok:
        raise Exception(f"API error: {resp.status_code}")

    reply = resp.json()["choices"][0]["message"]["content"]
    reply = re.sub(r"```json|```", "", reply).strip()

    # find json object in case there's extra text
    match = re.search(r'\{.*\}', reply, re.S)
    if match:
        reply = match.group(0)

    return json.loads(reply)

def show_results(data, source, used_trusted):
    claims = data.get("claims", [])
    score  = round(data.get("trustScore", 0))
    note   = data.get("summary", "")

    # show source label
    if source and source != "Pasted text":
        st.caption(f"📄 Source: {source[:80]}")

    if used_trusted:
        st.info("🛡️ Claims verified against your trusted source.")
    else:
        st.info("🤖 Claims verified using AI knowledge.")

    # trust score + stats
    s = sum(1 for c in claims if c.get("verdict") == "SUPPORTED")
    c = sum(1 for c in claims if c.get("verdict") == "CONTRADICTED")
    u = sum(1 for c in claims if c.get("verdict") == "UNVERIFIABLE")

    col1, col2 = st.columns([1, 3])
    with col1:
        if score >= 75:   color = "#3fb950"
        elif score >= 50: color = "#d29922"
        else:             color = "#f85149"

        st.markdown(f"""
        <div style="text-align:center; padding:10px;">
          <div style="font-size:48px; font-weight:700; color:{color};">{score}</div>
          <div style="font-size:12px; color:#8b949e;">Trust Score</div>
        </div>""", unsafe_allow_html=True)

    with col2:
        if score >= 75:   label = "✅ High Reliability"
        elif score >= 50: label = "⚠️ Moderate Reliability"
        else:             label = "❌ Low Reliability"

        st.markdown(f"### {label}")
        st.caption(note)
        m1, m2, m3 = st.columns(3)
        m1.metric("Supported",    s)
        m2.metric("Contradicted", c)
        m3.metric("Unverifiable", u)

    st.divider()
    st.markdown("**Claim-by-Claim Results:**")

    for item in claims:
        verdict  = item.get("verdict", "UNVERIFIABLE")
        pct      = round(item.get("confidence", 0))
        claim_t  = item.get("claim", "")
        evidence = item.get("evidence", "")

        if verdict == "SUPPORTED":
            v_class = "supported"
            bar_col = "#3fb950"
        elif verdict == "CONTRADICTED":
            v_class = "contradicted"
            bar_col = "#f85149"
        else:
            v_class = "unverifiable"
            bar_col = "#d29922"

        st.markdown(f"""
        <div class="result-box">
          <span class="{v_class}">{verdict}</span>
          <p style="margin:8px 0 4px; color:#c9d1d9; font-size:14px;">{claim_t}</p>
          <p style="margin:0; color:#8b949e; font-size:13px; border-left:2px solid #30363d; padding-left:10px;">{evidence}</p>
          <div style="margin-top:10px; display:flex; align-items:center; gap:8px;">
            <span style="font-size:12px; color:#8b949e; width:90px;">Confidence</span>
            <div style="flex:1; height:5px; background:#30363d; border-radius:3px;">
              <div style="width:{pct}%; height:100%; background:{bar_col}; border-radius:3px;"></div>
            </div>
            <span style="font-size:12px; color:#8b949e;">{pct}%</span>
          </div>
        </div>""", unsafe_allow_html=True)


# ===================== MAIN APP =====================

st.markdown("## 🔍 Hallucination in AI Generated Text")
st.markdown("---")

# init session state
for key in ["trusted_text", "trusted_label", "last_result", "last_source"]:
    st.session_state.setdefault(key, "")
st.session_state.setdefault("last_trusted", False)

ai_text      = ""
source_label = "Pasted text"

# -------- STEP 1: input text --------
st.markdown("### Step 1 — Enter AI-Generated Text")

input_tab, file_tab = st.tabs(["✏️ Paste Text", "📄 Upload File"])

with input_tab:
    ai_text_input = st.text_area(
        "Paste text here",
        height=150,
        placeholder="Paste the AI-generated text you want to check...",
        label_visibility="collapsed"
    )
    if ai_text_input.strip():
        ai_text = ai_text_input.strip()

with file_tab:
    up_file = st.file_uploader("Upload PDF or TXT", type=["pdf", "txt"])
    if up_file:
        file_content = read_file(up_file)
        if file_content:
            st.success(f"Loaded: {up_file.name}")
            edited = st.text_area(
                "Edit if needed before analyzing:",
                value=file_content,
                height=160,
                label_visibility="collapsed"
            )
            if edited.strip():
                ai_text      = edited.strip()
                source_label = up_file.name
        else:
            st.error("Couldn't read the file. Make sure PDF has text (not scanned).")

st.markdown("---")

# -------- STEP 2: trusted source --------
st.markdown("### Step 2 — Add Trusted Source *(optional)*")
st.caption("If you add a trusted source, claims will be checked against it. Otherwise AI knowledge is used.")

t1, t2, t3 = st.tabs(["📎 Upload File", "🔗 URL", "📋 Paste Text"])

with t1:
    t_file = st.file_uploader("Trusted file", type=["pdf", "txt"], key="tfile")
    if t_file:
        t_content = read_file(t_file)
        if t_content:
            st.session_state["trusted_text"]  = t_content
            st.session_state["trusted_label"] = t_file.name
            st.success(f"Trusted file loaded: {t_file.name}")

with t2:
    col_url, col_btn = st.columns([4, 1])
    url_val = col_url.text_input("Enter URL", placeholder="https://wikipedia.org/...", label_visibility="collapsed")
    if col_btn.button("Fetch"):
        if url_val:
            with st.spinner("Fetching..."):
                fetched, err = get_url_text(url_val)
            if err:
                st.error(f"Failed: {err}")
            else:
                st.session_state["trusted_text"]  = fetched
                st.session_state["trusted_label"] = url_val
                st.success(f"Fetched {len(fetched)} characters from URL.")

with t3:
    paste_val = st.text_area(
        "Paste trusted text",
        height=120,
        placeholder="Paste text from a textbook, Wikipedia, or any trusted source...",
        label_visibility="collapsed"
    )
    if paste_val.strip():
        st.session_state["trusted_text"]  = paste_val.strip()
        st.session_state["trusted_label"] = "Pasted reference"

# show trusted source status
if st.session_state["trusted_text"]:
    c1, c2 = st.columns([5, 1])
    c1.success(f"🛡️ Trusted source ready: {st.session_state['trusted_label'][:50]}")
    if c2.button("Remove"):
        st.session_state["trusted_text"]  = ""
        st.session_state["trusted_label"] = ""
        st.rerun()

st.markdown("---")

# -------- ANALYZE button --------
col_analyze, col_clear = st.columns([4, 1])

go = col_analyze.button(
    "🔍 Analyze for Hallucinations",
    use_container_width=True,
    disabled=(not ai_text.strip())
)

if col_clear.button("🗑 Clear", use_container_width=True):
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.rerun()

if not ai_text.strip():
    st.caption("Add some text in Step 1 first.")

# -------- RUN ANALYSIS --------
if go and ai_text.strip():
    trusted = st.session_state.get("trusted_text", "").strip()

    bar  = st.progress(0)
    msg  = st.empty()

    msg.text("Extracting claims...")
    bar.progress(25)
    time.sleep(0.4)

    msg.text("Verifying claims...")
    bar.progress(60)

    try:
        result = analyze_text(ai_text, trusted)
        bar.progress(100)
        time.sleep(0.2)
        bar.empty()
        msg.empty()

        st.session_state["last_result"]  = result
        st.session_state["last_source"]  = source_label
        st.session_state["last_trusted"] = bool(trusted)

    except json.JSONDecodeError:
        bar.empty(); msg.empty()
        st.error("Couldn't read the model response. Try again.")
    except Exception as e:
        bar.empty(); msg.empty()
        st.error(f"Error: {e}")

# -------- SHOW RESULTS --------
if st.session_state.get("last_result"):
    st.divider()
    show_results(
        st.session_state["last_result"],
        st.session_state.get("last_source", ""),
        st.session_state.get("last_trusted", False)
    )
