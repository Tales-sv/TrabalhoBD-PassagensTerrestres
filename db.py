import streamlit as st
from supabase import Client, create_client

@st.cache_resource
def get_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets.get("SUPABASE_PUBLISHABLE_KEY") or st.secrets["SUPABASE_KEY"]
    return create_client(url, key)