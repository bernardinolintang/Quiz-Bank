import streamlit as st
import pandas as pd

st.set_page_config(page_title="My Profile", layout="centered")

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
    

st.image("https://emojipedia-us.s3.amazonaws.com/source/skype/289/face-with-raised-eyebrow_1f928.png", width=80)
st.markdown("### Isaac Chin\nDepartment of Data Science & Statistics")

data = pd.DataFrame({
    "Course": ["DSA3101", "DSA3101", "DSA3101"],
    "Semester": ["23/24 S1", "23/24 S2", "25/26 S1"],
    "Status": ["✅", "✅", "🕒"]
})

st.write("### Courses")
st.table(data)
