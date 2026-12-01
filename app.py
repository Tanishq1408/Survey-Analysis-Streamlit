"""Healthy Employees: Challenge 4 prototype (MPMD 3.1, HTW Berlin).
Run with:  streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="Healthy Employees", page_icon=":material/spa:", layout="wide",
                   initial_sidebar_state="expanded")

from core import theme  # noqa: E402

theme.inject_css()

pages = {
    "HR view (aggregate only)": [
        st.Page("views/overview.py", title="Overview", icon=":material/dashboard:", default=True),
        st.Page("views/gaps.py", title="Support gap finder", icon=":material/travel_explore:"),
        st.Page("views/simulator.py", title="Impact simulator", icon=":material/tune:"),
        st.Page("views/org_pulse.py", title="Our pulse vs benchmark", icon=":material/upload_file:"),
    ],
    "Employee view": [
        st.Page("views/self_check.py", title="Private self-check", icon=":material/lock_person:"),
        st.Page("views/resources.py", title="Support & resources", icon=":material/favorite:"),
    ],
    "Project": [
        st.Page("views/trust.py", title="Trust centre", icon=":material/verified_user:"),
        st.Page("views/project.py", title="Project & data", icon=":material/menu_book:"),
    ],
}
nav = st.navigation(pages)

with st.sidebar:
    st.divider()
    st.caption("Advisory and voluntary. Not a diagnosis. No hiring or HR decisions. No individual reporting. "
               "Nothing you type is stored.")
    st.page_link("views/resources.py", label="Need support now?", icon=":material/favorite:")

nav.run()
