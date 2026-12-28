# Lead Finder

Finds US companies that are hiring for Snowflake, Databricks or Microsoft Fabric right now, shows the proof, and says who **not** to contact. Built for Indian data firms that sell to the US.

## Try it
```
python find_jobs.py --sample
python score_leads.py --sample
python -m pytest tests
```
Tested on Python 3.13. For the dashboard: `pip install -r requirements.txt`, then `streamlit run app.py` (on a Mac, double-click `start.command`). For the tests: `pip install pytest`. The sample companies are made up. The real lead lists are kept out of this repo.

## Result so far (28 Dec 2026)
| US companies hiring | |
|---|---|
| Job posts pulled (posted 21-28 Dec) | 76 |
| Companies after removing repeats | 70 |
| Contact | 24 (13 with a live job page, ready to use) |
| Check by hand first | 11 |
| Don't contact | 35 |

| Indian firms to pitch | |
|---|---|
| On the list | 53 |
| Fresh reason, ready to message | 2 |
| Has a reason, needs a check | 4 |

## How it decides
1. **Don't contact:** IT services firms (they compete with our client), jobs needing US citizens or clearance, dead job pages, and jobs with no line showing the tool in use.
2. **Check:** the tool is only an option ("Snowflake or similar"), or the job isn't clearly data engineering.
3. **Contact:** a line in the job post shows the tool in real use. That line and its link are saved.

## Files
- `find_jobs.py` - raw jobs in, `data/us_companies.csv` out
- `score_leads.py` - ranks the "contact" companies, writes `data/ranked_leads.csv` with the reason for every point
- `sample/` - made-up data in the same format
- `app.py` - the dashboard; it opens in demo mode when there is no real data
- `company_types.csv` - companies reviewed by hand as IT services, government or unclear
- `link_checks.csv` - job pages opened to see if they are still live
- `data/indian_firms.csv` - Indian data firms to pitch: 50 from Clutch, 3 from job searches
- `tests/` - run with `python -m pytest tests`

## Known limits
- Job data comes from Hirebase through Firecrawl. The job text is a shortened version of the real post.
- 11 of the 24 job pages are unconfirmed: 10 are LinkedIn links (LinkedIn bans automated access) and 1 did not load.
- The scoring weights are judgement. No reply data has tested them yet.
- Company size is a range from the data source, not confirmed.
- Not in this repo: `data/`, `company_types.csv` and `link_checks.csv`, because they name real companies or hold third-party data.
