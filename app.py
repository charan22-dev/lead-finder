"""Lead Finder dashboard. Run: streamlit run app.py   (or double-click start.command)"""
import os
import pandas as pd
import streamlit as st

import review

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.exists(os.path.join(HERE, "data", "ranked_leads.csv"))
FOLDER = os.path.join(HERE, "data") if REAL else os.path.join(HERE, "sample", "data")


def load(name):
    path = os.path.join(FOLDER, name)
    return pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False) if os.path.exists(path) else pd.DataFrame()


st.set_page_config(page_title="Lead Finder", page_icon="🎯", layout="wide")
companies, leads, firms, drafts = (load(f"{n}.csv") for n in ("us_companies", "ranked_leads", "indian_firms", "drafts"))
if companies.empty or leads.empty:
    st.error("No lists found. Run find_jobs.py and then score_leads.py first (add --sample to both for the demo).")
    st.stop()

st.title("Lead Finder")
st.write("US companies hiring for Snowflake, Databricks or Microsoft Fabric, with proof, and a clear list of who not to contact.")
if not REAL:
    st.info("Demo mode: every company shown here is made up. Any match with a real one is an accident.")

blocked = companies[companies["decision"] == "don't contact"]
check = companies[companies["decision"] == "check"]
a, b, c, d = st.columns(4)
a.metric("Companies checked", len(companies))
b.metric("Ready to contact", int((leads["ready"] == "yes").sum()))
c.metric("Need a check", len(check) + int((leads["ready"] != "yes").sum()))
d.metric("Don't contact", len(blocked))

names = ["Leads", "Emails", "Check first", "Don't contact"] + ([] if firms.empty else ["Indian firms to pitch"])
tabs = st.tabs(names)
link = {"proof_link": st.column_config.LinkColumn("Job post", display_text="Open")}

with tabs[0]:
    only_ready = st.toggle("Show only leads that are ready", value=False)
    shown = leads[leads["ready"] == "yes"] if only_ready else leads
    table = shown.assign(ready=shown["ready"].where(shown["ready"] == "yes", "not yet"))
    st.dataframe(table[["score", "company", "job_title", "platforms", "posted_on", "ready", "proof_link"]],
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

with tabs[1]:
    st.write("Read each email, change what you want, then approve or reject it. **This app never sends anything.**")
    sender = review.load_sender(FOLDER)
    with st.expander("Who is the email from?", expanded=not sender):
        with st.form("sender"):
            typed = {key: st.text_input(label, sender.get(key, "")) for key, label in review.SENDER_FIELDS.items()}
            if st.form_submit_button("Save"):
                review.save_sender(FOLDER, typed)
                st.rerun()

    ready = leads[leads["ready"] == "yes"]
    todo = ready.merge(drafts, on="website") if not drafts.empty else pd.DataFrame()
    if todo.empty:
        st.info("No emails drafted yet.")
    else:
        done = review.reviews(FOLDER)

        def label(site):
            row = todo[todo["website"] == site].iloc[0]
            state = "opted out" if review.is_blocked(FOLDER, site) else done.get(site, {}).get("answer", "to review")
            return f"{row['company']} ({state})"

        site = st.selectbox("Company to review", todo["website"], format_func=label)
        row, old = todo[todo["website"] == site].iloc[0], done.get(site, {})
        st.write(f"**Why now:** {row['why_now']}")
        st.write(f"**From the job page (in our words):** {row['from_the_page']}")
        st.write(f"**Send to:** {row['send_to']}")
        st.link_button("Open the job page", row["proof_link"])
        if review.is_blocked(FOLDER, site):
            st.error("This company opted out. Don't write to them.")
        else:
            # new sender details give new boxes, so the text refreshes
            key = f"{site}-{hash(tuple(sorted(sender.items())))}"
            subject = st.text_input("Subject", old.get("subject") or row["subject"], key=f"s-{key}")
            body = st.text_area("Email", review.fill(old.get("body") or row["body"] + review.FOOTER, sender), height=380, key=f"b-{key}")
            blanks = review.missing(subject + body)
            if blanks:
                st.warning("Fill in 'Who is the email from?' before approving. Still blank: " + ", ".join(blanks))
            yes, no, never = st.columns(3)
            if yes.button("Approve", type="primary", disabled=bool(blanks), width="stretch"):
                review.save_review(FOLDER, site, row["company"], "approved", subject, body)
                st.rerun()
            if no.button("Reject", width="stretch"):
                review.save_review(FOLDER, site, row["company"], "rejected", subject, body)
                st.rerun()
            if never.button("Never contact", width="stretch"):
                review.add_opt_out(FOLDER, site, row["company"], "Marked in the app")
                st.rerun()

    approved = review.ready_to_send(FOLDER, leads.to_dict("records"))
    st.write(f"**{len(approved)} approved.** Add the first name and email address by hand before sending.")
    if approved:
        st.download_button("Download approved emails", pd.DataFrame(approved).to_csv(index=False).encode("utf-8-sig"), "approved_emails.csv")

    st.subheader("Opt-out list")
    st.caption("When someone says stop, add them here the same day. US law allows 10 business days at most.")
    with st.form("opt_out", clear_on_submit=True):
        who, why = st.text_input("Company website"), st.text_input("Reason")
        if st.form_submit_button("Add to the list") and who.strip():
            review.add_opt_out(FOLDER, who, who, why)
            st.rerun()
    if review.opt_outs(FOLDER):
        st.dataframe(pd.DataFrame(review.opt_outs(FOLDER)), hide_index=True, width="stretch")

for tab, frame in ((tabs[2], check), (tabs[3], blocked)):
    with tab:
        st.dataframe(frame[["company", "reason", "job_title", "proof_link"]], hide_index=True, width="stretch",
                     column_config={"company": "Company", "reason": "Reason", "job_title": "Job", **link})

if not firms.empty:
    with tabs[4]:
        st.dataframe(firms[["ready_to_message", "company", "city", "recent_reason", "reason_date", "note", "reason_link"]],
                     hide_index=True, width="stretch", column_config={
                         "ready_to_message": "Ready?", "company": "Company", "city": "City", "recent_reason": "Reason to message",
                         "reason_date": "Date", "note": "Note", "reason_link": st.column_config.LinkColumn("Source", display_text="Open")})
