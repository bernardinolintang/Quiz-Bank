import streamlit as st
import time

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

# --- Helper functions (Updated to remove login requirement) ---
def add_to_cart(question):
    """Adds a question to the shopping cart if not already present (Guest enabled)."""
    # Ensure cart_items exists in session state (shared with My Cart page)
    if 'cart_items' not in st.session_state:
        st.session_state.cart_items = []

    # Normalize the question payload to match cart expectations
    q_id = question.get('id')
    cart_ids = [item.get('id') for item in st.session_state.cart_items]

    if q_id in cart_ids:
        st.toast(f"Q{q_id} is already in the Cart.", icon='❌')
        time.sleep(0.1)
        return

    cart_entry = {
        "id": q_id,
        "type": question.get('type') or question.get('q_type') or "Unknown",
        "difficulty": question.get('difficulty') or "Medium",
        "question": question.get('question') or question.get('text') or question.get('content') or ""
    }

    st.session_state.cart_items.append(cart_entry)
    st.toast(f"Q{q_id} added to Cart!", icon='🛒')
    time.sleep(0.1)

def remove_bookmark(question_id):
    """Removes the bookmark status for a question (Guest enabled)."""
    # Login check has been removed.
    for q in st.session_state.get('questions', []):
        if q['id'] == question_id:
            q['is_bookmarked'] = False
            st.toast(f"Bookmark Removed for Q{question_id}!", icon='❌')
            break
    time.sleep(0.1) 

def display_bookmarked_card(question):
    """Renders a bookmarked question card in a single-column list view with action buttons."""
    # Use st.container directly for a full-width list item
    with st.container(border=True):
        # Full question details are shown
        q_id = question.get('id', 'N/A')
        q_text = question.get('text') or question.get('question') or question.get('content') or ''
        st.markdown(f"Q{q_id}: {q_text}")
        topic = question.get('topic', '')
        difficulty = question.get('difficulty', '')
        st.caption(f"Topic: {topic} | Difficulty: {difficulty}")
        
        col_btn1, col_btn2 = st.columns(2)
        
        # Remove Bookmark button - NOW ENABLED for all
        if col_btn1.button("❌ Remove Bookmark", key=f"unbookmark_{q_id}", use_container_width=True):
            question['is_bookmarked'] = False
            st.session_state.bookmarks.remove(question)
            st.toast(f"❌ Removed bookmark for Q{q_id}", icon='❌')
            # remove_bookmark(q_id)
            st.rerun() # Rerun to update the list immediately
            
        # Add to Cart button text changed to "Move to Cart"
        if col_btn2.button("🛒 Move to Cart", key=f"cart_from_bookmark_{q_id}", use_container_width=True, type="primary"):
            add_to_cart(question)
            st.rerun() # Rerun to acknowledge the cart change

# --- Page Config and Initialization ---
st.set_page_config(page_title="Bookmarks - QuizArena", page_icon="⭐", layout="wide")

# Info message for guests, noting the session-only nature of the data   
if not st.session_state.get('logged_in', False):
    st.info("💡 You are browsing Session Bookmarks. Your items are saved in your current browser session only.", icon="ℹ️")
    if st.button("Login to Permanently Save Bookmarks", type="primary"):
        st.switch_page("Login.py")

# --- Main Layout ---
col_sidebar, col_main = st.columns([1, 4])

with col_main:
    st.title("⭐ Your Bookmarked Questions")
    
    # Logic is now unified for all users (Guest or Logged In)
    bookmarked_questions = [q for q in st.session_state.get('bookmarks', []) if q.get('is_bookmarked')]
    
    # REVERSING THE LIST: Display most recently bookmarked items first
    bookmarked_questions.reverse()

    st.markdown("---")
    
    st.subheader(f"Showing {len(bookmarked_questions)} Questions")

    if not bookmarked_questions:
        st.info("You haven't bookmarked any questions yet. Go to the Question Shop to start saving them!")
        if st.button("Browse Questions Now", type="primary"):
            # Assuming multipage app structure
            st.switch_page("pages/Shop.py")
    else:
        # Display questions in a simple 1-by-1 list view
        for question in bookmarked_questions:
            display_bookmarked_card(question)
