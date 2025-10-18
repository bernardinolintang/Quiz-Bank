import streamlit as st
from api_client import api_client

# Page config
st.set_page_config(page_title="Dashboard - QuizArena", page_icon="📊", layout="wide")

# Check if user is logged in
if not st.session_state.get('logged_in', False):
    st.warning("⚠️ Please login to access the dashboard")
    if st.button("Go to Login"):
        st.switch_page("pages/1_Login.py")
    st.stop()

# User is logged in
user_email = st.session_state.get('user_email', 'User')
user_data = st.session_state.get('user_data', {})
token = st.session_state.get('token')

# Set token for API calls
if token:
    api_client.set_token(token)

# Header
st.title("📊 Dashboard")
st.write(f"Welcome back, **{user_data.get('first_name', user_email)}**!")

st.markdown("---")

# Fetch user statistics
with st.spinner("Loading your stats..."):
    stats = api_client.get_user_stats()

# Stats row
st.subheader("📈 Your Activity")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(label="Questions Used", value=stats.get("questions_used", 0))

with col2:
    st.metric(label="Exams Created", value=stats.get("exams_created", 0))

with col3:
    st.metric(label="Questions Shared", value=stats.get("questions_shared", 0))

with col4:
    cart_count = stats.get("cart_items", 0)
    st.metric(label="Cart Items", value=cart_count)

st.markdown("---")

# Main content area
col_left, col_right = st.columns([2, 1])

with col_left:
    st.subheader("🔥 Recent Activity")
    
    # Get recent assemblies
    assemblies_result = api_client.get_assemblies()
    recent_assemblies = assemblies_result.get("items", [])[:3]
    
    if recent_assemblies:
        for assembly in recent_assemblies:
            created_date = assembly.get("created_at", "")
            if created_date:
                # Format date
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(str(created_date).replace("Z", "+00:00"))
                    date_str = dt.strftime("%b %d, %Y")
                except:
                    date_str = str(created_date)[:10]
            else:
                date_str = "Recently"
            
            st.success(f"✅ **Exam Created:** {date_str} - {assembly.get('title', 'Untitled')}")
    else:
        st.info("📅 No recent activity. Start by browsing questions!")
    
    st.markdown("---")
    
    st.subheader("📚 Quick Actions")
    
    col_action1, col_action2 = st.columns(2)
    
    with col_action1:
        if st.button("🔍 Browse Questions", use_container_width=True, type="primary"):
            st.switch_page("pages/6_Question_Bank.py")
        
        if st.button("📝 Create Exam", use_container_width=True):
            if cart_count > 0:
                # Show exam creation form
                with st.expander("📝 Create New Exam", expanded=True):
                    exam_title = st.text_input("Exam Title", placeholder="e.g., Midterm Exam")
                    exam_desc = st.text_area("Description (optional)", placeholder="Description of the exam")
                    
                    if st.button("Create from Cart", type="primary"):
                        if exam_title:
                            with st.spinner("Creating exam..."):
                                # Get cart items
                                cart_result = api_client.get_cart()
                                cart_items = cart_result.get("items", [])
                                question_ids = [item["question_id"] for item in cart_items]
                                
                                # Create assembly
                                result = api_client.create_assembly(
                                    title=exam_title,
                                    description=exam_desc,
                                    question_ids=question_ids
                                )
                                
                                if result.get("success"):
                                    st.success(f"✅ Exam '{exam_title}' created with {len(question_ids)} questions!")
                                    # Clear cart
                                    api_client.clear_cart()
                                    st.rerun()
                                else:
                                    st.error(f"❌ Error: {result.get('error', 'Failed to create exam')}")
                        else:
                            st.warning("Please enter an exam title")
            else:
                st.info("Add questions to your cart first!")
    
    with col_action2:
        if st.button("⬆️ Upload Questions", use_container_width=True):
            st.switch_page("pages/5_Upload.py")
        
        if st.button(f"🛒 View Cart ({cart_count})", use_container_width=True):
            # Fetch and display cart
            cart_result = api_client.get_cart()
            cart_items = cart_result.get("items", [])
            
            if cart_items:
                st.subheader("🛒 Your Cart")
                for item in cart_items:
                    col_q, col_btn = st.columns([4, 1])
                    with col_q:
                        st.write(f"**{item.get('title', 'Untitled')}**")
                        st.caption(f"{item.get('course', 'N/A')} • {item.get('difficulty', 'N/A')}")
                    with col_btn:
                        if st.button("🗑️", key=f"remove_{item['cart_id']}"):
                            api_client.remove_from_cart(item['cart_id'])
                            st.rerun()
            else:
                st.info("Your cart is empty")

with col_right:
    st.subheader("� Quick Stats")
    
    # Get some sample questions
    questions_result = api_client.get_questions(page=1, size=5)
    total_questions = questions_result.get("total", 0)
    
    st.metric("Total Questions Available", total_questions)
    
    st.markdown("---")
    
    st.subheader("🏆 Your Contributions")
    st.metric(label="Questions Shared", value=stats.get("questions_shared", 0))
    st.metric(label="Exams Created", value=stats.get("exams_created", 0))

st.markdown("---")

# Footer with logout
col_footer1, col_footer2 = st.columns([3, 1])

with col_footer2:
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.user_email = None
        st.session_state.user_data = None
        st.session_state.token = None
        api_client.clear_token()
        st.success("Logged out successfully!")
        st.switch_page("Home.py")
