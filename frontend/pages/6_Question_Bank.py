import streamlit as st
from api_client import api_client
import math

# Page config
st.set_page_config(page_title="Question Bank - QuizArena", page_icon="📚", layout="wide")

# Check if user is logged in
if not st.session_state.get('logged_in', False):
    st.warning("⚠️ Please login to access the question bank")
    if st.button("Go to Login"):
        st.switch_page("pages/1_Login.py")
    st.stop()

# Set token for API calls
token = st.session_state.get('token')
if token:
    api_client.set_token(token)

# Header
st.title("📚 Question Bank")
st.write("Browse and search all available questions")

st.markdown("---")

# Filters sidebar
with st.sidebar:
    st.subheader("🔍 Filters")
    
    # Search box
    search_query = st.text_input("🔎 Search", placeholder="Enter keywords...")
    
    # Course filter
    course_filter = st.selectbox(
        "📖 Course",
        ["All", "Math", "Statistics", "DSA3101", "Computer Science", "Data Science", "Other"]
    )
    
    # Question type filter
    q_type_filter = st.selectbox(
        "📝 Question Type",
        ["All", "MCQ", "FITB", "Essay", "Coding"]
    )
    
    # Difficulty filter
    difficulty_filter = st.selectbox(
        "⭐ Difficulty",
        ["All", "1 - Very Easy", "2 - Easy", "3 - Medium", "4 - Hard", "5 - Very Hard"]
    )
    
    # Tags filter
    tags_filter = st.text_input("🏷️ Tags", placeholder="e.g., regression, hypothesis")
    
    # Apply filters button
    apply_filters = st.button("🔄 Apply Filters", type="primary", use_container_width=True)
    
    st.markdown("---")
    
    # Reset filters
    if st.button("🔁 Reset Filters", use_container_width=True):
        st.rerun()

# Pagination state
if 'page' not in st.session_state:
    st.session_state.page = 1

if 'page_size' not in st.session_state:
    st.session_state.page_size = 20

# Build filters
filters = {
    "page": st.session_state.page,
    "size": st.session_state.page_size
}

if search_query:
    filters["search"] = search_query

if course_filter != "All":
    filters["course"] = course_filter

if q_type_filter != "All":
    filters["q_type"] = q_type_filter

if difficulty_filter != "All":
    diff_num = difficulty_filter.split(" - ")[0]
    filters["difficulty"] = diff_num

if tags_filter:
    filters["tags"] = tags_filter

# Fetch questions
with st.spinner("Loading questions..."):
    result = api_client.get_questions(**filters)

questions = result.get("items", [])
total = result.get("total", 0)
pages = result.get("pages", 0)

# Display results summary
col_summary1, col_summary2, col_summary3 = st.columns([2, 1, 1])

with col_summary1:
    st.metric("Total Questions", total)

with col_summary2:
    st.metric("Current Page", f"{st.session_state.page} / {pages}")

with col_summary3:
    st.selectbox(
        "Per Page",
        [10, 20, 50, 100],
        index=1,
        key='page_size_select',
        on_change=lambda: setattr(st.session_state, 'page_size', st.session_state.page_size_select)
    )

st.markdown("---")

# Display questions
if not questions:
    st.info("📭 No questions found matching your filters.")
    st.write("Try adjusting your search criteria or upload new questions.")
else:
    # Question cards
    for idx, question in enumerate(questions):
        with st.container():
            col_main, col_actions = st.columns([4, 1])
            
            with col_main:
                # Question title and metadata
                st.markdown(f"### 📄 {question.get('title', 'Untitled')}")
                
                # Metadata badges
                meta_cols = st.columns(5)
                with meta_cols[0]:
                    st.caption(f"📖 {question.get('course', 'N/A')}")
                with meta_cols[1]:
                    st.caption(f"📝 {question.get('q_type', 'N/A')}")
                with meta_cols[2]:
                    difficulty = question.get('difficulty', 3)
                    st.caption(f"⭐ {difficulty}/5")
                with meta_cols[3]:
                    times_used = question.get('times_used', 0)
                    st.caption(f"🔄 Used {times_used}x")
                with meta_cols[4]:
                    tags = question.get('tags', '')
                    if tags:
                        st.caption(f"🏷️ {tags[:30]}...")
                
                # Content preview (if available)
                content = question.get('content')
                if content:
                    try:
                        import json
                        content_obj = json.loads(content) if isinstance(content, str) else content
                        stem = content_obj.get('stem_md', '')
                        if stem:
                            # Show first 200 chars
                            preview = stem[:200] + "..." if len(stem) > 200 else stem
                            with st.expander("👁️ Preview"):
                                st.markdown(preview)
                    except:
                        pass
            
            with col_actions:
                st.markdown("#### Actions")
                
                # Add to cart button
                if st.button("➕ Add to Cart", key=f"add_{question['id']}", use_container_width=True):
                    result = api_client.add_to_cart(question['id'])
                    if result.get('success'):
                        st.success("✅ Added to cart!")
                    else:
                        st.error(f"❌ {result.get('error', 'Failed')}")
                
                # View details button
                if st.button("👁️ View Details", key=f"view_{question['id']}", use_container_width=True):
                    st.session_state.selected_question = question['id']
                    st.info("Question details coming soon!")
                
                # Similar questions button
                if st.button("🔗 Similar", key=f"similar_{question['id']}", use_container_width=True):
                    st.info("Similar questions coming soon!")
            
            st.markdown("---")

# Pagination controls
if pages > 1:
    st.markdown("### 📄 Pagination")
    
    col_prev, col_page, col_next = st.columns([1, 2, 1])
    
    with col_prev:
        if st.session_state.page > 1:
            if st.button("⬅️ Previous", use_container_width=True):
                st.session_state.page -= 1
                st.rerun()
    
    with col_page:
        # Page selector
        new_page = st.selectbox(
            "Go to page:",
            list(range(1, pages + 1)),
            index=st.session_state.page - 1,
            key='page_selector'
        )
        if new_page != st.session_state.page:
            st.session_state.page = new_page
            st.rerun()
    
    with col_next:
        if st.session_state.page < pages:
            if st.button("Next ➡️", use_container_width=True):
                st.session_state.page += 1
                st.rerun()

st.markdown("---")

# Quick actions at bottom
st.subheader("🚀 Quick Actions")

col_action1, col_action2, col_action3 = st.columns(3)

with col_action1:
    if st.button("⬆️ Upload Questions", use_container_width=True, type="primary"):
        st.switch_page("pages/5_Upload.py")

with col_action2:
    cart_result = api_client.get_cart()
    cart_count = cart_result.get("count", 0)
    if st.button(f"🛒 View Cart ({cart_count})", use_container_width=True):
        st.switch_page("pages/4_Dashboard.py")

with col_action3:
    if st.button("📊 Back to Dashboard", use_container_width=True):
        st.switch_page("pages/4_Dashboard.py")
