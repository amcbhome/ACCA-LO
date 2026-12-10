"""ACCA learning outcome search.

Run with:  streamlit run app.py
Expects ACCA_Accounting_Refresher.md in the same folder as this file.
"""
import re
from pathlib import Path

import streamlit as st

DATA_FILE = Path(__file__).parent / "ACCA_Accounting_Refresher.md"


def parse_refresher(text: str) -> list[dict]:
    """Turn the refresher Markdown into one entry per learning outcome."""
    entries: list[dict] = []
    part = subject = section = outcome = None
    body: list[str] = []
    skip = False  # True inside "Syllabus changes to note" blocks

    def close_outcome():
        if outcome and subject and not skip:
            entries.append({
                "part": part,
                "subject": subject,
                "section": section or "",
                "outcome": outcome,
                "body": "\n".join(body).strip(),
            })

    for line in text.splitlines():
        m = re.match(r"^(#{1,4}) (.*)$", line)
        if not m:
            body.append(line)
            continue

        level, title = len(m.group(1)), m.group(2).strip()
        close_outcome()
        body = []
        outcome = None

        if level == 1:
            # Top title or "1. Applied Knowledge" / "2. Applied Skills"
            if re.match(r"^\d\. ", title) or title in ("Applied Knowledge", "Applied Skills"):
                part = re.sub(r"^\d\.\s*", "", title)
            skip = False
            subject = None
            section = None
        elif level == 2:
            if title == "Syllabus changes to note":
                skip = True
            else:
                skip = False
                subject = title
                section = None
        elif level == 3:
            if title.startswith("Section"):
                section = title
            else:
                outcome = title  # outcome listed at this level
        elif level == 4:
            outcome = title

    close_outcome()
    return entries


@st.cache_data
def load_entries() -> list[dict]:
    return parse_refresher(DATA_FILE.read_text(encoding="utf-8"))


def matches(entry: dict, terms: list[str]) -> int:
    """Return a score if every term appears in the entry, otherwise 0."""
    haystack = " ".join(
        [entry["part"], entry["subject"], entry["section"], entry["outcome"], entry["body"]]
    ).lower()
    if not all(term in haystack for term in terms):
        return 0
    # Bonus for matches in the outcome title itself
    title = entry["outcome"].lower()
    return sum(haystack.count(t) for t in terms) + 5 * sum(t in title for t in terms)


def main():
    st.set_page_config(page_title="ACCA learning outcome search", layout="wide")
    st.title("ACCA learning outcome search")

    if not DATA_FILE.exists():
        st.error(f"Could not find {DATA_FILE.name} next to app.py.")
        st.stop()

    entries = load_entries()

    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_input("Search (for example: variance analysis)", "")
    with col2:
        parts = ["All"] + sorted({e["part"] for e in entries})
        part_choice = st.selectbox("Level", parts)

    terms = [t for t in query.lower().split() if t]
    if not terms:
        st.info("Type a topic above to search the learning outcomes.")
        st.caption(f"{len(entries)} learning outcomes loaded.")
        return

    scored = []
    for e in entries:
        if part_choice != "All" and e["part"] != part_choice:
            continue
        score = matches(e, terms)
        if score:
            scored.append((score, e))
    scored.sort(key=lambda pair: pair[0], reverse=True)

    st.write(f"**{len(scored)}** matching learning outcome(s)")
    for _, e in scored:
        label = f"{e['subject']} › {e['section'] + ' › ' if e['section'] else ''}{e['outcome']}"
        with st.expander(label):
            st.caption(f"{e['part']} · {e['subject']}")
            st.markdown(e["body"])


if __name__ == "__main__":
    main()
