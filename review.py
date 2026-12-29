"""Emails: fill in the sender, record approve / reject, and never write to someone who opted out.

Nothing here sends email. It only keeps the record and lists what a person approved.
"""
import csv, os, re
from datetime import datetime

SENDER_FIELDS = {"your_name": "Your name", "your_firm": "Your firm",
                 "similar_project": "One real project like this (a full sentence)", "postal_address": "Postal address"}
# US law (CAN-SPAM) covers business email too: say it is a sales email, give a real address, offer a way out
FOOTER = "\n\n[your name]\n[your firm]\n[postal address]\n\nThis is a sales email. Reply \"no\" and I won't write again."
REVIEW_COLUMNS = ["website", "company", "answer", "subject", "body", "when"]
OPT_OUT_COLUMNS = ["website", "company", "reason", "when"]


def _read(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _write(path, columns, rows):
    temp = f"{path}.tmp"            # write a new file, then swap, so a crash can't leave half a list
    with open(temp, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, columns); w.writeheader(); w.writerows(rows)
    os.replace(temp, path)


def _site(text):
    return re.sub(r"^(https?://)?(www\.)?", "", text.strip().lower()).split("/")[0]


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def fill(text, sender):
    for key in SENDER_FIELDS:
        value = (sender.get(key) or "").strip().rstrip("." if key == "similar_project" else "")
        if value:
            text = text.replace(f"[{key.replace('_', ' ')}]", value)
    return text


def missing(text):
    return [f"[{k.replace('_', ' ')}]" for k in SENDER_FIELDS if f"[{k.replace('_', ' ')}]" in text]


def load_sender(folder):
    rows = _read(os.path.join(folder, "sender.csv"))
    return rows[0] if rows else {}


def save_sender(folder, sender):
    _write(os.path.join(folder, "sender.csv"), list(SENDER_FIELDS), [{k: sender.get(k, "") for k in SENDER_FIELDS}])


def reviews(folder):
    return {r["website"]: r for r in _read(os.path.join(folder, "reviews.csv"))}


def save_review(folder, website, company, answer, subject, body):
    rows = reviews(folder)
    rows[_site(website)] = {"website": _site(website), "company": company, "answer": answer,
                            "subject": subject, "body": body, "when": _now()}
    _write(os.path.join(folder, "reviews.csv"), REVIEW_COLUMNS, rows.values())


def opt_outs(folder):
    return _read(os.path.join(folder, "opt_outs.csv"))


def is_blocked(folder, website):
    return _site(website) in {r["website"] for r in opt_outs(folder)}


def add_opt_out(folder, website, company, reason):
    if _site(website) and not is_blocked(folder, website):
        row = {"website": _site(website), "company": company, "reason": reason, "when": _now()}
        _write(os.path.join(folder, "opt_outs.csv"), OPT_OUT_COLUMNS, opt_outs(folder) + [row])


def ready_to_send(folder, leads):
    """Approved by a person, still a ready lead, not opted out, and no blanks left."""
    ready = {_site(r["website"]) for r in leads if r["ready"] == "yes"}
    return [r for r in reviews(folder).values()
            if r["answer"] == "approved" and r["website"] in ready and not is_blocked(folder, r["website"])
            and not missing(r["subject"] + r["body"])]
