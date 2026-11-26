import streamlit as st

st.set_page_config(layout="wide", page_title="LNG Course Master Hub")

st.title("🏭 GLOMACS LNG Technologies & Production Master Simulator")
st.markdown("""
Welcome to the interactive simulation hub for the LNG Course. 

Use the **sidebar on the left** to navigate through the different plant models we have built during the course.
""")

st.subheader("📚 Course Modules Available:")
st.markdown("""
*   **🌍 1. South Africa Import & CCGT:** Focuses on BOG management, FSU vs. Onshore storage, the Zeebrugge Rollover, and Cold Energy integration.
*   **🏭 2. Global Export Plant:** Focuses on Liquefaction technologies (C3MR, DMR, SMR), Hydrate formation, CO2 freezing, and plant capacity limits.
*   **⚖️ 3. Day 5 Safety & Custody:** Focuses on Gas Chromatograph errors, Wobbe Index flashback, Methane Slip, and Emergency Shutdown (ESD) failures.
""")

st.info("👈 **Please select a module from the sidebar to begin the simulation.**")
