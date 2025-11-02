import streamlit as st

st.set_page_config(page_title="Add Questions", layout="wide")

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

# Check if user is logged in
if not st.session_state.get('logged_in', False):
    st.warning("⚠️ Please login to view your cart")
    if st.button("Go to Login"):
        st.switch_page("Login.py")
    st.stop()

# --- MAIN CONTENT ---  
st.title("Add Questions")

st.markdown("### Choose how you'd like to add questions to your bank:")

col1, col2 = st.columns([1, 1])

with col1:
    upload_button = st.button(
        "📤 Upload Questions",
        use_container_width=True,
        type="primary"
    )
    
    if upload_button:
        st.switch_page("pages/Upload Questions.py")

    st.markdown("""
        Upload PDF files containing questions to add them to the quiz bank.
        Perfect for importing existing question sets.
    """, unsafe_allow_html=True)
    


with col2:
    create_button = st.button(
        "📝 Create a Question",
        use_container_width=True,
        type="primary"
    )
    
    if create_button:
        st.switch_page("pages/Create Questions.py")

    st.markdown("""
        Create new questions manually with a rich editor.
        Add formatting, LaTeX math, and detailed question content.
    """, unsafe_allow_html=True)
    
