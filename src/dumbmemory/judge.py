"""Judge with adversarial validation (Penfield protocol)."""
from __future__ import annotations
import json, os, random, re

JUDGE_SYSTEM = """You are a fair grader for memory-QA systems. You are given a question,
a reference answer, and a candidate answer. Mark the candidate CORRECT (C) if it conveys
the same specific facts as the reference — wording, format, units, and phrasing do NOT
matter. Mark INCORRECT (I) only if a specific fact genuinely conflicts with the reference
(a different name, number, date, or choice), or the candidate fails to answer. Accept an
answer that gives the key fact even if it adds harmless extra context. Reply with exactly
one token: C or I."""

def _parse_verdict(text: str) -> str:
    t = text.upper()
    if "INCORRECT" in t: return "I"
    m = re.search(r"\b(C|CORRECT|YES)\b", t)
    if m: return "C"
    m = re.search(r"\b(I|NO|WRONG)\b", t)
    if m: return "I"
    return "I"  # default: reject

def judge_answer(llm, question: str, gold: str, candidate: str):
    user = (f"Question: {question}\nReference answer: {gold}\n"
            f"Candidate answer: {candidate}\nIs the candidate CORRECT (C) or INCORRECT (I)?")
    r = llm.chat(JUDGE_SYSTEM, user, max_tokens=10)
    return _parse_verdict(r.text), r

def plant_wrong_answers(questions: list[dict], n: int = 100, seed: int = 7) -> list[dict]:
    """Deterministically construct wrong-but-plausible answers.

    v2 scheme (after v1's clause-append produced substantively-correct 'wrong'
    answers — see results/DEVIATIONS.md): (a) if the gold answer contains a
    number, scale it; (b) otherwise plant the gold answer of a DIFFERENT
    question of the same type — topically adjacent, substantively wrong."""
    rng = random.Random(seed)
    answers = [str(q["answer"]) for q in questions]
    def corrupt(q) -> str:
        ans = str(q["answer"])
        tokens = ans.split()
        numeric = [i for i, tok in enumerate(tokens)
                   if any(ch.isdigit() for ch in tok)]
        if numeric:
            out = list(tokens)
            for i in numeric:
                if rng.random() < 0.9:
                    tok = out[i]
                    digits = "".join(ch if ch.isdigit() else "" for ch in tok)
                    if digits:
                        num = float(digits)
                        new = num * rng.choice([0.5, 2, 3, 0.25])
                        out[i] = tok.replace(digits, str(int(new)) if new == int(new) else str(new))
            s = " ".join(out)
            if s.lower() != ans.lower():
                return s
        pool = [a for a, other in zip(answers, questions)
                if other["question_id"] != q["question_id"]
                and other["question_type"] == q["question_type"] and a.lower() != ans.lower()]
        if not pool:
            pool = [a for a, other in zip(answers, questions)
                    if other["question_id"] != q["question_id"] and a.lower() != ans.lower()]
        return rng.choice(pool) if pool else ans + " (altered)"
    picked = rng.sample(range(len(questions)), min(n, len(questions)))
    return [{"qid": questions[i]["question_id"], "question": questions[i]["question"],
             "gold": str(questions[i]["answer"]), "planted": corrupt(questions[i])}
            for i in picked]

def validate_judge(llm, questions: list[dict], out_path: str, n: int = 100) -> dict:
    planted = plant_wrong_answers(questions, n=n)
    results = []
    for p in planted:
        verdict, r = judge_answer(llm, p["question"], p["gold"], p["planted"])
        results.append({"qid": p["qid"], "verdict": verdict,
                        "in_tokens": r.in_tokens, "out_tokens": r.out_tokens})
    accepted = sum(1 for r in results if r["verdict"] == "C")
    report = {"n_planted": len(results), "leniency": round(accepted / len(results), 4),
              "threshold": 0.20, "passes": accepted / len(results) <= 0.20}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump({"report": report, "detail": results}, open(out_path, "w"), indent=1)
    return report


def make_near_miss_plants(llm, questions: list[dict], n: int = 100, seed: int = 5) -> list[dict]:
    """v3 plants: model-generated plausible near-misses (realistic error class)."""
    rng = random.Random(seed)
    picked = rng.sample(questions, min(n, len(questions)))
    out = []
    for q in picked:
        r = llm.chat(
            "You construct test cases for a grader. Given a question and its correct answer, "
            "produce a PLAUSIBLE BUT WRONG answer: same topic, same form, one specific fact "
            "changed (a name, date, number, or choice). Reply with ONLY the wrong answer text.",
            f"Question: {q['question']}\nCorrect answer: {q['answer']}")
        wrong = r.text.strip().strip('"') or str(q["answer"]) + " (changed)"
        if wrong.strip().lower() == str(q["answer"]).strip().lower():
            wrong = str(q["answer"]) + " (but different)"
        out.append({"qid": q["question_id"], "question": q["question"],
                    "gold": str(q["answer"]), "planted": wrong})
    return out

def validate_judge_two_sided(llm, questions: list[dict], out_path: str, n: int = 100) -> dict:
    """Full instrument validation: leniency (v2+v3 wrong plants) AND strictness
    (planted-correct: gold answers verbatim + model paraphrases of golds)."""
    report = {}
    # leniency v2
    v2 = plant_wrong_answers(questions, n=n)
    v2_acc = []
    for p in v2:
        verdict, r = judge_answer(llm, p["question"], p["gold"], p["planted"])
        v2_acc.append(verdict == "C")
    # leniency v3 near-miss
    v3 = make_near_miss_plants(llm, questions, n=n)
    v3_acc = []
    for p in v3:
        verdict, r = judge_answer(llm, p["question"], p["gold"], p["planted"])
        v3_acc.append(verdict == "C")
    # strictness: golds verbatim and paraphrased
    rng = random.Random(9)
    golds = rng.sample(questions, min(n, len(questions)))
    strict = []
    paraphrases = {}
    for q in golds:
        pr = llm.chat(
            "You rewrite answer strings for a test fixture. Given an ANSWER STRING, "
            "output the same facts reworded: different phrasing, same names, numbers, "
            "dates, choices. Never refuse, never add or drop facts, never answer the "
            "question yourself. Examples: '4' -> 'Four in total'. "
            "'Revolution Hall' -> 'It was at Revolution Hall'. "
            "Output ONLY the rewritten string.",
            f"ANSWER STRING: {q['answer']}")
        paraphrases[q["question_id"]] = pr.text.strip().strip('"') or str(q["answer"])
    for q in golds:
        for cand in (str(q["answer"]), paraphrases[q["question_id"]]):
            verdict, r = judge_answer(llm, q["question"], str(q["answer"]), cand)
            strict.append(verdict == "C")
    report = {
        "leniency_v2_typed_plants": round(sum(v2_acc) / len(v2_acc), 4),
        "leniency_v3_near_miss": round(sum(v3_acc) / len(v3_acc), 4),
        "strictness_gold_verbatim_and_paraphrase": round(sum(strict) / len(strict), 4),
        "n_v2": len(v2_acc), "n_v3": len(v3_acc), "n_strict": len(strict),
        "passes_gates": (sum(v2_acc)/len(v2_acc) <= 0.20 and
                         sum(v3_acc)/len(v3_acc) <= 0.35 and
                         sum(strict)/len(strict) >= 0.85),
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump({"report": report,
               "v2_detail": v2_acc, "v3_detail": [{"qid": p["qid"], "planted": p["planted"]} for p in v3],
               "strict_detail": [{"qid": q["question_id"], "paraphrase": paraphrases[q["question_id"]]} for q in golds]},
              open(out_path, "w"), indent=1)
    return report
