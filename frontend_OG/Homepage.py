"""
Wrapper entrypoint named `Homepage.py` so Streamlit can be started using that name.

This script delegates to the actual Home.py located in the subfolder so users
can run `streamlit run frontend_OG/Homepage.py` (matching the expected page name).
"""
import runpy
import os
import sys

HERE = os.path.dirname(__file__)

# Path to the real Home.py (keep in sync if you reorganise pages)
candidate = os.path.join(HERE, "josh - login, signup, forgot_password, my_cart", "Home.py")

if not os.path.exists(candidate):
    # Try other likely locations
    alt = os.path.join(HERE, "Home.py")
    if os.path.exists(alt):
        candidate = alt

if not os.path.exists(candidate):
    sys.stderr.write(f"Unable to find Home.py entrypoint. Checked: {candidate}\n")
    raise SystemExit(1)

# Execute the target page as the main module so Streamlit treats this file as
# the page entrypoint.
runpy.run_path(candidate, run_name="__main__")
import streamlit as st

# --- PAGE CONFIG ---
st.set_page_config(page_title="Home", page_icon="🏠",layout="wide")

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
            st.switch_page("Create Questions")

    with c2:
        st.markdown("### 🛒 Question Shopping")
        st.text_input("Quick Search", placeholder="Search by keyword, concept, or difficulty")
        if st.button("🛒 Shop for questions"):
            st.switch_page("Shop")

    c3, c4 = st.columns(2)

    with c3:
        st.markdown("### 🔖 View Bookmarks")
        st.write("Your top saved questions:")
        st.markdown("1️⃣ Question A\n\n2️⃣ Question B\n\n3️⃣ Question C\n\n4️⃣ Question D")
        if st.button("🔖 View Bookmarked questions"):
            st.switch_page("Bookmark")

    with c4:
        st.markdown("### 📄 Assemble Papers")
        st.write("Recently worked-on drafts:")
        st.markdown("🅐 Midterm 1\n\n🅑 Capstone Quiz\n\n🅒 Mock Exam\n\n🅓 Final Paper")
        if st.button("📄 View Assembly page"):
            st.switch_page("Assembly")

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
