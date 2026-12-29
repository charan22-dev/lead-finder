# Lead Finder

Finds US companies that are hiring for Snowflake, Databricks or Microsoft Fabric right now, shows the proof, and says who **not** to contact. Built for Indian data firms that sell to the US.

**Status: demo project.** No email has been sent to anyone. Every company in the pictures and the sample data is made up.

![The leads tab: companies ranked by score, with the reason for each point](docs/leads.png)

<details><summary>See the email review screen</summary>

![The emails tab: why now, the draft email, and approve, reject and never contact buttons](docs/email.png)

</details>

## Try it
```
python find_jobs.py --sample
python score_leads.py --sample
python -m pytest tests
```
Tested on Python 3.13. For the dashboard: `pip install -r requirements.txt`, then `streamlit run app.py` (on a Mac, double-click `start.command`). For the tests: `pip install pytest`. The sample companies are made up. The real lead lists are kept out of this repo.

## Result so far (29 Dec 2026)
| US companies hiring | |
|---|---|
| Job posts pulled (posted 21-28 Dec) | 76 |
| Companies after removing repeats | 70 |
| Contact | 22 (12 with a live job page and a draft email) |
| Check by hand first | 16 |
| Don't contact | 32 |

## How accurate is it?
On 29 Dec we picked 20 random companies (from the 35 whose job is not on LinkedIn) and read the full job page.

- **15 of the 18 we could check were right.** Two pages were down or gone.
- All 8 "contact" calls in the sample were right.
- The 3 mistakes had one cause: our short copy of the job left out the tool's name, so the tool said "don't contact" when it should have said "check". Fixed.
- Outside the sample, reading every ready lead found 2 more to pull: one page asks agencies not to contact staff, and one may not be an open need.

Claude, which helped build the tool, read the pages. No person has rechecked them yet, and the fixes have not been tested on a new batch.

## How it decides
1. **Don't contact:** IT services firms (they compete with our client), jobs needing US citizens or clearance, dead job pages, and pages that ask sellers to stay away.
2. **Check:** the tool is only an option ("Snowflake or similar"), our short copy of the job doesn't name it, or the job isn't clearly data engineering.
3. **Contact:** a line in the job post shows the tool in real use. That line and its link are saved.

## Emails
Each ready lead has a reason to write now, a line from the job page in our own words, and a draft email. In the dashboard a person approves, edits or rejects each one. The app never sends email.

- Nothing can be approved until the sender's details are filled in. The contact's first name and address are added by hand.
- An opt-out beats an earlier approval.
- Every email says it is a sales email, gives a postal address and offers a way out, which [US law asks for](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business).
- The drafts were written with Claude from the job pages. No script here writes them.

## Files
- `review.py` - fills in the sender, records approve / reject, keeps the opt-out list
- `data/drafts.csv` - the emails
- `find_jobs.py` - raw jobs in, `data/us_companies.csv` out
- `score_leads.py` - ranks the "contact" companies, writes `data/ranked_leads.csv` with the reason for every point
- `sample/` - made-up data in the same format
- `app.py` - the dashboard; it opens in demo mode when there is no real data
- `company_types.csv` - companies reviewed by hand as IT services, government or unclear
- `link_checks.csv` - job pages opened to see if they are still live, plus decisions made by reading the full page
- `data/indian_firms.csv` - Indian data firms to pitch: 50 from Clutch, 3 from job searches
- `tests/` - run with `python -m pytest tests`

## Known limits
- Job data comes from Hirebase through Firecrawl. The job text is a shortened version of the real post.
- 10 of the 22 job pages are unconfirmed because they are LinkedIn links (LinkedIn bans automated access).
- Built and tested on one week of job posts.
- The scoring weights are judgement. No reply data has tested them yet.
- Company size is a range from the data source, not confirmed.
- Not in this repo: `data/`, `company_types.csv` and `link_checks.csv`, because they name real companies or hold third-party data.
