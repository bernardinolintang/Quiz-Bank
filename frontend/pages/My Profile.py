import streamlit as st
import pandas as pd
import sys
import os

# Add parent directory to path to import api_client
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from api_client import api_client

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

# Check if user is logged in
if "access_token" not in st.session_state or not st.session_state.access_token:
    st.warning("⚠️ Please log in to view your profile")
    if st.button("Go to Login"):
        st.switch_page("Login.py")
    st.stop()

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.logged_in = False
    st.switch_page("Login.py")
    
# Set token for API client
api_client.set_token(st.session_state.access_token)

# Fetch current user data
@st.cache_data(ttl=300)
def get_current_user():
    return api_client.get_current_user()

user_data = get_current_user()

if user_data and "error" not in user_data:
    # Display user profile
    st.image("https://emojipedia-us.s3.amazonaws.com/source/skype/289/face-with-raised-eyebrow_1f928.png", width=80)
    
    # Display full name from database
    full_name = f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip()
    if not full_name:
        full_name = user_data.get('username', 'User')
    
    st.markdown(f"### {full_name}")
    st.markdown("Department of Data Science & Statistics")
else:
    st.error("Failed to load user profile")
    st.stop()

st.divider()

# ================== Courses Section ==================

st.write("### Courses")

# Fetch NUSMods modules (cached)
@st.cache_data(ttl=3600)
def get_nusmods_modules():
    result = api_client.get_nusmods_modules()
    return result.get("modules", [])

module_options = get_nusmods_modules()

# Generate semester options
def generate_semester_options():
    years = ["AY23/24", "AY24/25", "AY25/26"]
    periods = ["Sem 1", "Sem 2", "Special Term (Part 1)", "Special Term (Part 2)"]
    options = []
    for year in years:
        for period in periods:
            options.append(f"{year} {period}")
    return options

semester_options = generate_semester_options()
status_options = ["Completed", "In Progress", "To Be Taught"]

# Fetch user's courses
def fetch_user_courses():
    result = api_client.get_user_courses()
    if "error" in result:
        st.error(f"Error loading courses: {result['error']}")
        return []
    return result.get("courses", [])

# Initialize session state for courses if not exists
if "courses_data" not in st.session_state:
    st.session_state.courses_data = fetch_user_courses()

if "refresh_courses" not in st.session_state:
    st.session_state.refresh_courses = False

# Refresh courses if flag is set
if st.session_state.refresh_courses:
    st.session_state.courses_data = fetch_user_courses()
    st.session_state.refresh_courses = False

# Convert to DataFrame for editing
if st.session_state.courses_data:
    courses_df = pd.DataFrame(st.session_state.courses_data)
    # Keep ID for internal tracking but don't display it
    # Create display dataframe without ID column
    display_df = courses_df[["course_code", "semester", "status"]].copy()
    display_df.columns = ["Course", "Semester", "Status"]
    # Store the ID mapping separately for later use
    id_mapping = dict(zip(
        zip(courses_df["course_code"], courses_df["semester"], courses_df["status"]),
        courses_df["id"]
    ))
else:
    # Empty dataframe with correct structure
    display_df = pd.DataFrame(columns=["Course", "Semester", "Status"])
    id_mapping = {}

# Display editable dataframe
st.write("**Edit your courses below:**")

edited_df = st.data_editor(
    display_df,
    column_config={
        "Course": st.column_config.SelectboxColumn(
            "Course",
            help="Select module code",
            options=module_options,
            required=True,
            width="medium"
        ),
        "Semester": st.column_config.SelectboxColumn(
            "Semester",
            help="Select semester",
            options=semester_options,
            required=True,
            width="medium"
        ),
        "Status": st.column_config.SelectboxColumn(
            "Status",
            help="Select status",
            options=status_options,
            required=True,
            width="medium"
        )
    },
    num_rows="dynamic",  # Allow adding/removing rows
    use_container_width=True,
    hide_index=True,
    key="courses_editor"
)

# Buttons for saving and refreshing
col1, col2 = st.columns([1, 4])

with col1:
    save_button = st.button("💾 Save Changes", type="primary")

with col2:
    refresh_button = st.button("🔄 Refresh")

if refresh_button:
    st.session_state.refresh_courses = True
    st.rerun()

if save_button:
    try:
        with st.spinner("Saving changes..."):
            # Create lookup sets for original and edited rows (using composite key)
            # Composite key: (course_code, semester, status)
            original_rows = set()
            original_to_id = {}
            
            if not display_df.empty:
                for _, row in display_df.iterrows():
                    key = (row["Course"], row["Semester"], row["Status"])
                    original_rows.add(key)
                    # Map composite key to ID from the stored mapping
                    if key in id_mapping:
                        original_to_id[key] = id_mapping[key]
            
            edited_rows = set()
            if not edited_df.empty:
                for _, row in edited_df.iterrows():
                    if pd.notna(row["Course"]) and pd.notna(row["Semester"]):
                        edited_rows.add((row["Course"], row["Semester"], row["Status"]))
            
            # Find deleted rows (in original but not in edited)
            deleted_rows = original_rows - edited_rows
            
            # Find new rows (in edited but not in original)
            new_rows = edited_rows - original_rows
            
            # Find updated rows
            # Since we use composite key, any change creates a "delete old + add new" scenario
            # But if user edits a cell, we want to detect it as an update, not delete+add
            # For simplicity, we'll treat rows present in both as "no change" 
            # and let delete+add handle the rest
            
            errors = []
            success_count = 0
            
            # Delete removed courses
            for row_key in deleted_rows:
                if row_key in original_to_id:
                    course_id = original_to_id[row_key]
                    result = api_client.delete_user_course(course_id)
                    if result.get("success"):
                        success_count += 1
                    else:
                        errors.append(f"Failed to delete course {row_key[0]}: {result.get('error', 'Unknown error')}")
            
            # Add new courses
            for row_key in new_rows:
                course_code, semester, status = row_key
                result = api_client.add_user_course(
                    course_code=course_code,
                    semester=semester,
                    status=status if pd.notna(status) else "To Be Taught"
                )
                if result.get("success"):
                    success_count += 1
                else:
                    errors.append(f"Failed to add course {course_code}: {result.get('error', 'Unknown error')}")
            
            # Show results
            if errors:
                st.error(f"Some operations failed:\n" + "\n".join(errors))
            
            if success_count > 0:
                st.success(f"✅ Successfully saved {success_count} change(s)!")
                # Refresh data
                st.session_state.refresh_courses = True
                st.rerun()
            elif not errors:
                st.info("No changes detected")
                
    except Exception as e:
        st.error(f"Error saving changes: {str(e)}")

# Help section
with st.expander("ℹ️ How to use"):
    st.markdown("""
    **Adding a course:**
    - Click the "+" button at the bottom of the table
    - Select the course code, semester, and status
    - Click "Save Changes"
    
    **Editing a course:**
    - Click on any cell to edit
    - Use the dropdowns to change values
    - Click "Save Changes"
    
    **Deleting a course:**
    - Click the "×" button on the left of the row
    - Click "Save Changes"
    
    **Status options:**
    - **Completed**: Course has been taught
    - **In Progress**: Currently teaching
    - **To Be Taught**: Scheduled for future
    """)

