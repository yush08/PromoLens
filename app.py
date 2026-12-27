"""PromoLens.

    streamlit run app.py
"""
import streamlit as st

from ui import STYLE

st.set_page_config(page_title="PromoLens", page_icon=":material/storefront:", layout="wide")
st.html(STYLE)
st.logo("assets/logo.svg", size="large")
st.navigation([
    st.Page("views/example.py", title="Worked example", default=True),
    st.Page("views/your_campaign.py", title="Analyze your own campaign", url_path="your-campaign"),
], position="top").run()
