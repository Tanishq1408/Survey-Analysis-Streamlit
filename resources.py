import streamlit as st

from core import theme
from core.resources import COMPANY_SLOT, RESOURCES
from core.theme import callout

theme.header("Support & resources", "Always available, no sign-in, nothing tracked.")
callout("<b>If you or someone else is in immediate danger, call your local emergency number (112 in Germany and the EU).</b>", "alert")

st.subheader("At your company")
st.markdown(COMPANY_SLOT)

st.subheader("Free and confidential helplines")
for r in RESOURCES:
    c1, c2, c3 = st.columns([1, 2.2, 2])
    c1.markdown(f"<span class='pill'>{r['region']}</span>", unsafe_allow_html=True)
    c2.markdown(f"**{r['name']}**")
    c3.markdown(f"{r['contact']}" + (f"  \n[{r['url'].replace('https://', '')}]({r['url']})" if r["url"] else ""))

st.subheader("Talking to your employer")
st.markdown("""
- You don't have to share a diagnosis. Often you only need to say what you need: *a lighter week, a flexible start, time off.*
- Ask HR or the works council what confidential options exist before you decide anything.
- A GP, company doctor or employee assistance service can be a first step. Using one is a sign of looking after yourself.
""")
st.subheader("Supporting a colleague")
st.markdown("""
- Ask once, privately, and listen. You don't need to fix anything.
- Don't pass on what you hear. Let them choose who else knows.
- Point to the resources above, and look after yourself too.
""")
st.caption("This page is general information, not medical advice. "
           "Numbers and links must be re-checked by the SMO HR team before any real rollout.")
