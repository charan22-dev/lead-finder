"""Lead Finder dashboard. Run: streamlit run app.py   (or double-click start.command)"""
import os
import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.exists(os.path.join(HERE, "data", "ranked_leads.csv"))
FOLDER = os.path.join(HERE, "data") if REAL else os.path.join(HERE, "sample", "data")


def load(name):
    path = os.path.join(FOLDER, name)
    return pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False) if os.path.exists(path) else pd.DataFrame()


st.set_page_config(page_title="Lead Finder", page_icon="🎯", layout="wide")
companies, leads, firms = load("us_companies.csv"), load("ranked_leads.csv"), load("indian_firms.csv")
if companies.empty or leads.empty:
    st.error("No lists found. Run find_jobs.py and then score_leads.py first (add --sample to both for the demo).")
    st.stop()

st.title("Lead Finder")
st.write("US companies hiring for Snowflake, Databricks or Microsoft Fabric, with proof, and a clear list of who not to contact.")
if not REAL:
    st.info("Demo mode: every company shown here is made up.")

blocked = companies[companies["decision"] == "don't contact"]
check = companies[companies["decision"] == "check"]
a, b, c, d = st.columns(4)
a.metric("Companies checked", len(companies))
b.metric("Ready to contact", int((leads["ready"] == "yes").sum()))
c.metric("Need a check", len(check) + int((leads["ready"] != "yes").sum()))
d.metric("Don't contact", len(blocked))

names = ["Leads", "Check first", "Don't contact"] + ([] if firms.empty else ["Indian firms to pitch"])
tabs = st.tabs(names)
link = {"proof_link": st.column_config.LinkColumn("Job post", display_text="Open")}

with tabs[0]:
    only_ready = st.toggle("Show only leads that are ready", value=False)
    shown = leads[leads["ready"] == "yes"] if only_ready else leads
    st.dataframe(shown[["score", "company", "job_title", "platforms", "posted_on", "ready", "proof_link"]],
                 hide_index=True, width="stretch", column_config={
                     "score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%d"),
                     "company": "Company", "job_title": "Job", "platforms": "Tools", "posted_on": "Posted", "ready": "Ready?", **link})
    if len(shown):
        st.subheader("Why this lead?")
        pick = st.selectbox("Company", shown["company"])
        row = shown[shown["company"] == pick].iloc[0]
        st.write(f"**{row['company']}** scores **{row['score']} out of 100**.")
        for part in filter(None, row["why_this_score"].split("; ")):
            st.write(f"- {part}")
        if row["note"]:
            st.write(f"**Note:** {row['note']}")
        st.write("**Line from the job post** (shortened text):")
        st.text(row["proof_quote"])
        st.link_button("Open the job post", row["proof_link"])

for tab, frame in ((tabs[1], check), (tabs[2], blocked)):
    with tab:
        st.dataframe(frame[["company", "reason", "job_title", "proof_link"]], hide_index=True, width="stretch",
                     column_config={"company": "Company", "reason": "Reason", "job_title": "Job", **link})

if not firms.empty:
    with tabs[3]:
        st.dataframe(firms[["ready_to_message", "company", "city", "recent_reason", "reason_date", "note", "reason_link"]],
                     hide_index=True, width="stretch", column_config={
                         "ready_to_message": "Ready?", "company": "Company", "city": "City", "recent_reason": "Reason to message",
                         "reason_date": "Date", "note": "Note", "reason_link": st.column_config.LinkColumn("Source", display_text="Open")})
