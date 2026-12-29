"""Turn the raw job feed into one row per US company, with proof and a decision.

Run:  python find_jobs.py
In:   data/raw/hirebase_*.json  (job postings), company_types.csv (hand-reviewed),
      link_checks.csv (is the job page still open?)
Out:  data/us_companies.csv     (one row per company, contact / check / don't contact)
"""
import csv, glob, html, json, os, re, sys
from datetime import date, datetime
from urllib.parse import urlparse

MAX_AGE_DAYS = 21
RUN_DATE = date(2026, 12, 28)   # the day the raw file was pulled

PLATFORMS = {
    # a "snowflake schema" is a way to design tables, not the product
    "Snowflake": r"\bsnowflake\b(?!\s+(schema|dimension|model))",
    "Databricks": r"\bdatabricks\b",
    # "data fabric" is a general phrase, so only count Microsoft's product
    "Microsoft Fabric": r"\b(microsoft|ms|azure)\s+fabric\b|\bonelake\b|\bfabric\s+(lakehouse|notebooks?|warehouse|pipelines?|data factory)\b",
}
DATA_ROLE = r"data.*(engineer|architect)|analytics engineer|(engineer|developer).*\bdata\b|\b(engineer|architect).*(data|snowflake|databricks)"
WEAK_ROLE = r"\bintern\b|security|sales|research engineer"
# words that mean the tool is only one option or a nice-to-have
OPTIONAL = r"\bor\b|similar|comparable|equivalent|preferred|a plus|nice to have|such as|e\.g\.|familiarity|exposure|and/or"
# words that mean new work, not just keeping the lights on
NEW_WORK = r"migrat|moderni[sz]|next[- ]generation|build[- ]out|from scratch|greenfield|\bbuilding (a|our|the) (new|next|modern)"
US_ONLY = r"U\.?S\.? citizen|security clearance|public trust|active clearance"
# the employer asks sellers to stay away
NO_SELLERS = r"do not contact[^.]{0,120}(solicit|services)|not (seeking|accepting) (agency|vendor|agencies|vendors)"


def text_of(job):
    """Title, description and requirements as plain text, one statement per line."""
    parts = [job.get("job_title_raw"), job.get("description"), job.get("requirements_summary")]
    raw = "\n".join(p for p in parts if p)
    raw = re.sub(r"</?(li|p|h\d|ul|br|div)[^>]*>", "\n", raw)          # each bullet is its own statement
    raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    raw = re.sub(r"(?<=[a-z)])\.\s+(?=[A-Z])", ".\n", raw)
    return "\n".join(re.sub(r"\s+", " ", line).strip() for line in raw.split("\n") if line.strip())


def domain_of(link):
    link = (link or "").lower()
    host = urlparse(link if "//" in link else "//" + link).netloc
    return host.removeprefix("www.")


def find_proof(text):
    """Return (platforms, strength, quote).

    strong = at least one statement names the platform as something the job really uses
    weak   = it only appears as an option ("Snowflake or similar", "Databricks preferred")
    """
    found, strong, quote = [], [], {}
    for line in text.split("\n"):
        for name, pattern in PLATFORMS.items():
            m = re.search(pattern, line, re.I)
            if not m:
                continue
            is_strong = not re.search(OPTIONAL, line, re.I)
            if name not in found:
                found.append(name)
            if is_strong and name not in strong:
                strong.append(name)
            if name not in quote or (is_strong and not quote[name][0]):
                quote[name] = (is_strong, line[max(0, m.start() - 90): m.end() + 60].strip())
    if not found:
        return [], "", ""
    names = strong or found
    return names, "strong" if strong else "weak", quote[names[0]][1]


def decide(kind, why, platforms, strength, title, text, age):
    if kind == "it_services":
        return "don't contact", f"{why}: sells the same service as our client"
    if kind == "government" or re.search(US_ONLY, text, re.I):
        return "don't contact", "Needs US citizens or clearance, so an Indian firm can't do it"
    if re.search(NO_SELLERS, text, re.I):
        return "don't contact", "Job page asks agencies not to contact them"
    if age > MAX_AGE_DAYS:
        return "don't contact", f"Job is {age} days old"
    if not platforms:
        # our copy of the job text is shortened, so a missing name is not proof the tool isn't used
        return "check", "Our short copy of the job doesn't name the tool; open the full post"
    if re.search(WEAK_ROLE, title, re.I) or not re.search(DATA_ROLE, title, re.I):
        return "check", "Names the platform, but it isn't clearly a data engineering job"
    if strength == "weak":
        return "check", "The tool is only listed as an option, so the need may be weak"
    if kind == "check":
        return "check", why
    return "contact", f"Hiring now for {' and '.join(platforms)}"


def build(jobs, types, today=RUN_DATE, checks=None):
    checks = checks or {}
    best = {}
    rank = {"contact": 0, "check": 1, "don't contact": 2}
    for job in jobs:
        domain, text = domain_of(job["company_link"]), text_of(job)
        kind, why = types.get(domain, ("end_buyer", ""))
        posted = datetime.fromisoformat(job["date_posted"][:10]).date()
        (platforms, strength, quote), title = find_proof(text), job["job_title_raw"].strip()
        decision, reason = decide(kind, why, platforms, strength, title, text, (today - posted).days)
        size, place = job["company_data"]["size_range"], (job.get("locations") or [{}])[0]
        link = job["application_link"]
        check = checks.get(domain, {})
        if check.get("hand_decision"):      # a person read the full page, so that wins
            decision, reason = check["hand_decision"], check["hand_reason"]
        if check.get("status") == "closed":
            decision, reason = "don't contact", "Job page is gone"
        row = {
            "decision": decision, "reason": reason, "company": job["company_name"].strip(), "website": domain,
            "job_title": title, "platforms": ", ".join(platforms), "posted_on": posted.isoformat(),
            "days_old": (today - posted).days, "state": place.get("region") or "Remote / US",
            "employees": f"{size['min']}-{size['max']}",
            "industry": ", ".join(job["company_data"].get("industries") or []),
            "proof_link": link, "link_type": "LinkedIn" if "linkedin.com" in link else "Company careers page",
            "job_page": check.get("status", "not checked"), "outside_help": check.get("outside_help", "no"), "note": check.get("note", ""), "building_new": "yes" if re.search(NEW_WORK, text, re.I) else "no", "proof": strength, "proof_quote": quote, "open_jobs_found": 1,
        }
        old = best.get(domain)
        if old:
            row["open_jobs_found"] = old["open_jobs_found"] + 1
            # keep the posting with the better decision; on a tie, the employer's own page
            key = lambda r: (rank[r["decision"]], r["link_type"] == "LinkedIn", r["days_old"])
            if key(old) <= key(row):
                old["open_jobs_found"] = row["open_jobs_found"]
                continue
        best[domain] = row
    return sorted(best.values(), key=lambda r: (rank[r["decision"]], r["days_old"], r["company"].lower()))


def main():
    if "--sample" in sys.argv:      # made-up companies, so anyone can try it
        os.chdir("sample")
    jobs = []
    for path in sorted(glob.glob("data/raw/hirebase_*.json")):
        jobs += json.load(open(path))["data"]["alexandria"][0]["data"]["jobs"]
    types = {r["domain"]: (r["type"], r["why"]) for r in csv.DictReader(open("company_types.csv"))}
    checks = {r["domain"]: r for r in csv.DictReader(open("link_checks.csv"))}
    rows = build(jobs, types, checks=checks)
    with open("data/us_companies.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    counts = {d: sum(r["decision"] == d for r in rows) for d in ("contact", "check", "don't contact")}
    print(f"{len(jobs)} jobs -> {len(rows)} companies", counts)


if __name__ == "__main__":
    main()
