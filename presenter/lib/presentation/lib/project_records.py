"""A project's decisions and open questions as records, for the review bundle."""
import re

import yaml


def split_decisions(text):
    """docs/DECISIONS.md into one record per dated entry, fields kept as written. A project whose
    entries are not separated by `---` lines and whose heading takes a full stop after the date
    is read by `read_decisions` from DECISIONS.yaml instead."""
    out = []
    for block in re.split(r"\n---\n", text):
        m = re.search(r"^##\s+(\d{4}-\d{2}-\d{2})\s+[-—]+\s*(.+)$", block, re.M)
        if not m:
            continue
        rec = {"date": m.group(1), "title": m.group(2).strip(), "fields": {}}
        for fm in re.finditer(r"\*\*([A-Za-z ]+?)\.\*\*\s*(.*?)(?=\n\*\*[A-Za-z ]+?\.\*\*|\Z)",
                              block, re.S):
            rec["fields"][fm.group(1).strip().lower()] = " ".join(fm.group(2).split())
        out.append(rec)
    return out


def split_questions(text):
    out = []
    for m in re.finditer(r"^###\s+(Q\d+)\.\s*(.+?)$(.*?)(?=^###\s+Q|\Z)", text, re.M | re.S):
        out.append({"id": m.group(1), "title": m.group(2).strip(),
                    "body": " ".join(m.group(3).split())})
    return out


def read_decisions(docs):
    """The project's decisions as records: from DECISIONS.yaml where it keeps one, the source its
    Markdown is rendered from, otherwise from that Markdown."""
    path = docs / "DECISIONS.yaml"
    if not path.is_file():
        return split_decisions((docs / "DECISIONS.md").read_text())
    return [{"date": str(d.get("date")), "title": str(d.get("title") or "").strip(),
             "fields": {str(p.get("label")).strip().lower(): " ".join(str(p.get("text") or "").split())
                        for p in d.get("parts") or []}}
            for d in (yaml.safe_load(path.read_text()) or {}).get("decisions") or []]


def read_questions(docs):
    """The project's open questions as records: from QUESTIONS.yaml where it keeps one, otherwise
    from QUESTIONS.md. The body is what the Markdown shows for the question."""
    path = docs / "QUESTIONS.yaml"
    if not path.is_file():
        return split_questions((docs / "QUESTIONS.md").read_text())
    return [{"id": str(q.get("id")), "title": str(q.get("short") or q.get("question") or "").strip(),
             "body": " ".join(str(q.get("_body") or q.get("question") or "").split())}
            for q in (yaml.safe_load(path.read_text()) or {}).get("questions") or []
            if str(q.get("state") or "").lower() != "decided"]
