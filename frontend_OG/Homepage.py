import streamlit as st

# --- PAGE CONFIG ---
#st.set_page_config(page_title="Quiz Bank Portal", layout="wide")
st.set_page_config(page_title="Home", page_icon="🏠",layout="wide")


# --- SIDEBAR NAVIGATION ---
#st.sidebar.title("Navigation")
pages = [
    "Home Page",
    "View Cart",
    "View Bookmarks",
    "Create Questions",
    "Question Shopping",
    "Assembly",
    "Notifications",
    "Visit Discussions",
    "View Documentation",
    "My Profile",
]
st.sidebar.page_link("pages/Assembly.py", label="Assembly")
#selected_page = st.sidebar.radio("Go to:", pages)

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
            st.info("Redirecting to Create Questions page...")

    with c2:
        st.markdown("### 🛒 Question Shopping")
        st.text_input("Quick Search", placeholder="Search by keyword, concept, or difficulty")
        if st.button("🛒 Shop for questions"):
            st.info("Redirecting to Question Shopping page...")

    c3, c4 = st.columns(2)

    with c3:
        st.markdown("### 🔖 View Bookmarks")
        st.write("Your top saved questions:")
        st.markdown("1️⃣ Question A\n\n2️⃣ Question B\n\n3️⃣ Question C\n\n4️⃣ Question D")
        if st.button("🔖 View Bookmarked questions"):
            st.info("Redirecting to Bookmarks page...")

    with c4:
        st.markdown("### 📄 Assemble Papers")
        st.write("Recently worked-on drafts:")
        st.markdown("🅐 Midterm 1\n\n🅑 Capstone Quiz\n\n🅒 Mock Exam\n\n🅓 Final Paper")
        if st.button("📄 View Assembly page"):
            st.info("Redirecting to Assembly page...")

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
