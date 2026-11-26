import streamlit as st

# Update the browser tab title and layout
st.set_page_config(layout="wide", page_title="LNG Value Chain | Dr. Amjad Shah")

# Main Title and Subtitle
st.title("🏭 LNG Value Chain")
st.subheader("By Dr. Amjad Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng.")

st.markdown("""
Welcome to the interactive simulation hub for the LNG Value Chain course. 

Use the **sidebar on the left** to navigate through the different plant models, thermodynamic simulations, and real-world case studies.
""")

# Hidden Contact section using st.expander
with st.expander("📧 Contact & Enquiries"):
    st.markdown("""
    For enquiries about this tool or to request a custom version, please contact:
    **petromentor1@gmail.com**
    
    However, please book all trainings via your host Glomacs/PetroKnowledge.
    """)

st.subheader("📚 Course Modules Available:")
st.markdown("""
*   **🌍 1. South Africa Import & CCGT:** Focuses on BOG management, FSU vs. Onshore storage, the Zeebrugge Rollover, and Cold Energy integration.
*   **🏭 2. Global Export Plant:** Focuses on Liquefaction technologies (C3MR, DMR, SMR), Hydrate formation, CO2 freezing, and plant capacity limits.
*   **⚖️ 3. Day 5 Safety & Custody:** Focuses on Gas Chromatograph errors, Wobbe Index flashback, Methane Slip, and Emergency Shutdown (ESD) failures.
""")

st.info("👈 **Please select a module from the sidebar to begin.**")
