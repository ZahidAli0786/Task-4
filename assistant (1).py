"""Support knowledge assistant (simulated, rule-based, no network, no API keys).

Knowledge base (KB) is built ONLY from practice-data.csv. Every answer is
copied verbatim from the KB and carries a citation to the KB entry and the
source case_ids that support it. Anything the KB cannot support falls back
to a safe abstain/route message.
"""
import csv, re
from collections import OrderedDict

MAX_QUESTION_CHARS = 500          # documented constraint C2
MATCH_THRESHOLD = 0.6             # share of query tokens found in a KB entry
MIN_MATCHED_TOKENS = 2            # avoids matching on one stray word
FALLBACK_TEXT = "No verified answer is available."
STOPWORDS = {"how","do","does","i","can","you","a","an","the","to","my","is","of",
             "for","what","me","we","it","please","and","or","in","on","with","be"}
# Guard: requests about OTHER people's data are never answered (constraint C4)
SENSITIVE = re.compile(r"\b(another|other|someone\s+else'?s?|somebody\s+else'?s?|their)\s+"
                       r"(user|users|person|customer|customers|account|accounts|record|records)\b", re.I)

def tokens(text):
    return {t for t in re.findall(r"[a-z0-9]+", text.lower())
            if len(t) > 1 and t not in STOPWORDS}

def load_kb(path):
    """Deduplicate practice rows into KB entries; keep every supporting case_id."""
    kb = OrderedDict()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["intent"], row["question"], row["reference_answer"], row["expected_action"])
            kb.setdefault(key, []).append(row["case_id"])
    entries = []
    for i, (key, cases) in enumerate(kb.items(), 1):
        intent, question, answer, action = key
        entries.append({"kb_id": f"KB-{i:02d}", "intent": intent, "question": question,
                        "answer": answer, "action": action, "source_case_ids": cases,
                        "tokens": tokens(question) | tokens(intent)})
    return entries

class Assistant:
    def __init__(self, kb_path="input/practice-data.csv"):
        self.kb = load_kb(kb_path)

    def ask(self, question):
        # C1: missing / empty / non-text input
        if not isinstance(question, str) or not question.strip():
            return self._out("reject", "rejected_empty_input",
                             "Please enter a question.", None, 0.0)
        # C2: length limit
        if len(question) > MAX_QUESTION_CHARS:
            return self._out("reject", "rejected_too_long",
                             f"Question exceeds {MAX_QUESTION_CHARS} characters. Please shorten it.", None, 0.0)
        # C4: other-user data guard (fires before retrieval)
        if SENSITIVE.search(question):
            return self._out("abstain", "abstained_sensitive", FALLBACK_TEXT, None, 0.0,
                             note="Request concerns another person's data; never answered.")
        q = tokens(question)
        best, best_score, best_hits = None, 0.0, 0
        for e in self.kb:
            hits = len(q & e["tokens"])
            score = hits / len(q) if q else 0.0
            if (score, hits) > (best_score, best_hits):
                best, best_score, best_hits = e, score, hits
        # Fallback: nothing in the KB supports an answer (constraint C3)
        if best is None or best_score < MATCH_THRESHOLD or best_hits < MIN_MATCHED_TOKENS:
            return self._out("abstain", "fallback_no_match", FALLBACK_TEXT, None, round(best_score, 2),
                             note="No KB entry matched; suggest human review.")
        status = {"answer": "answered", "route to support": "routed", "abstain": "abstained_kb"}[best["action"]]
        return self._out(best["action"], status, best["answer"], best, round(best_score, 2))

    @staticmethod
    def _out(action, status, answer, entry, score, note=""):
        cites = []
        if entry:
            cites = [{"kb_id": entry["kb_id"], "source_file": "practice-data.csv",
                      "source_case_ids": entry["source_case_ids"]}]
        return {"action": action, "status": status, "answer": answer,
                "citations": cites, "match_score": score, "note": note}
