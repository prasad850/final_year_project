import streamlit as st
import requests
import uuid

API = "http://localhost:8000"
st.set_page_config(page_title="Nova Memory Agent", page_icon="🧠", layout="wide")

# ── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
    :root {
        --nova-ink: #172033;
        --nova-muted: #697386;
        --nova-primary: #6558d3;
        --nova-primary-dark: #4d43b5;
        --nova-lilac: #f1efff;
        --nova-border: #e6e8f0;
        --nova-surface: #ffffff;
        --nova-bg: #f7f8fc;
    }

    .stApp {
        background: linear-gradient(135deg, #f8f9fd 0%, #f4f3fc 100%);
        color: var(--nova-ink);
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] { max-width: 1180px; padding-top: 2rem; }
    [data-testid="stSidebar"] {
        background: #171a2b;
        border-right: 0;
    }
    [data-testid="stSidebar"] * { color: #edf0ff; }
    [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.12); }
    [data-testid="stSidebar"] .stButton button {
        background: transparent;
        border: 1px solid transparent;
        color: #dce0f5;
        text-align: left;
        transition: .2s ease;
    }
    [data-testid="stSidebar"] .stButton button:hover {
        background: rgba(255,255,255,.08);
        border-color: rgba(255,255,255,.16);
        color: #fff;
    }
    [data-testid="stSidebar"] .stButton button[kind="primary"] {
        background: var(--nova-primary);
        border-color: var(--nova-primary);
        color: #fff;
    }
    .nova-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        margin: 0 0 2.25rem;
        color: #fff;
        font-size: 1.2rem;
        font-weight: 800;
        letter-spacing: -.02em;
    }
    .nova-brand-mark {
        display: grid;
        place-items: center;
        width: 34px;
        height: 34px;
        border-radius: 11px;
        background: linear-gradient(135deg, #887cff, #5b50d0);
        box-shadow: 0 8px 20px rgba(101,88,211,.35);
    }
    .eyebrow {
        color: var(--nova-primary);
        font-size: .75rem;
        font-weight: 800;
        letter-spacing: .12em;
        text-transform: uppercase;
        margin-bottom: .8rem;
    }
    .hero-title {
        max-width: 780px;
        font-size: clamp(2.6rem, 6vw, 4.8rem);
        font-weight: 850;
        color: var(--nova-ink);
        letter-spacing: -.065em;
        line-height: .98;
        margin: 0 0 1.25rem;
    }
    .hero-highlight {
        background: linear-gradient(100deg, #6558d3, #a06fe8);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    }
    .hero-sub {
        max-width: 650px;
        color: var(--nova-muted);
        font-size: 1.08rem;
        line-height: 1.7;
        margin-bottom: 2.75rem;
    }
    .feature-card {
        min-height: 165px;
        background: rgba(255,255,255,.84);
        border: 1px solid var(--nova-border);
        border-radius: 18px;
        padding: 24px;
        box-shadow: 0 12px 30px rgba(38,42,76,.06);
        transition: transform .2s ease, box-shadow .2s ease;
    }
    .feature-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 18px 36px rgba(38,42,76,.1);
    }
    .feature-icon {
        display: grid;
        place-items: center;
        width: 38px;
        height: 38px;
        border-radius: 12px;
        background: var(--nova-lilac);
        color: var(--nova-primary);
        font-weight: 800;
        margin-bottom: 18px;
    }
    .feature-title { font-size: 1.12rem; font-weight: 750; color: var(--nova-ink); margin-bottom: 7px; }
    .feature-text { color: var(--nova-muted); font-size: .9rem; line-height: 1.55; }
    .section-label { color: var(--nova-ink); font-size: 1.3rem; font-weight: 750; margin: 2rem 0 1rem; }
    .benchmark-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 14px;
        margin: 2.2rem 0 .5rem;
    }
    .benchmark-card {
        position: relative;
        overflow: hidden;
        background: #fff;
        border: 1px solid var(--nova-border);
        border-radius: 18px;
        padding: 20px 22px;
        box-shadow: 0 10px 24px rgba(38,42,76,.05);
    }
    .benchmark-card:after {
        content: "";
        position: absolute;
        right: -24px;
        top: -30px;
        width: 92px;
        height: 92px;
        border-radius: 50%;
        background: var(--nova-lilac);
    }
    .benchmark-card.rag:after { background: #e8f7f1; }
    .benchmark-label {
        color: var(--nova-muted);
        font-size: .78rem;
        font-weight: 750;
        letter-spacing: .04em;
        text-transform: uppercase;
    }
    .benchmark-value {
        color: var(--nova-ink);
        font-size: 2.3rem;
        font-weight: 850;
        letter-spacing: -.06em;
        line-height: 1;
        margin: 10px 0 7px;
    }
    .benchmark-card.rag .benchmark-value { color: #159570; }
    .benchmark-note { color: var(--nova-muted); font-size: .8rem; }
    .role-card {
        min-height: 126px;
        background: #fff;
        border: 1px solid var(--nova-border);
        border-radius: 16px 16px 0 0;
        padding: 20px 20px 12px;
        box-shadow: 0 10px 24px rgba(38,42,76,.05);
    }
    .role-name { color: var(--nova-ink); font-weight: 800; font-size: 1.05rem; margin-bottom: 5px; }
    .role-description { color: var(--nova-muted); font-size: .82rem; line-height: 1.45; }
    .role-action .stButton button {
        border-radius: 0 0 16px 16px;
        border-top: 0;
        min-height: 2.7rem;
    }
    .page-title { letter-spacing: -.035em; font-weight: 800; }
    .page-subtitle { color: var(--nova-muted); margin-top: -.5rem; margin-bottom: 1.8rem; }
    [data-testid="stChatMessage"] {
        border: 1px solid var(--nova-border);
        border-radius: 18px;
        padding: 1rem 1.15rem;
        background: rgba(255,255,255,.78);
        box-shadow: 0 8px 24px rgba(38,42,76,.045);
        margin-bottom: .75rem;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
        background: #fff;
    }
    [data-testid="stChatInput"] {
        border-top: 0;
        background: transparent;
        padding: .5rem 0 1.25rem;
    }
    [data-testid="stChatInput"] > div {
        border: 0 !important;
        background: transparent !important;
    }
    [data-testid="stChatInput"] textarea {
        min-height: 54px;
        border: 1px solid #d8d5ef !important;
        border-radius: 17px !important;
        background: #fff !important;
        padding: 16px 58px 16px 18px !important;
        box-shadow: 0 10px 28px rgba(38,42,76,.1) !important;
        font-size: .95rem !important;
    }
    [data-testid="stChatInput"] textarea:focus {
        border-color: var(--nova-primary) !important;
        box-shadow: 0 0 0 3px rgba(101,88,211,.13), 0 10px 28px rgba(38,42,76,.1) !important;
    }
    [data-testid="stChatInput"] button {
        right: 10px;
        bottom: 10px;
        border-radius: 11px !important;
        background: var(--nova-primary) !important;
        color: #fff !important;
    }
    .stButton button, .stDownloadButton button {
        border-radius: 10px;
        font-weight: 650;
        transition: transform .15s ease, box-shadow .15s ease;
    }
    .stButton button:hover { transform: translateY(-1px); }
    [data-testid="stMetric"] {
        background: #fff;
        border: 1px solid var(--nova-border);
        border-radius: 14px;
        padding: 1rem;
    }
    [data-testid="stExpander"] {
        border: 1px solid var(--nova-border);
        border-radius: 14px;
        background: rgba(255,255,255,.72);
    }
    [data-testid="stAlert"] { border-radius: 12px; }
    .role-caption { color: #aeb5d8; font-size: .75rem; margin-top: -.5rem; margin-bottom: 1.5rem; }
    @media (max-width: 767px) {
        [data-testid="stMainBlockContainer"] { padding: 1rem; }
        .hero-title { font-size: 3rem; }
        .feature-card { min-height: auto; margin-bottom: .75rem; }
        .benchmark-grid { grid-template-columns: 1fr; }
    }
</style>
""", unsafe_allow_html=True)

# ── 1. Session State ──────────────────────────────────────────
if "role" not in st.session_state:
    st.session_state.role = None

if "chats" not in st.session_state:
    st.session_state.chats = {}
    
if "expert_inbox" not in st.session_state:
    st.session_state.expert_inbox = []

# ── 2. Landing Page (Inspired by image) ───────────────────────
if st.session_state.role is None:
    st.markdown('<div class="eyebrow">Knowledge intelligence platform</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-title">Remember the <span class="hero-highlight">why</span><br>behind every decision.</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Nova connects documents, decisions, and people using a Knowledge Graph. Employees ask, experts review, and the system learns.</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="feature-card"><div class="feature-icon">01</div><div class="feature-title">Capture</div><div class="feature-text">Record decisions, owners, and reasons from raw documents using LLMs.</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="feature-card"><div class="feature-icon">02</div><div class="feature-title">Route</div><div class="feature-text">When the AI doesn\'t know, it queries Neo4j to find the exact human expert.</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="feature-card"><div class="feature-icon">03</div><div class="feature-title">Save</div><div class="feature-text">Experts save answers to permanent memory, making the system smarter instantly.</div></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="benchmark-grid">'
        '<div class="benchmark-card"><div class="benchmark-label">LLM only</div>'
        '<div class="benchmark-value">10%</div><div class="benchmark-note">Baseline answer accuracy</div></div>'
        '<div class="benchmark-card rag"><div class="benchmark-label">Nova RAG</div>'
        '<div class="benchmark-value">60%</div><div class="benchmark-note">Accuracy with retrieved company context</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    
    st.markdown('<div class="section-label">Choose your workspace</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="role-card"><div class="role-name">👤 Guest</div><div class="role-description">Explore public documents and discover how Nova works.</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="role-action">', unsafe_allow_html=True)
        if st.button("Continue as Guest", use_container_width=True, type="primary", key="role_guest"):
            st.session_state.role = "Guest"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="role-card"><div class="role-name">🧑‍💻 Employee</div><div class="role-description">Ask questions, find context, and connect with the right expert.</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="role-action">', unsafe_allow_html=True)
        if st.button("Continue as Employee", use_container_width=True, type="primary", key="role_employee"):
            st.session_state.role = "Employee"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="role-card"><div class="role-name">👑 Project Head</div><div class="role-description">Review routed questions and turn expertise into memory.</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="role-action">', unsafe_allow_html=True)
        if st.button("Continue as Project Head", use_container_width=True, type="primary", key="role_head"):
            st.session_state.role = "Head"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ── 3. Sidebar ────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="nova-brand"><div class="nova-brand-mark">✦</div>Nova Memory</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="role-caption">Signed in as <strong>{st.session_state.role}</strong></div>', unsafe_allow_html=True)
    if st.button("🚪 Logout / Switch Role"):
        st.session_state.role = None
        st.session_state.chats = {}
        st.session_state.current_chat = None
        st.rerun()
    
    st.markdown("---")
    
    if st.session_state.role in ["Employee", "Guest"]:
        if st.button("➕ New Chat", use_container_width=True, type="primary"):
            new_id = str(uuid.uuid4())
            st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
            st.session_state.current_chat = new_id
            st.rerun()

        st.markdown("### Recent Chats")
        for chat_id, chat_data in reversed(list(st.session_state.chats.items())):
            is_active = chat_id == st.session_state.get("current_chat")
            if st.button(f"💬 {chat_data['title']}", key=chat_id, use_container_width=True, type="primary" if is_active else "secondary"):
                st.session_state.current_chat = chat_id
                st.rerun()

# ── 4. Head Account (Inbox) ───────────────────────────────────
if st.session_state.role == "Head":
    st.markdown('<div class="eyebrow">Knowledge queue</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Project Head Inbox</h1>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Answer questions routed by employees. Your expertise becomes permanent memory.</div>', unsafe_allow_html=True)
    
    if len(st.session_state.expert_inbox) == 0:
        st.info("No pending questions. (Log in as Employee, ask a question, and click 'Send to Expert' to test this).")
    
    # Iterate over a copy of the list to safely remove items
    for idx, item in enumerate(list(st.session_state.expert_inbox)):
        with st.expander(f"❓ {item['question']} (Asked to {item['expert_name']})", expanded=True):
            answer = st.text_area("Your Answer", key=f"ans_{idx}")
            if st.button("💾 Save to Permanent Memory", key=f"save_{idx}", type="primary"):
                requests.post(f"{API}/save", json={
                    "question": item['question'],
                    "answer": answer,
                    "person": item['expert_name']
                })
                st.success("✅ Saved! This answer will now appear in the Employee's chat.")
                st.session_state.expert_inbox.pop(idx)
                st.rerun()

# ── 5. Chat Interface (Employee & Guest) ──────────────────────
elif st.session_state.role in ["Employee", "Guest"]:
    
    # Ensure a chat exists
    if not st.session_state.chats:
        new_id = str(uuid.uuid4())
        st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
        st.session_state.current_chat = new_id

    if "current_chat" not in st.session_state or st.session_state.current_chat not in st.session_state.chats:
        st.session_state.current_chat = list(st.session_state.chats.keys())[0]

    chat_id = st.session_state.current_chat
    current_chat = st.session_state.chats[chat_id]
    
    st.markdown('<div class="eyebrow">Workspace / Conversation</div>', unsafe_allow_html=True)
    st.markdown(f'<h1 class="page-title">💬 {current_chat["title"]}</h1>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Ask Nova about decisions, projects, and the people behind them.</div>', unsafe_allow_html=True)

    # 1. Render History
    for msg_idx, msg in enumerate(current_chat["messages"]):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
            if msg["role"] == "assistant" and "data" in msg:
                data = msg["data"]
                if data.get("escalate"):
                    st.warning(f"🤔 I don't know. (confidence: {data.get('confidence', 0)})")
                    if data.get("expert"):
                        expert = data["expert"]
                        st.info(f"👤 **Suggested Expert: {expert['name']}**\n\n*{expert['reason']}*")
                        
                        if st.session_state.role == "Employee":
                            if st.button(f"📨 Send to {expert['name']}", key=f"hist_send_{msg_idx}"):
                                st.session_state.expert_inbox.append({
                                    "question": current_chat["messages"][msg_idx-1]["content"], 
                                    "expert_name": expert['name']
                                })
                                st.success("Question sent to Head's Inbox! (Switch role to Head to answer).")
                else:
                    st.caption(f"Confidence: {data.get('confidence', 0)}")
                
                if data.get("citations"):
                    with st.expander("📚 Sources"):
                        for c in data["citations"]:
                            st.markdown(f"**{c['source']}** — {c['text']}")

    # 2. Chat Input
    if prompt := st.chat_input("Ask Nova about a decision, project, or expert..."):
        # Auto-title update
        if len(current_chat["messages"]) == 0:
            current_chat["title"] = prompt[:30] + "..." if len(prompt) > 30 else prompt

        # Append user message immediately
        current_chat["messages"].append({"role": "user", "content": prompt})
        
        # 3. Display live user message and AI response
        with st.chat_message("assistant"):
            with st.spinner("Searching..."):
                response = requests.post(f"{API}/ask", json={
                    "question": prompt,
                    "role": st.session_state.role
                })
                data = response.json()
                
                st.markdown(data["answer"])
                if data.get("escalate"):
                    st.warning(f"🤔 I don't know. (confidence: {data.get('confidence', 0)})")
                    if data.get("expert"):
                        expert = data["expert"]
                        st.info(f"👤 **Suggested Expert: {expert['name']}**\n\n*{expert['reason']}*")
                        
                        if st.session_state.role == "Employee":
                            if st.button(f"📨 Send to {expert['name']}", key=f"live_send_{len(current_chat['messages'])}"):
                                st.session_state.expert_inbox.append({
                                    "question": prompt,
                                    "expert_name": expert['name']
                                })
                                st.success("Question sent to Head's Inbox! (Logout and switch to Head to answer).")
                else:
                    st.caption(f"Confidence: {data.get('confidence', 0)}")
                    
                if data.get("citations"):
                    with st.expander("📚 Sources"):
                        for c in data["citations"]:
                            st.markdown(f"**{c['source']}** — {c['text']}")

                # Save assistant message to state
                current_chat["messages"].append({
                    "role": "assistant", 
                    "content": data["answer"],
                    "data": data
                })
        
        # Force a rerun so the sidebar title updates immediately
        st.rerun()