import streamlit as st
from api_client import api_client
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Home", page_icon="🏠",layout="wide")

st.markdown("""
    <style>
        [data-testid="stSidebar"][aria-expanded="true"] > div:first-child {
            
        }
    </style>
""", unsafe_allow_html=True)


# --- SIDEBAR ---
st.sidebar.page_link("pages/Homepage.py", label="🏠 Homepage", help='Return to the homepage')
st.sidebar.page_link("pages/Add Questions.py", label="➕ Add Questions", help='Add new questions to the bank')
st.sidebar.page_link("pages/Shop.py", label="🔍 Shop", help='Browse and purchase questions')
st.sidebar.page_link("pages/My Cart.py", label="🛒 My Cart", help='View items in your cart')
st.sidebar.page_link("pages/Workspace.py", label="📋 Workspace", help='Organize, assemble and edit your papers')
st.sidebar.page_link("pages/Bookmark.py", label="🔖 Bookmarks", help='View your bookmarked questions')
st.sidebar.page_link("pages/My Profile.py", label="👤 My Profile", help='View and edit your profile')

st.sidebar.markdown("---")

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.logged_in = False
    st.switch_page("Login.py")

# --- DATA ---
def safe_get(d,*keys,default=None):
    cur=d
    try:
        for k in keys:
            cur=cur[k]
        return cur
    except Exception:
        return default

if "token" in st.session_state and st.session_state["token"]:
    api_client.set_token(st.session_state["token"])

with st.spinner("Fetching dashboard data..."):
    # user profile (may return None if not logged in)
    user = api_client.get_current_user()

    # questions
    try:
        qs = api_client.get_questions(page=1, size=1)
    except Exception:
        qs = {"items": [], "total": 0}


    # assemblies (exams/papers)
    try:
        assemblies = api_client.get_assemblies()
    except Exception:
        assemblies = {"items": []}


    # cart
    try:
        cart = api_client.get_cart()
    except Exception:
        cart = {"items": [], "count": 0}

# --- HEADER ---
st.markdown("<h1 style='text-align:center;'>Quiz Arena</h1>", unsafe_allow_html=True)
st.divider()

# --- MAIN LAYOUT ---
col1, col2 = st.columns([2, 1])

# ---- LEFT PANEL (Main Functions) ----
with col1:
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("### 📝 Add/Create Questions")
        st.write("Type | Upload File | Take picture")
        if st.button("➕ Add New"):
            st.switch_page("pages/Add Questions.py")

    with c2:
        st.markdown("### 🛒 Question Shopping")
        st.text_input("Quick Search", placeholder="Search by keyword, concept, or difficulty")
        if st.button("🛒 Shop for questions"):
            st.switch_page("pages/Shop.py")

    c3, c4 = st.columns(2)

    with c3:
        st.markdown("### 🔖 View Bookmarks")
        if st.button("🔖 View Bookmarked questions"):
            st.switch_page("pages/Bookmark.py")

    with c4:
        st.markdown("### 📄 Edit Papers")
        if st.button("📄 View Workspace page"):
            st.switch_page("pages/Workspace.py")

# ---- RIGHT PANEL (User Statistics) ----
with col2:
    st.markdown("### 📊 User Statistics")

    last_change = None
    try:
        items = assemblies.get('items') or []
        if items:
            dates = []
            for a in items:
                for key in ('updated_at', 'modified', 'last_modified', 'created_at'):
                    if key in a and a[key]:
                        try:
                            dates.append(datetime.fromisoformat(a[key]))
                        except Exception:
                            pass
            if dates:
                last_change = max(dates)
    except Exception:
        last_change = None

    if not last_change and user:
        for key in ('last_login', 'last_change', 'updated_at'):
            v = user.get(key)
            if v:
                try:
                    last_change = datetime.fromisoformat(v)
                    break
                except Exception:
                    pass

    if last_change:
        delta = datetime.utcnow() - last_change
        hrs = int(delta.total_seconds() // 3600)
        last_str = f"{hrs} hours ago" if hrs < 48 else last_change.strftime('%Y-%m-%d %H:%M')
    else:
        last_str = "—"
    questions_count = 0
    if isinstance(qs, dict):
        questions_count = qs.get('total') or (len(qs.get('items') or []))

    # Papers in progress (assemblies count)
    assembly_items = assemblies.get("items") or []
    seen_titles = set()
    unique_assemblies = []
    for a in assembly_items:
        title = a.get("title", "").strip()
        if title and title not in seen_titles:
            seen_titles.add(title)
            unique_assemblies.append(a)

    papers_in_progress = len(unique_assemblies)

    # Cart count
    if 'cart_items' not in st.session_state:
        st.session_state.cart_items = []
    cart_count = len(st.session_state.cart_items)

    st.metric("Last Change Made", last_str)
    st.metric("Questions Contributed", str(questions_count))
    st.metric("Papers In Progress", str(papers_in_progress))
    st.metric("Items in Cart", str(cart_count))    
    
    st.markdown("#### Activity (last 5 days)")
    try:
        # build simple day buckets
        today = datetime.utcnow().date()
        days = [(today - timedelta(days=i)) for i in range(4, -1, -1)]
        counts = {d: 0 for d in days}
        for a in assemblies.get('items') or []:
            for key in ('created_at', 'created'):
                if key in a and a[key]:
                    try:
                        d = datetime.fromisoformat(a[key]).date()
                        if d in counts:
                            counts[d] += 1
                    except Exception:
                        pass
        chart_data = {"Date": [d.isoformat() for d in days], "Events": [counts[d] for d in days]}
        st.bar_chart({"Events": chart_data['Events']})
    except Exception:
        st.write("No recent activity to show.")
    st.markdown("#### Average Difficulty Across Exams")
    try:
        q_sample = api_client.get_questions(page=1, size=20)
        diffs = []
        for q in q_sample.get('items', [])[:20]:
            d = q.get('difficulty')
            try:
                diffs.append(float(d))
            except Exception:
                if isinstance(d, str):
                    mapping = {'easy': 0.3, 'medium': 0.6, 'hard': 0.9}
                    diffs.append(mapping.get(d.lower(), 0.5))
        avg = sum(diffs) / len(diffs) if diffs else 0.0
        st.progress(min(max(avg, 0.0), 1.0))
    except Exception:
        st.progress(0.0)
