import streamlit as st
import time

# --- Page Setup ---
st.set_page_config(page_title="Search Questions - QuizBankPro", page_icon="🔍", layout="wide")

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
    
# # --- Auth Check --- (no need as of 31/10/2025)
# if not st.session_state.get('logged_in', False):
#     st.warning("⚠️ Please login to search questions")
#     if st.button("Go to Login"):
#         st.switch_page("Login.py")
#     st.stop()

# --- Initialize Session State ---
if 'cart_items' not in st.session_state:
    st.session_state.cart_items = []

if 'bookmarks' not in st.session_state:
    st.session_state.bookmarks = set()  # (not used directly anymore, but safe to keep)

# --- Initialize Questions in Session State ---
if "questions" not in st.session_state:
    st.session_state.questions = [
        {
            "id": 101,
            "type": "Multiple Choice",
            "difficulty": "Medium",
            "question": "Which of the following describes the process of photosynthesis?",
            "course": "Biology 101",
            "concept": "Plant Biology",
            "is_bookmarked": False
        },
        {
            "id": 102,
            "type": "Short Answer",
            "difficulty": "Hard",
            "question": "Explain Newton's third law of motion and provide an example.",
            "course": "Physics 201",
            "concept": "Classical Mechanics",
            "is_bookmarked": False
        },
        {
            "id": 103,
            "type": "Short Answer",
            "difficulty": "Medium",
            "question": "State the principle of conservation of energy.",
            "course": "Physics 201",
            "concept": "Energy",
            "is_bookmarked": False
        },
        {
            "id": 104,
            "type": "True/False",
            "difficulty": "Easy",
            "question": "True or False: The capital of France is Berlin.",
            "course": "Geography 101",
            "concept": "European Geography",
            "is_bookmarked": False
        },
        {
            "id": 105,
            "type": "Multiple Choice",
            "difficulty": "Medium",
            "question": "What is the derivative of x² with respect to x?",
            "course": "Calculus 101",
            "concept": "Differentiation",
            "is_bookmarked": False
        },
        {
            "id": 106,
            "type": "Short Answer",
            "difficulty": "Hard",
            "question": "Explain the difference between correlation and causation.",
            "course": "Statistics 201",
            "concept": "Statistical Analysis",
            "is_bookmarked": False
        },
        {
            "id": 107,
            "type": "Multiple Choice",
            "difficulty": "Easy",
            "question": "What is 2 + 2?",
            "course": "Math 101",
            "concept": "Basic Arithmetic",
            "is_bookmarked": False
        }
    ]

# --- Helper Functions ---
def is_in_cart(question_id):
    """Check if question is already in cart"""
    return any(item['id'] == question_id for item in st.session_state.cart_items)

def add_to_cart(question_id, question_type, difficulty, question_text):
    """Add question to cart"""
    if is_in_cart(question_id):
        return False
    
    st.session_state.cart_items.append({
        "id": question_id,
        "type": question_type,
        "difficulty": difficulty,
        "question": question_text
    })
    return True

def toggle_bookmark(question_id):
    """Toggle bookmark in st.session_state.questions"""
    for q in st.session_state.questions:
        if q["id"] == question_id:
            q["is_bookmarked"] = not q.get("is_bookmarked", False)
            if q["is_bookmarked"]:
                st.toast(f"⭐ Added bookmark for Q{question_id}")
            else:
                st.toast(f"❌ Removed bookmark for Q{question_id}")
            time.sleep(0.1)
            break

# --- Header ---
st.title("🔍 Search Questions")
st.markdown("---")

# --- Search Bar and Filters ---
col_search, col_button = st.columns([4, 1])

with col_search:
    search_query = st.text_input(
        "Search questions by keyword, topic...",
        placeholder="e.g., photosynthesis, Newton's laws, calculus",
        label_visibility="collapsed"
    )

with col_button:
    search_button = st.button("🔍 Search", use_container_width=True, type="primary")

# --- Filters ---
st.subheader("Filters")
col_course, col_concept, col_difficulty, col_type = st.columns(4)

with col_course:
    course = st.selectbox("Course", ["All Courses", "DSA3101", "ST2334", "CS2040"])

with col_concept:
    concept = st.selectbox("Concept", ["All Concepts", "Hypothesis Testing", "Regression", "ANOVA"])

with col_difficulty:
    difficulty = st.selectbox("Difficulty", ["All Levels", "Easy", "Medium", "Hard"])

with col_type:
    question_type = st.selectbox("Type", ["All Types", "Multiple Choice", "Short Answer", "True/False"])

st.markdown("---")

# --- Sorting Options ---
st.subheader("Sort Questions")

sort_option = st.selectbox(
    "Sort by",
    [
        "Default Order",
        "Difficulty (Low → High)",
        "Difficulty (High → Low)",
        "A → Z",
        "Z → A",
        "Oldest → Newest",
        "Newest → Oldest"
    ]
)

# --- Sort Logic ---
difficulty_order = {"Easy": 1, "Medium": 2, "Hard": 3}
questions = st.session_state.questions

def _difficulty_rank(question):
    difficulty = question.get("difficulty") or "Medium"
    return difficulty_order.get(difficulty, difficulty_order["Medium"])

def _question_text_key(question):
    text = question.get("question") or question.get("text") or ""
    return text.lower()

def _question_id_key(question):
    qid = question.get("id")
    return str(qid) if qid is not None else ""

if sort_option == "Difficulty (Low → High)":
    questions = sorted(questions, key=_difficulty_rank)
elif sort_option == "Difficulty (High → Low)":
    questions = sorted(questions, key=_difficulty_rank, reverse=True)
elif sort_option == "A → Z":
    questions = sorted(questions, key=_question_text_key)
elif sort_option == "Z → A":
    questions = sorted(questions, key=_question_text_key, reverse=True)
elif sort_option == "Oldest → Newest":
    questions = sorted(questions, key=_question_id_key)
elif sort_option == "Newest → Oldest":
    questions = sorted(questions, key=_question_id_key, reverse=True)

# --- Display Results ---
st.subheader(f"📚 Found {len(questions)} questions")

for question in questions:
    with st.container():
        qid = question.get("id", "unknown")

        # --- Metadata Row ---
        col_tags1, col_tags2, col_tags3 = st.columns([2, 2, 2])
        with col_tags1:
            st.caption(f"📖 {question.get('course', 'Unknown Course')}")
        with col_tags2:
            st.caption(f"🏷️ {question.get('concept', question.get('tags', 'General'))}")
        with col_tags3:
            difficulty_label = question.get("difficulty", "Medium")
            if difficulty_label == 'Easy':
                st.success(f"🟢 {difficulty_label}")
            elif difficulty_label == 'Medium':
                st.warning(f"🟡 {difficulty_label}")
            else:
                st.error(f"🔴 {difficulty_label}")

        # --- Main Question Text ---
        # Support both 'type' and 'q_type' keys for compatibility
        question_type = question.get('type') or question.get('q_type') or 'Unknown'
        st.markdown(f"Type: {question_type}")
        
        # Support multiple possible keys for question text
        question_text = question.get('question') or question.get('text') or question.get('stem') or question.get('title') or 'No question text available'
        st.markdown(f"### {question_text}")

        # --- Action Row ---
        col_bookmark, col_cart, col_spacer, col_details = st.columns([1, 1.5, 3, 1])

        # Bookmark button
        icon = "⭐" if question.get("is_bookmarked") else "☆"
        if col_bookmark.button(f"{icon} Bookmark", key=f"bookmark_{qid}", use_container_width=True):
            toggle_bookmark(qid)
            st.rerun()

        # Cart button
        with col_cart:
            if is_in_cart(qid):
                st.success("✓ In Cart")
            else:
                if st.button("🛒 Add to Cart", key=f"add_{qid}", use_container_width=True, type="primary"):
                    # Use standardized keys with fallbacks
                    cart_type = question.get('type') or question.get('q_type') or 'Unknown'
                    cart_question = question.get('question') or question.get('text') or question.get('stem') or question.get('title') or ''
                    success = add_to_cart(
                        qid,
                        cart_type,
                        question.get('difficulty', 'Medium'),
                        cart_question
                    )
                    if success:
                        st.success("✅ Added to cart!")
                        st.rerun()

        # --- Single Clean Dropdown for Details (NO separate button) ---
        with col_details:
            with st.expander("ℹ️ Details"):
                st.markdown(f"ID: Q{qid}")
                st.markdown(f"Course: {question.get('course', 'Unknown Course')}")
                st.markdown(f"Concept: {question.get('concept', question.get('tags', 'General'))}")
                detail_type = question.get('type') or question.get('q_type') or 'Unknown'
                st.markdown(f"Type: {detail_type}")
                st.markdown(f"Difficulty: {question.get('difficulty', 'Medium')}")
                st.markdown("Last Used: 3 months ago")
                st.markdown("Times Used: 12")

        st.markdown("---")



# --- Bottom Summary ---
bookmark_count = len([q for q in st.session_state.questions if q.get("is_bookmarked")])
cart_count = len(st.session_state.cart_items)
summary = f"⭐ {bookmark_count} bookmarked | 🛒 {cart_count} in cart"
st.info(summary)

if cart_count > 0:
    if st.button("View Cart", use_container_width=False):
        st.switch_page("pages/My Cart.py")
