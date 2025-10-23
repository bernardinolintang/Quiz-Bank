import streamlit as st
import time

# --- Mock Data and Functions (For Demo) ---
# Simulating the main question data structure
MOCK_QUESTIONS = [
    {"id": 1, "topic": "Calculus", "concept": "Limits", "difficulty": "Easy", "text": "What is the limit of sin(x)/x as x approaches 0?", "is_bookmarked": False},
    {"id": 2, "topic": "Algebra", "concept": "Quadratic Eq.", "difficulty": "Medium", "text": "Solve for x: x^2 - 4 = 0", "is_bookmarked": True},
    {"id": 3, "topic": "Statistics", "concept": "ANOVA", "difficulty": "Hard", "text": "Explain the concept of sum of squares in ANOVA.", "is_bookmarked": False},
    {"id": 4, "topic": "Calculus", "concept": "Derivatives", "difficulty": "Medium", "text": "Find the derivative of $f(x) = x^3$", "is_bookmarked": False},
    {"id": 5, "topic": "Statistics", "concept": "Regression", "difficulty": "Medium", "text": "Interpret the R-squared value in linear regression.", "is_bookmarked": True},
    {"id": 6, "topic": "Algebra", "concept": "Matrices", "difficulty": "Hard", "text": "Calculate the determinant of a 3x3 matrix.", "is_bookmarked": False},
    {"id": 7, "topic": "Calculus", "concept": "Integrals", "difficulty": "Easy", "text": "What is the indefinite integral of $x^2$?", "is_bookmarked": False},
]

# Initialize question state
if 'questions' not in st.session_state:
    st.session_state.questions = MOCK_QUESTIONS

if 'shopping_cart' not in st.session_state:
    # Ensure shopping cart is initialized as a list
    st.session_state.shopping_cart = []

# --- Helper functions (Login checks REMOVED) ---
def toggle_bookmark(question_id):
    """Toggles the bookmark status for a question."""
    # Login check REMOVED to allow guest bookmarking
    # if not st.session_state.get('logged_in', False):
    #     st.error("⚠️ Please login to bookmark questions.")
    #     return
        
    for q in st.session_state.questions:
        if q['id'] == question_id:
            q['is_bookmarked'] = not q['is_bookmarked']
            st.toast(f"Bookmark {'Added' if q['is_bookmarked'] else 'Removed'} for Q{question_id}!", icon='⭐')
            break
    time.sleep(0.1)

def add_to_cart(question):
    """Adds a question to the shopping cart if not already present."""
    # Login check REMOVED to allow guest carting
    # if not st.session_state.get('logged_in', False):
    #     st.error("⚠️ Please login to add items to your cart.")
    #     return
    
    # Check for question object, not just ID, for consistency with original code
    # This comparison assumes the question dictionary is hashable, which is typically fine for simple data in Python
    # A more robust check would be: if question['id'] not in [item['id'] for item in st.session_state.shopping_cart]:
    if question not in st.session_state.shopping_cart:
        st.session_state.shopping_cart.append(question)
        st.toast(f"Q{question['id']} added to Cart!", icon='🛒')
    else:
        st.toast(f"Q{question['id']} is already in the Cart.", icon='❌')
    time.sleep(0.1)

def display_question_card(question, col):
    """Renders a question card in the given column."""
    logged_in = st.session_state.get('logged_in', False)
    
    with col.container(border=True):
        st.write(f"**Q{question['id']}:** {question['text']}")
        st.caption(f"Topic: {question['topic']} | Difficulty: {question['difficulty']}")
        
        # Display placeholders for sensitive info
        if not logged_in:
            st.warning("🔒 Login to view full question details.")
        
        col_btn1, col_btn2 = st.columns(2)
        
        # Bookmark button (Icon now reflects session state regardless of login)
        # Icon logic updated to simply check 'is_bookmarked'
        icon = "⭐" if question.get('is_bookmarked') else "☆"
        
        # 'disabled=not logged_in' REMOVED to enable button for guests
        if col_btn1.button(f"{icon} Bookmark", key=f"bookmark_{question['id']}", use_container_width=True):
            toggle_bookmark(question['id'])
            # Rerun unconditionally to immediately reflect state change
            st.rerun() 
            
        # Add to Cart button (Shopping bag icon from sketch)
        # 'disabled=not logged_in' REMOVED to enable button for guests
        if col_btn2.button("🛒 Add to Cart", key=f"cart_{question['id']}", use_container_width=True, type="primary"):
            add_to_cart(question)
            # Rerun unconditionally to immediately reflect state change
            st.rerun()

# --- Page Config and Auth Check ---
st.set_page_config(page_title="Question Bank - QuizArena", page_icon="📚", layout="wide")

# Info message adjusted to reflect new guest capabilities
if not st.session_state.get('logged_in', False):
    st.info("💡 You are browsing as a **Guest**. You can **Bookmark** and **Add to Cart** items for this session!", icon="ℹ️")
    # Provide a prominent login button
    if st.button("Go to Login / Sign Up", type="primary"):
        # Assuming you have a multipage app structure
        st.switch_page("pages/1_Login.py")

# --- Main Layout ---
col_sidebar, col_main = st.columns([1, 4])


# Right Main Content Area
with col_main:
    # Top Row: Search and Profile/Cart/Bookmark Icons
    col_search, col_icons = st.columns([5, 1])
    
    logged_in = st.session_state.get('logged_in', False)

    with col_search:
        search_query = st.text_input("Search for a topic...", placeholder="Search for a topic...", label_visibility="collapsed")
        
    with col_icons:
        col_p, col_n, col_c, col_b = st.columns(4)
        
        # Profile and Notifications MUST remain disabled for logged-out users
        col_p.button("👤", key="icon_profile", help="Profile (Login Req.)", disabled=not logged_in)
        col_n.button("🔔", key="icon_notif", help="Notifications (Login Req.)", disabled=not logged_in)
        
        # Cart Icon: Count and enablement updated for guests
        # Count reflects current session state
        cart_count = len(st.session_state.shopping_cart)
        # Button is ENABLED for guests
        col_c.button(f"🛒({cart_count})", key="icon_cart", help="Shopping Cart")
        
        # Bookmark Icon: Count and enablement updated for guests
        # Count reflects current session state
        bookmark_count = sum(q['is_bookmarked'] for q in st.session_state.questions)
        # Button is ENABLED for guests
        col_b.button(f"⭐({bookmark_count})", key="icon_bookmark", help="Bookmarks")

    st.markdown("---")

    # Filter Tabs (No change needed here)
    tab_courses, tab_concept, tab_difficulty = st.tabs(["Courses (2)", "Concept (3)", "Difficulty (3)"])
    
    # ... (Rest of the filtering logic from the original file remains here) ...
    # Filter Tabs
    # ...
    with tab_courses:
        st.write("Filter by Course:")
        course_filter = st.multiselect("Select Courses", ["Calculus", "Algebra", "Statistics"], default=["Calculus", "Algebra", "Statistics"], label_visibility="collapsed")
        
    with tab_concept:
        st.write("Filter by Concept:")
        concept_filter = st.multiselect("Select Concepts", ["Limits", "Quadratic Eq.", "ANOVA", "Derivatives", "Regression", "Matrices", "Integrals"], label_visibility="collapsed")

    with tab_difficulty:
        st.write("Filter by Difficulty:")
        difficulty_filter = st.multiselect("Select Difficulty", ["Easy", "Medium", "Hard"], default=["Easy", "Medium", "Hard"], label_visibility="collapsed")
    # ...
    
    st.markdown("---")
    
    # Sort and Display Area
    col_sort, col_display_toggle = st.columns([3, 1])
    
    # Sort Options
    sort_options = {
        "A to Z": "text", 
        "Z to A": "text", 
        "Oldest to Newest": "id",
        "Newest to Oldest": "id",
        "Difficulty: H to L": "difficulty",
        "Difficulty: L to H": "difficulty"
    }
    sort_label = col_sort.selectbox("Sort by:", list(sort_options.keys()))
    
    # --- Filtering and Sorting Logic ---
    filtered_questions = [
        q for q in st.session_state.questions 
        if (not search_query or search_query.lower() in q['text'].lower() or search_query.lower() in q['topic'].lower()) and
            q['topic'] in course_filter and
            (not concept_filter or q['concept'] in concept_filter) and
            q['difficulty'] in difficulty_filter
    ]
    
    # Simple Sorting Implementation
    sort_key = sort_options[sort_label]
    reverse_sort = sort_label in ["Z to A", "Newest to Oldest", "Difficulty: H to L"]
    
    # Custom sort logic for difficulty levels
    if "Difficulty" in sort_label:
        difficulty_map = {"Easy": 1, "Medium": 2, "Hard": 3}
        filtered_questions.sort(key=lambda q: difficulty_map.get(q['difficulty']), reverse=reverse_sort)
    else:
        filtered_questions.sort(key=lambda q: q[sort_key], reverse=reverse_sort)

    st.subheader(f"Found {len(filtered_questions)} Questions")

    # Question Grid Display
    rows = [filtered_questions[i:i + 3] for i in range(0, len(filtered_questions), 3)]
    
    for row in rows:
        cols = st.columns(3)
        for i, question in enumerate(row):
            display_question_card(question, cols[i])
