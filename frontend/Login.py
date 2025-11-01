import streamlit as st
import time
from api_client import api_client

# Page config
st.set_page_config(
    page_title="Login - QuizArena", 
    page_icon=":stadium:", 
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.session_state.logged_in = False

# Add CSS to completely hide sidebar
st.markdown("""
    <style>
        [data-testid="stSidebar"] {
            display: none;
        }
    </style>
""", unsafe_allow_html=True)

# Check if just signed up
if st.session_state.get('signup_success', False):
    st.success(f"✅ Account created successfully! Welcome {st.session_state.get('signup_name', '')}!")
    st.info(f"Please login with: {st.session_state.get('signup_email', '')}")
    st.session_state.signup_success = False

# Create two columns
col1, col2 = st.columns(2)

# Left column - Branding
with col1:
    st.title("🏟 QuizArena")
    st.header("Build Better Exams, Together!")
    
    st.markdown("---")
    
    st.subheader("Features:")
    st.markdown("✅ Create your own questions")
    st.markdown("✅ Put all your questions in one place")
    st.markdown("✅ Make your own quiz or exam")
    
    st.markdown("---")
    
    st.info("*'Quiz Bank saved me 10 hours on exam prep'* - Prof. Chen, NUS")
    st.success("*'Best databank 4ever!'* - blah blah")

# Right column - Login Form
with col2:
    st.title("Login")
    # Login form
    # TODO: Implement proper authentication and security measures + password retrieval
    with st.form("login_form"):
        email = st.text_input("Email / Username", placeholder="Enter your email or username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        
        col_remember, col_forgot = st.columns([1, 1])
        with col_remember:
            remember = st.checkbox("Remember me")
        with col_forgot:
            if st.form_submit_button("Forgot Password?"):
                st.switch_page("pages/Forgot_Password.py")
        
        submit = st.form_submit_button("LOGIN", use_container_width=True, type="primary")
        
        if submit:
            # TODO: Implement proper authentication and strength checks

            if not email or not password:
                st.error("⚠️ Please fill in all fields")
            else:
                # Your authentication logic here
                with st.spinner("Logging in..."):
                    time.sleep(1)
                    
                    # Demo: Check credentials (replace with real authentication)
                    login_response = api_client.login(email, password)
                    if login_response.get("success"):  # Replace with actual check
                        st.session_state.logged_in = True
                        st.session_state.user_email = email
                        st.session_state.access_token = login_response.get("token")
                        st.success("✅ Login successful! Redirecting...")
                        time.sleep(1)
                        st.switch_page("pages/Homepage.py")  
                    else:
                        st.error("❌ Invalid credentials")
    
    # Sign up link
    st.markdown("---")
    st.write("Don't have an account?")
    if st.button("Sign Up!", use_container_width=True):
        st.switch_page("pages/Signup.py")
