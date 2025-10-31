import streamlit as st
import time
from api_client import api_client 

# Page config
st.set_page_config(
    page_title="Forgot Password - QuizArena", 
    page_icon="🎓", 
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Add CSS to completely hide sidebar
st.markdown("""
    <style>
        [data-testid="stSidebar"] {
            display: none;
        }
    </style>
""", unsafe_allow_html=True)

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
    
    st.info("*'QuizBank saved me 10 hours on exam prep'* - Prof. Chen, NUS")
    st.success("*'Best databank 4ever!'* - blah blah")

# Right column - Forgot Password Form
with col2:
    st.title("Forgot Password")
    st.write("Enter your email to reset your password")
    
    st.markdown("---")
    
    # Forgot password form

    with st.form("forgot_password_form"):
        email_or_username = st.text_input("Email*", placeholder="Enter your email or username")
        new_password = st.text_input("New Password*", type="password", placeholder="Enter your new password")   
        cfm_password = st.text_input("Confirm New Password*", type="password", placeholder="Re-enter your new password")   
                
        submit = st.form_submit_button("Reset Password", use_container_width=True, type="primary")
        
        if submit:
            if not email_or_username or not new_password or not cfm_password:
                st.error("⚠️ Please enter all fields.")
            if new_password != cfm_password:
                st.error("⚠️ New password and confirmation do not match.")
            else:
                # 1. Prepare data payload
                data = {
                    "email": email_or_username,
                    "new_password": new_password
                }
                
                # 2. Call the backend API (Assuming api_client.post is available)
                with st.spinner("Processing password reset..."):
                    
                    response = api_client.direct_reset_password(
                    email = email_or_username,
                    new_password = new_password
                    )
                    
                    
                    if response.get("success"):
                        st.success(f"✅ {response['message']}")
                        st.info("You can now log in with your new password!")
                        # Redirect to login page after success
                        time.sleep(1)
                        st.switch_page("Login.py")
                    else:
                        # This should be the 'User not found' or 'An error occurred' generic message
                        st.error(f"❌ Failed to reset password: {response.get('error', response.get('message', 'Check backend logs.'))}")
    # Back to login link
    
    # Back to login link
    st.markdown("---")
    st.write("Remember your password?")
    if st.button("← Back to Login", use_container_width=True):
        st.switch_page("Login.py")