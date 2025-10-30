import streamlit as st
from api_client import api_client

# Page config
st.set_page_config(page_title="My Cart", page_icon="🛒", layout="wide")

# Check if user is logged in
if not st.session_state.get('logged_in', False):
    st.warning("⚠️ Please login to view your cart")
    if st.button("Go to Login"):
        st.switch_page("pages/Login.py")
    st.stop()


# Initialize papers in session state (shared with Assembly page)
if 'papers' not in st.session_state:
    st.session_state.papers = {
        "Paper A": {
            "status": "unfinished",
            "questions": [
                {"id": "Obp2Wzmu-DBLf-YCko-0JON-Fy7BlJCI7BYS", "original": "What is 2 + 2?", "edited": "What is 2 + 2?"},
                {"id": "2hsshLWY-gcj3-yAum-9kyP-CNqPfKZKYjEP", "original": "Explain the Central Limit Theorem.", "edited": "Explain the Central Limit Theorem."},
            ]
        },
        "Paper B": {
            "status": "unfinished",
            "questions": [
                {"id": "4b18YOqz-aVPF-12VY-IjC4-R0rx8EvL9XYB", "original": "Write a Python function to find factorial.", "edited": "Write a Python function to find factorial."},
            ]
        },
        "Paper C": {
            "status": "finished",
            "questions": []
        },
        "Paper D": {
            "status": "unfinished",
            "questions": []
        }
    }


# Initialize cart in session state if it doesn't exist
# TODO: In real app, cart would be populated from database or persistent storage
if 'cart_items' not in st.session_state:
    st.session_state.cart_items = [
        {
            "id": "e24pTMRk-Y5Ui-tsxX-CaCx-jeUoAQYRXTZf",
            "type": "Multiple Choice",
            "difficulty": "Medium",
            "question": "Which of the following describes the process of photosynthesis?"
        },
        {
            "id": "G46muVRu-rLqr-es35-10BI-5aDBfgoLAGSJ",
            "type": "Short Answer",
            "difficulty": "Hard",
            "question": "Explain Newton's third law of motion and provide an example."
        },
        {
            "id": "P8J8vRK4-CiVn-7Prz-ngFe-zqBfTgCs1YKr",
            "type": "Short Answer",
            "difficulty": "Medium",
            "question": "State the principle of conservation of energy."
        },
        {
            "id": "ro9U88rl-mVnm-lZjT-egVy-CLyZWhKYx7Dd",
            "type": "True/False",
            "difficulty": "Easy",
            "question": "True or False: The capital of France is Berlin."
        },
        {
            "id": "g1wlECsd-MdiJ-Cb9Z-JXaF-BYL150ZSU05V",
            "type": "Short Answer",
            "difficulty": "Medium",
            "question": "Calculate the area of a circle with a radius of 5 cm. (Use π = 3.14)"
        }
    ]

# Sidebar
with st.sidebar:
    st.title("📚 QuizArena")
    st.markdown("---")
    
    if st.button("📊 Homepage", use_container_width=True):
        st.switch_page("pages/Homepage.py")

    if st.button("🔍 Shop for Questions", use_container_width=True):
        st.switch_page("pages/Question_Shopping.py")
        # TODO: Connect to Pari's Question Shopping page
    
    if st.button("📝 Create Questions", use_container_width=True):
        st.info("Create Questions page coming soon!")
        # TODO: Connect to Create Questions page
    
    if st.button(" My Profile", use_container_width=True):
        st.info("My Profile page coming soon!")
        # TODO: Connect to My Profile page

    if st.button("Documentation", use_container_width=True):
        st.info("Documentation page coming soon!")
        # TODO: Connect to Documentation page

    if st.button("My Bookmarks", use_container_width=True):
        st.info("My Bookmarks page coming soon!")
        # TODO: Connect to My Bookmarks page

    st.markdown("---")
    
    if st.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.switch_page("pages/Login.py")

# Main header
col_header1, col_header2, col_header3 = st.columns([2, 4, 2])

with col_header2:
    st.title("My Cart")

with col_header3:
    if st.button("← Back to Search", type="secondary"):
        st.switch_page("pages/Question Shopping.py")
        # TODO: Connect to Pari's Question Shopping page

st.markdown("---")

# Main layout - cart items on left, summary on right
col_main, col_summary = st.columns([2, 1])

# Left column - Cart items
with col_main:
    if len(st.session_state.cart_items) == 0:
        st.info("🛒 Your cart is empty. Add some questions to get started!")
    else:
        for item in st.session_state.cart_items:
            with st.container():
                # Question card
                col_badge, col_type, col_diff = st.columns([1, 2, 2])
                
                with col_type:
                    st.markdown(f"**Type:** {item['type']}")
                
                with col_diff:
                    # Color code difficulty
                    if item['difficulty'] == 'Easy':
                        st.success(f"🟢 {item['difficulty']}")
                    elif item['difficulty'] == 'Medium':
                        st.warning(f"🟡 {item['difficulty']}")
                    else:  # Hard
                        st.error(f"🔴 {item['difficulty']}")
                
                # Question text
                st.markdown(f"### {item['question']}")
                
                # Action buttons
                col_edit, col_remove, col_space = st.columns([1, 1, 4])
                
                with col_edit:
                    if st.button("✏️ Edit", key=f"edit_{item['id']}", use_container_width=True):
                        st.info(f"Edit question {item['id']} - Coming soon!")
                
                with col_remove:
                    if st.button("🗑️ Remove", key=f"remove_{item['id']}", use_container_width=True, type="secondary"):
                        # Remove item from cart
                        st.session_state.cart_items = [i for i in st.session_state.cart_items if i['id'] != item['id']]
                        st.success(f"Question removed from cart!")
                        st.rerun()
                
                st.markdown("---")

# Right column - Paper Selection & Summary
with col_summary:
    st.subheader("Order Summary")
    
    # Questions selected
    st.metric(
        label="Questions Selected",
        value=len(st.session_state.cart_items)
    )
    
    st.markdown("---")
    
    # Paper Selection Section
    st.subheader("📄 Add to Paper")
    
    # Get list of unfinished papers
    unfinished_papers = [name for name, paper in st.session_state.papers.items() 
                         if paper["status"] == "unfinished"]
    
    # Paper selection mode
    paper_mode = st.radio(
        "Choose option:",
        ["Add to existing paper", "Create new paper"],
        label_visibility="collapsed"
    )
    
    selected_paper = None
    new_paper_name = None
    course_code = None
    academic_year = None
    paper_type = None
    
    if paper_mode == "Add to existing paper":
        if unfinished_papers:
            selected_paper = st.selectbox(
                "Select Paper:",
                unfinished_papers,
                help="Only unfinished papers are shown"
            )
            
            # Show paper info
            if selected_paper:
                paper_info = st.session_state.papers[selected_paper]
                st.info(f"📝 {len(paper_info['questions'])} questions currently in {selected_paper}")
        else:
            st.warning("⚠️ No unfinished papers available. Create a new one!")
            paper_mode = "Create new paper"
    
    if paper_mode == "Create new paper":
        st.markdown("**New Paper Details:**")
        
        col_course, col_ay = st.columns(2)
        
        with col_course:
            course_code = st.text_input(
                "Course Code:",
                placeholder="e.g., ST3131",
                help="Enter the course code"
            )
        
        with col_ay:
            academic_year = st.text_input(
                "Academic Year:",
                placeholder="e.g., 25/26",
                help="Format: YY/YY"
            )
        
        paper_type = st.text_input(
            "Type:",
            placeholder="e.g., Midterm, Final, Quiz 1",
            help="Type of assessment"
        )
        
        # Generate paper name from fields
        if course_code and academic_year and paper_type:
            new_paper_name = f"{course_code} {academic_year} {paper_type}"
            st.caption(f"Paper will be created as: **{new_paper_name}**")
        else:
            new_paper_name = None
    
    st.markdown("---")
    
    # Add to Paper button
    can_proceed = (
        len(st.session_state.cart_items) > 0 and
        ((paper_mode == "Add to existing paper" and selected_paper) or
         (paper_mode == "Create new paper" and new_paper_name and 
          course_code and course_code.strip() and 
          academic_year and academic_year.strip() and 
          paper_type and paper_type.strip()))
    )
    
    if st.button(
        "➕ Add to Paper & Go to Assembly", 
        use_container_width=True, 
        type="primary", 
        disabled=not can_proceed
    ):
        # Determine target paper
        target_paper = None
        
        if paper_mode == "Create new paper":
            # Create new paper
            target_paper = new_paper_name.strip()
            st.session_state.papers[target_paper] = {
                "status": "unfinished",
                "course_code": course_code,
                "academic_year": academic_year,
                "type": paper_type,
                "questions": []
            }
            st.success(f"✅ Created new paper: {target_paper}")
        else:
            # Use selected existing paper
            target_paper = selected_paper
        
         
        # Add cart items to target paper
        for item in st.session_state.cart_items:
            new_question = {
                # FIX: Use the actual database ID (UUID string) from the cart item
                "id": item["id"],  
                "original": item["question"],
                "edited": item["question"]
            }
            st.session_state.papers[target_paper]["questions"].append(new_question)

        # --- Create backend assembly (store in DB) ---
        paper_info = st.session_state.papers[target_paper]
        question_ids = [q["id"] for q in paper_info["questions"]]  # Local IDs (temporary)

        with st.spinner("Creating assembly in backend..."):
            token = st.session_state.get("access_token")
            if token:
                api_client.set_token(token)
                response = api_client.create_assembly(
                    title=target_paper,
                    description=f"{paper_info.get('course_code', '')} {paper_info.get('type', '')}",
                    question_ids=question_ids
                )
            else:
                st.error("⚠️ You are not authenticated. Please login again.")
                st.stop()
            response = api_client.create_assembly(
                title=target_paper,
                description=f"{paper_info.get('course_code', '')} {paper_info.get('type', '')}",
                question_ids=question_ids
            )

        if response.get("success"):
            new_assembly_id = response["assembly_id"]
            st.session_state.papers[target_paper]["assembly_id"] = new_assembly_id
            st.success(f"✅ Assembly created! ID: {new_assembly_id}")
        else:
            st.error(response.get("error", "Failed to create assembly. Please check server logs."))
            
        # Clear cart after adding
        num_added = len(st.session_state.cart_items)
        st.session_state.cart_items = []
        
        # Store selected paper for Assembly page
        st.session_state.selected_paper_for_assembly = target_paper
        
        st.success(f"✅ Added {num_added} questions to {target_paper}!")
        st.balloons()
        
        # Redirect to Assembly page
        st.switch_page("pages/Assembly.py")
    
    # Show help text
    if len(st.session_state.cart_items) == 0:
        st.caption("Add questions to your cart to proceed")
    elif paper_mode == "Create new paper" and not (course_code and academic_year and paper_type):
        st.caption("⚠️ Fill in all paper details to continue")
    elif paper_mode == "Add to existing paper" and not selected_paper:
        st.caption("⚠️ Select a paper to continue")

# Footer
st.markdown("---")
col_footer1, col_footer2, col_footer3 = st.columns(3)

with col_footer1:
    st.caption("Quick Links")

with col_footer2:
    st.caption("Resources")

with col_footer3:
    st.caption("Company")