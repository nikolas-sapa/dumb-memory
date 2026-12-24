"""Judge with adversarial validation (Penfield protocol)."""
from __future__ import annotations
import json, os, random, re

JUDGE_SYSTEM = """You are a strict grader for memory-QA systems. You are given a question,
a reference answer, and a candidate answer. Mark the candidate CORRECT only if it states
the same specific facts as the reference (names, numbers, dates, choices must match).
Partial answers, vague answers, or answers that are topically related but factually wrong
are INCORRECT. Reply with exactly one token: C or I."""

def judge_answer(llm, question: str, gold: str, candidate: str):
    user = (f"Question: {question}\nReference answer: {gold}\n"
            f"Candidate answer: {candidate}\nIs the candidate CORRECT (C) or INCORRECT (I)?")
    r = llm.chat(JUDGE_SYSTEM, user, max_tokens=4)
    verdict = "C" if re.search(r"\bC\b", r.text.strip()[:8]) else "I"
    return verdict, r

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
