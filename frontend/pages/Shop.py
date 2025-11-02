import streamlit as st
import time
import json
from api_client import api_client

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
    st.session_state.bookmarks = [] # set()  # (not used directly anymore, but safe to keep)


# --- Helper function to convert DB question to UI format ---
def convert_question_format(db_question):
    """Convert database question format to UI format"""
    # Parse content JSON
    content = {}
    try:
        if db_question.get('content'):
            content = json.loads(db_question['content'])
    except (json.JSONDecodeError, TypeError):
        content = {}
    
    # Map difficulty from numeric (1-5) to text
    difficulty_map = {
        "1": "Easy",
        "2": "Easy-Medium", 
        "3": "Medium",
        "4": "Hard",
        "5": "Very Hard"
    }
    difficulty_str = str(db_question.get('difficulty', '3'))
    difficulty = difficulty_map.get(difficulty_str, "Medium")
    
    return {
        "id": db_question['id'],
        "type": db_question.get('q_type', 'Multiple Choice'),
        "difficulty": difficulty,
        "question": content.get('stem_md', db_question.get('title', 'Untitled Question')),
        "course": db_question.get('course', 'Unknown Course'),
        "concept": content.get('concept', 'General'),
        "is_bookmarked": False
    }


# --- Always fetch latest questions from API (avoid stale session cache) ---
try:
    response = api_client.get_questions(size=1000)  # Get up to 1000 questions

    if 'error' in response:
        st.error(f"⚠️ Failed to load questions: {response['error']}")
        # Keep previous questions if any; else fallback to empty list
        if 'questions' not in st.session_state:
            st.session_state.questions = []
    else:
        # Convert API response to UI format
        st.session_state.questions = [
            convert_question_format(q) for q in response.get('items', [])
        ]

    # Reset refresh flag if it was set by another page
    st.session_state.refresh_questions = False

except Exception as e:
    st.error(f"⚠️ Error loading questions: {str(e)}")
    if 'questions' not in st.session_state:
        st.session_state.questions = []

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

# def toggle_bookmark(question_id):
#     """Toggle bookmark in st.session_state.questions"""
#     for q in st.session_state.questions:
#         if q["id"] == question_id:
#             q["is_bookmarked"] = not q.get("is_bookmarked", False)
#             if q["is_bookmarked"]:
#                 st.toast(f"⭐ Added bookmark for Q{question_id}")
#             else:
#                 st.toast(f"❌ Removed bookmark for Q{question_id}")
#             time.sleep(0.1)
#             break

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

# Extract unique course codes from loaded questions
unique_courses = sorted(list(set([q.get('course', 'Unknown') for q in st.session_state.questions if q.get('course')])))
course_options = ["All Courses"] + unique_courses

# Extract unique question types
unique_types = sorted(list(set([q.get('type', q.get('q_type', 'Unknown')) for q in st.session_state.questions if q.get('type') or q.get('q_type')])))
type_options = ["All Types"] + unique_types

# Extract unique concepts from content
unique_concepts = set()
for q in st.session_state.questions:
    concept = q.get('concept')
    if concept and concept != 'General':
        unique_concepts.add(concept)
concept_options = ["All Concepts"] + sorted(list(unique_concepts)) if unique_concepts else ["All Concepts"]

col_course, col_concept, col_difficulty, col_type = st.columns(4)

with col_course:
    course = st.selectbox("Course", course_options)

with col_concept:
    concept = st.selectbox("Concept", concept_options)

with col_difficulty:
    difficulty = st.selectbox("Difficulty", ["All Levels", "Easy", "Easy-Medium", "Medium", "Hard", "Very Hard"])

with col_type:
    question_type = st.selectbox("Type", type_options)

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

# --- Apply Filters ---
questions = st.session_state.questions

# Filter by course
if course != "All Courses":
    questions = [q for q in questions if q.get('course') == course]

# Filter by concept
if concept != "All Concepts":
    questions = [q for q in questions if q.get('concept') == concept]

# Filter by difficulty
if difficulty != "All Levels":
    questions = [q for q in questions if q.get('difficulty') == difficulty]

# Filter by question type
if question_type != "All Types":
    questions = [q for q in questions if (q.get('type') == question_type or q.get('q_type') == question_type)]

# Filter by search query
if search_query:
    search_lower = search_query.lower()
    questions = [
        q for q in questions 
        if (search_lower in str(q.get('question', '')).lower() or
            search_lower in str(q.get('course', '')).lower() or
            search_lower in str(q.get('concept', '')).lower() or
            search_lower in str(q.get('tags', '')).lower())
    ]

# --- Sort Logic ---
difficulty_order = {"Easy": 1, "Easy-Medium": 2, "Medium": 3, "Hard": 4, "Very Hard": 5}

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

# --- Pagination Setup ---
# Initialize current page in session state
if 'current_page' not in st.session_state:
    st.session_state.current_page = 1

QUESTIONS_PER_PAGE = 10
total_questions = len(questions)
total_pages = (total_questions + QUESTIONS_PER_PAGE - 1) // QUESTIONS_PER_PAGE  # Ceiling division

# Ensure current page is valid
if st.session_state.current_page > total_pages and total_pages > 0:
    st.session_state.current_page = total_pages
elif st.session_state.current_page < 1:
    st.session_state.current_page = 1

# Calculate slice indices for current page
start_idx = (st.session_state.current_page - 1) * QUESTIONS_PER_PAGE
end_idx = min(start_idx + QUESTIONS_PER_PAGE, total_questions)

# Get questions for current page
paginated_questions = questions[start_idx:end_idx]

# --- Display Results Header with Pagination Info ---
st.subheader(f"📚 Found {total_questions} questions")
if total_pages > 1:
    st.caption(f"Showing questions {start_idx + 1}-{end_idx} of {total_questions} (Page {st.session_state.current_page} of {total_pages})")

# --- Pagination Navigation (Top) ---
if total_pages > 1:
    col_nav1, col_nav2, col_nav3, col_nav4, col_nav5 = st.columns([1, 1, 2, 1, 1])
    
    with col_nav1:
        if st.button("⏮️ First", key="first_top", disabled=(st.session_state.current_page == 1), use_container_width=True):
            st.session_state.current_page = 1
            st.rerun()
    
    with col_nav2:
        if st.button("◀️ Prev", key="prev_top", disabled=(st.session_state.current_page == 1), use_container_width=True):
            st.session_state.current_page -= 1
            st.rerun()
    
    with col_nav3:
        st.markdown(f"<div style='text-align: center; padding: 8px; font-size: 16px;'><b>Page {st.session_state.current_page} of {total_pages}</b></div>", unsafe_allow_html=True)
    
    with col_nav4:
        if st.button("Next ▶️", key="next_top", disabled=(st.session_state.current_page == total_pages), use_container_width=True):
            st.session_state.current_page += 1
            st.rerun()
    
    with col_nav5:
        if st.button("Last ⏭️", key="last_top", disabled=(st.session_state.current_page == total_pages), use_container_width=True):
            st.session_state.current_page = total_pages
            st.rerun()
    
    st.markdown("---")

# --- Display Questions for Current Page ---
for question in paginated_questions:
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
            if question.get("is_bookmarked"):
                question["is_bookmarked"] = False
                st.session_state.bookmarks.remove(question)
                st.toast(f"❌ Removed bookmark for Q{qid}", icon='❌')
                icon = "☆"
            else:
                question["is_bookmarked"] = True
                st.session_state.bookmarks.append(question)
                st.toast(f"⭐ Added bookmark for Q{qid}", icon='⭐')
                icon = "⭐"
            time.sleep(0.1)

            # toggle_bookmark(qid)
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

st.markdown("---")

# --- Bottom Summary ---
bookmark_count = len([q for q in st.session_state.questions if q.get("is_bookmarked")])
cart_count = len(st.session_state.cart_items)
summary = f"⭐ {bookmark_count} bookmarked | 🛒 {cart_count} in cart"
st.info(summary)

if cart_count > 0:
    if st.button("View Cart", use_container_width=False):
        st.switch_page("pages/My Cart.py")
