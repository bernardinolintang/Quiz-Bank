import streamlit as st
import pandas as pd

st.set_page_config(page_title="My Profile", layout="centered")

st.image("https://emojipedia-us.s3.amazonaws.com/source/skype/289/face-with-raised-eyebrow_1f928.png", width=80)
st.markdown("### Isaac Chin\nDepartment of Data Science & Statistics")

data = pd.DataFrame({
    "Course": ["DSA3101", "DSA3101", "DSA3101"],
    "Semester": ["23/24 S1", "23/24 S2", "25/26 S1"],
    "Status": ["✅", "✅", "🕒"]
})

st.write("### Courses")
st.table(data)
