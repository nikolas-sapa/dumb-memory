"""Offline harness tests — no network, mock provider, synthetic data."""
import json, os, shutil, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.dumbmemory import arms as am, judge as jd, markdownize as mz, split as sp, stats as st
from src.dumbmemory.llm import Mock, Ledger

def synth_q(qid, n_sessions=6, secret="the password is hunter2"):
    sessions = []
    for i in range(n_sessions):
        turns = [{"role": "user", "content": f"session {i} chatter about weather and groceries"},
                 {"role": "assistant", "content": f"noted, session {i}"}]
        if i == 3:
            turns.append({"role": "user", "content": f"Remember this: {secret}"})
            turns.append({"role": "assistant", "content": "Got it, stored."})
        sessions.append(turns)
    return {"question_id": qid, "question": "What is the password?", "answer": "hunter2",
            "question_type": "single-session-user",
            "haystack_sessions": sessions,
            "haystack_dates": [f"2025-01-{i+1:02d}" for i in range(n_sessions)]}

class TestSplit(unittest.TestCase):
    def test_deterministic_and_disjoint(self):
        qids = [f"q{i:03d}" for i in range(500)]
        s1, s2 = sp.split_qids(qids), sp.split_qids(qids)
        self.assertEqual(s1, s2)
        allsets = set(s1["dev"]) | set(s1["final"]) | set(s1["unused"])
        self.assertEqual(len(allsets), 500)
        self.assertEqual(len(s1["dev"]), 100)
        self.assertEqual(len(s1["final"]), 200)
        self.assertEqual(len(sp.fullctx_subsample(s1["final"])), 50)

class TestMarkdownize(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
    def tearDown(self):
        shutil.rmtree(self.dir)
    def test_store_roundtrip(self):
        q = synth_q("abc")
        mz.build_store(q, self.dir)
        turns = am._load_turns(self.dir)
        self.assertEqual(len(turns), 6 * 2 + 2)
        self.assertTrue(any("hunter2" in t["content"] for t in turns))

class TestArms(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.ingest = []
        mz.build_store(synth_q("abc"), self.dir)
    def tearDown(self):
        shutil.rmtree(self.dir)
    def test_budget_respected(self):
        for arm in ("lastk", "grep", "fts5"):
            ctx, s = getattr(am, f"arm_{arm}")(self.dir, "What is the password?")
            self.assertLessEqual(s["retrieved_tokens"], am.BUDGET_TOKENS)
    def test_grep_finds_secret(self):
        ctx, s = am.arm_grep(self.dir, "What is the password?")
        self.assertIn("hunter2", ctx)
    def test_fts5_finds_secret(self):
        ctx, s = am.arm_fts5(self.dir, "What is the password?")
        self.assertIn("hunter2", ctx)
    def test_vec_finds_secret_with_fake_embedder(self):
        def fake_embed(texts):
            return [[1.0 if "password" in t or "password" in str(texts) else 0.0][:8] for t in texts]
        import numpy as np
        orig = am._ollama_embed
        am._ollama_embed = fake_embed
        try:
            cache = os.path.join(self.dir, "..", "vcc")
            ctx, s = am.arm_vec(self.dir, "What is the password?", cache, self.ingest)
            self.assertIn("hunter2", ctx)
            self.assertTrue(self.ingest)  # ingest tokens recorded
        finally:
            am._ollama_embed = orig
    def test_fullctx_contains_all(self):
        ctx, s = am.arm_fullctx(self.dir, "What is the password?")
        self.assertIn("hunter2", ctx)

class TestJudgeMock(unittest.TestCase):
    def test_planted_answers_are_wrong(self):
        qs = [synth_q(f"q{i}") for i in range(30)]
        planted = jd.plant_wrong_answers(qs, n=20)
        self.assertEqual(len(planted), 20)
        self.assertTrue(all(p["planted"].lower() != p["gold"].lower() for p in planted))

class TestMockPipeline(unittest.TestCase):
    def test_mock_answerer_retrieval_sensitive(self):
        dir = tempfile.mkdtemp(); mz.build_store(synth_q("abc"), dir)
        ctx, _ = am.arm_grep(dir, "What is the password?")
        m = Mock()
        r = m.chat("s", f"Context:\n{ctx}\n\nQuestion: What is the password?\nGOLD: hunter2")
        self.assertEqual(r.text, "hunter2")
        ctx2, _ = am.arm_lastk(dir, "What is the password?")  # secret is in session 3 of 6
        if "hunter2" not in ctx2:
            r2 = m.chat("s", f"Context:\n{ctx2}\n\nQuestion: What is the password?\nGOLD: hunter2")
            self.assertEqual(r2.text, "NOT ENOUGH INFORMATION")
        shutil.rmtree(dir)

class TestStats(unittest.TestCase):
    def test_sign_test_extremes(self):
        self.assertEqual(st.sign_test([(True, False)] * 20)["p_value"] < 0.001, True)
        self.assertEqual(st.sign_test([(True, True)] * 10)["n_nonzero"], 0)
    def test_bootstrap_delta(self):
        pairs = {i: (True, False) for i in range(50)}
        r = st.analyze(pairs)
        self.assertEqual(r["observed_delta"], 1.0)
        self.assertEqual(r["ci95"], [1.0, 1.0])

if __name__ == "__main__":
    unittest.main(verbosity=2)
