import streamlit as st
import time
from datetime import datetime
from api_client import api_client

# Page config
st.set_page_config(
    page_title="Sign Up - QuizArena", 
    page_icon=":stadium:", 
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Create two columns
col1, col2 = st.columns(2)

# Left column - Branding
with col1:
    st.title("🏟 QuizArena")
    st.header("Build Better Exams, Together!")
    
    st.markdown("---")
    
    st.subheader("Features:")
    st.markdown("✅ 10,000+ curated questions")
    st.markdown("✅ Collaborative question sharing")
    st.markdown("✅ Student performance tracking")
    
    st.markdown("---")
    
    st.info("*'Quiz Bank saved me 10 hours on exam prep'* - Prof. Chen, NUS")
    st.success("*'Best databank 4ever!'* - blah blah")

# Right column - Signup Form
with col2:
    st.title("Sign Up")
    # TODO: Implement social signups but not a priority at all

    # Social signup buttons
    st.subheader("Other signup options:")
    col_social1, col_social2 = st.columns(2)
    with col_social1:
        
        if st.button("🔵 Sign up with NUS", use_container_width=True):
            st.info("NUS signup not implemented yet")
    with col_social2:
        if st.button("🔴 Sign up with Microsoft", use_container_width=True):
            st.info("Microsoft signup not implemented yet")
    
    st.markdown("**or**")
    
    # Signup form
    with st.form("signup_form"):
        # Name fields
        col_first, col_last = st.columns(2)
        with col_first:
            first_name = st.text_input("First Name*", placeholder="First name")
        with col_last:
            last_name = st.text_input("Last Name*", placeholder="Last name")
        
        # Username
        username = st.text_input("Username*", placeholder="Choose a username")
        
        # Email
        email = st.text_input("Email*", placeholder="Enter your email")
        
        # Password fields
        password = st.text_input("Password*", type="password", placeholder="Enter password (min 8 characters)")
        confirm_password = st.text_input("Re-enter Password*", type="password", placeholder="Confirm password")
        
        # Date of birth
        dob = st.date_input(
            "Date of Birth*",
            value=None,
            min_value=datetime(1940, 1, 1),
            max_value=datetime.now()
        )

        # Institution
        # TODO: Connect to database or ignore if user can input custom institution (not priority)
        institution = st.selectbox(
            "Institution*",
            ["Select Institution", "National University of Singapore", "MIT", "Stanford", "Harvard", "Other"]
        )
        
        submit = st.form_submit_button("Sign Up", use_container_width=True, type="primary")

        # TODO: Connect to user details database 

        if submit:
            # Validation
            errors = []
            
            if not first_name or not last_name:
                errors.append("⚠️ Please enter your full name")
            if not username:
                errors.append("⚠️ Please choose a username")
            if not email:
                errors.append("⚠️ Please enter your email")
            if not password or not confirm_password:
                errors.append("⚠️ Please enter and confirm your password")
            elif password != confirm_password:
                errors.append("⚠️ Passwords don't match")
            elif len(password) < 8:
                errors.append("⚠️ Password must be at least 8 characters")
            if not dob:
                errors.append("⚠️ Please enter your date of birth")
            if institution == "Select Institution":
                errors.append("⚠️ Please select your institution")
            
            if errors:
                for error in errors:
                    st.error(error)
            else:
                
                # Call backend signup API
                with st.spinner("Creating your account..."):
                    try:
                        dob_str = dob.isoformat() if dob else None
                        resp = api_client.signup(
                            first_name=first_name,
                            last_name=last_name,
                            username=username,
                            email=email,
                            password=password,
                            dob=dob_str,
                            institution=institution,
                        )

                        if resp.get("success"):
                            st.success("✅ Account created successfully!")

                            # Store info in session state for login page
                            st.session_state.signup_success = True
                            st.session_state.signup_email = email
                            st.session_state.signup_name = f"{first_name} {last_name}"

                            time.sleep(1)
                            st.switch_page("Login.py")
                        else:
                            err = resp.get("error") or resp.get("message") or "Signup failed."
                            st.error(f"❌ {err}")
                    except Exception as e:
                        st.error(f"❌ Signup error: {e}")
    
    # Login link
    st.markdown("---")
    st.write("Already have an account?")
    if st.button("Login", use_container_width=True):
        st.switch_page("Login.py")