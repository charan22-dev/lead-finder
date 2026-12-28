"""Rank the companies marked "contact", best first. Every point has a reason a person can read.

Run:  python score_leads.py      (after find_jobs.py)
Out:  data/ranked_leads.csv
"""
import csv, os, sys

# The weights are our judgement, not measured results. Change them once real replies come in.
RULES = [
    (30, "uses outside help",        lambda r: r["outside_help"] == "yes"),
    (20, "job page checked and live", lambda r: r["job_page"] == "open"),
    (15, "building something new",   lambda r: r["building_new"] == "yes"),
    (15, "posted in last 7 days",    lambda r: int(r["days_old"]) <= 7),
    (10, "tool named in job title",  lambda r: any(p.split()[-1].lower() in r["job_title"].lower()
                                                   for p in r["platforms"].split(", ") if p)),
    (5,  "more than one data job",   lambda r: int(r["open_jobs_found"]) > 1),
    (5,  "under 1,000 staff",        lambda r: int(r["employees"].split("-")[1]) <= 1000),
]


def score(row):
    hits = [(points, why) for points, why, test in RULES if test(row)]
    return sum(p for p, _ in hits), "; ".join(f"{why} +{p}" for p, why in hits)


def rank(rows):
    out = []
    for r in rows:
        if r["decision"] != "contact":
            continue
        total, why = score(r)
        ready = "yes" if r["job_page"] == "open" else "no - open the job page first"
        out.append({"score": total, "ready": ready, "company": r["company"], "website": r["website"],
                    "job_title": r["job_title"], "platforms": r["platforms"], "posted_on": r["posted_on"],
                    "why_this_score": why, "note": r["note"], "proof_quote": r["proof_quote"],
                    "proof_link": r["proof_link"], "industry": r["industry"], "employees": r["employees"],
                    "state": r["state"]})
    return sorted(out, key=lambda r: (-r["score"], r["company"].lower()))


def main():
    if "--sample" in sys.argv:      # made-up companies, so anyone can try it
        os.chdir("sample")
    rows = rank(list(csv.DictReader(open("data/us_companies.csv", encoding="utf-8-sig"))))
    with open("data/ranked_leads.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} leads ranked, {sum(r['ready'] == 'yes' for r in rows)} ready")


if __name__ == "__main__":
    main()
