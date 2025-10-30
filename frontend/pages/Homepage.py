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
st.sidebar.page_link("pages/Homepage.py", label="🏠 Homepage", help='Return to the homepage')
st.sidebar.page_link("pages/Shop.py", label="🔍 Question Shopping", help='Browse and purchase questions')
st.sidebar.page_link("pages/My Cart.py", label="🛒 My Cart", help='View items in your cart')
st.sidebar.page_link("pages/Workspace.py", label="📋 Workspace", help='Organize, assemble and edit your papers')
st.sidebar.page_link("pages/My Profile.py", label="👤 My Profile", help='View and edit your profile')
st.sidebar.page_link("pages/Bookmark.py", label="🔖 Bookmarks", help='View your bookmarked questions')
st.sidebar.page_link("pages/Add Questions.py", label="➕ Add Questions", help='Add new questions to the bank')

st.sidebar.markdown("---")

if st.sidebar.button("🚪 Logout", use_container_width=True):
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
        st.write("Your top saved questions:")
        st.markdown("1️⃣ Question A\n\n2️⃣ Question B\n\n3️⃣ Question C\n\n4️⃣ Question D")
        if st.button("🔖 View Bookmarked questions"):
            st.switch_page("pages/Bookmark.py")

    with c4:
        st.markdown("### 📄 Edit Papers")
        st.write("Recently worked-on drafts:")
        st.markdown("🅐 Midterm 1\n\n🅑 Capstone Quiz\n\n🅒 Mock Exam\n\n🅓 Final Paper")
        if st.button("📄 View Workspace page"):
            st.switch_page("pages/Workspace.py")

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
