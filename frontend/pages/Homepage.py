import streamlit as st

# --- PAGE CONFIG ---
st.set_page_config(page_title="Home", page_icon="🏠",layout="wide")

st.markdown("""
    <style>
        [data-testid="stSidebar"][aria-expanded="true"] > div:first-child {
            
        }
    </style>
""", unsafe_allow_html=True)

# --- SIDEBAR ---
with st.sidebar:
    st.title("📚 QuizArena")
    st.markdown("---")
    
    if st.button("🏠 Homepage", use_container_width=True):
        st.switch_page("pages/Homepage.py")
    
    if st.button("🔍 Question Shopping", use_container_width=True):
        st.switch_page("pages/Shop.py")

    if st.button("🛒 My Cart", use_container_width=True):
        st.switch_page("pages/My Cart.py")
    
    if st.button("📋 Assembly", use_container_width=True):
        st.switch_page("pages/Assembly.py")
    
    if st.button("👤 My Profile", use_container_width=True):
        st.switch_page("pages/My Profile.py")
    

    
        st.markdown("---")
        
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.switch_page("Login.py")

# --- HEADER ---
st.markdown("<h1 style='text-align:center;'>Quiz Bank Portal</h1>", unsafe_allow_html=True)
st.divider()

# --- MAIN LAYOUT ---
col1, col2 = st.columns([2, 1])

# ---- LEFT PANEL (Main Functions) ----
with col1:
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("### 📝 Create Questions")
        st.write("Type | Upload File | Take picture")
        if st.button("➕ Create New"):
            st.switch_page("pages/Create Questions.py")

    with c2:
        st.markdown("### 🛒 Question Shopping")
        st.text_input("Quick Search", placeholder="Search by keyword, concept, or difficulty")
        if st.button("🛒 Shop for questions"):
            st.switch_page("pages/Shop.py")

    c3, c4 = st.columns(2)

    with c3:
        st.markdown("### 🔖 View Bookmarks")
        st.write("Your top saved questions:")
        st.markdown("1️⃣ Question A\n\n2️⃣ Question B\n\n3️⃣ Question C\n\n4️⃣ Question D")
        if st.button("🔖 View Bookmarked questions"):
            st.switch_page("pages/Bookmark.py")

    with c4:
        st.markdown("### 📄 Assemble Papers")
        st.write("Recently worked-on drafts:")
        st.markdown("🅐 Midterm 1\n\n🅑 Capstone Quiz\n\n🅒 Mock Exam\n\n🅓 Final Paper")
        if st.button("📄 View Assembly page"):
            st.switch_page("pages/Assembly.py")

# ---- RIGHT PANEL (User Statistics) ----
with col2:
    st.markdown("### 📊 User Statistics")

    st.metric("Last Change Made", "2 hours ago")
    st.metric("Questions Contributed", "46")
    st.metric("Papers In Progress", "3")

    st.markdown("#### Activity (last 5 days)")
    st.bar_chart({"Hours": [3, 5, 2, 4, 6]})

    st.markdown("#### Average Difficulty Across Exams")
    st.progress(0.65)

    st.markdown("#### Most Shopped Topics")
    st.write("• Regression\n• Hypothesis Testing\n• Python Basics")
