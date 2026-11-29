import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "council" / "scripts"))
import tally  # noqa: E402

CLAUDE_R1 = """Score: 7/10

1. **blocker** src/api/users.ts:42 — null user crashes the handler.
2. **should** src/api/users.ts:88: missing pagination limit.
3. nit: README.md:3 typo in heading.
"""

GROK_R1 = """Overall 8/10. Tests cover 3/10 edge cases only... see below.

- [should] lib/cache.py:17 - TTL never refreshed.
- [nit] lib/cache.py:30 - long line.
"""

NO_SCORE = """I looked at the diff.

- blocker: src/api/users.ts:42 null user crash.
"""

SKIPPED = "skipped (limit)\nUsage limit hit twice.\n"


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.state = self.dir / "state.json"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        p = self.dir / name
        p.write_text(text)
        return str(p)

    def run_tally(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            tally.main([*args])
        return buf.getvalue()


class ParseTests(unittest.TestCase):
    def test_score_and_tagged_findings(self):
        r = tally.parse_reply(CLAUDE_R1)
        self.assertEqual(r["score"], 7.0)
        self.assertEqual([f["tag"] for f in r["findings"]], ["blocker", "should", "nit"])
        self.assertEqual((r["findings"][0]["file"], r["findings"][0]["line"]), ("src/api/users.ts", 42))
        self.assertEqual(r["findings"][2]["file"], "README.md")

    def test_prefers_overall_score_line_and_bracket_tags(self):
        r = tally.parse_reply(GROK_R1)
        self.assertEqual(r["score"], 8.0)
        self.assertEqual([(f["tag"], f["line"]) for f in r["findings"]], [("should", 17), ("nit", 30)])

    def test_fraction_in_finding_is_not_a_score(self):
        r = tally.parse_reply("- blocker: src/x.py:10 — 8/10 of the edge cases are untested.\nFinal: 6/10\n")
        self.assertEqual(r["score"], 6.0)

    def test_fraction_in_finding_without_label_is_no_score(self):
        r = tally.parse_reply("- blocker: src/x.py:10 — 8/10 of the edge cases are untested.\n")
        self.assertIsNone(r["score"])

    def test_no_labeled_line_is_no_score(self):
        self.assertIsNone(tally.parse_reply("Pretty good, maybe 7/10 overall.\n")["score"])

    def test_bare_bold_fraction_line(self):
        self.assertEqual(tally.parse_reply("Review\n\n**7.5/10**\n- nit: a.py:1 x\n")["score"], 7.5)

    def test_markdown_labeled_line(self):
        self.assertEqual(tally.parse_reply("## **Final score:** 6/10\n")["score"], 6.0)

    def test_no_score_is_never_invented(self):
        r = tally.parse_reply(NO_SCORE)
        self.assertIsNone(r["score"])
        self.assertEqual(r["findings"][0]["tag"], "blocker")

    def test_skipped_reply(self):
        self.assertEqual(tally.parse_reply(SKIPPED)["score"], tally.SKIPPED)

    def test_skipped_unavailable_keeps_reason(self):
        self.assertEqual(tally.parse_reply("Skipped (unavailable)\n")["score"], "skipped (unavailable)")

    def test_empty_reply_is_no_score(self):
        self.assertEqual(tally.parse_reply(""), {"score": None, "findings": []})

    def test_out_of_range_score_ignored(self):
        self.assertIsNone(tally.parse_reply("score: 15/10")["score"])

    def test_decimal_score(self):
        self.assertEqual(tally.parse_reply("Score 8.5 / 10")["score"], 8.5)


class RoundTests(Fixture):
    def test_locationless_blocker_three_rounds_plateaus(self):
        rounds = [
            {"members": {"a": {"score": s, "findings": [
                {"tag": "blocker", "file": None, "line": None, "text": "No  tests for the parser."}]}},
             "average": s}
            for s in (3.0, 5.0, 7.0)
        ]
        rule, reason = tally.stop_rule(rounds, 8.0, 5)
        self.assertEqual(rule, "plateau")
        self.assertIn("survived two fix attempts", reason)

    def test_round_one_table_and_continue(self):
        out = self.run_tally(
            "--state", str(self.state),
            "Claude Opus=" + self.write("c.md", CLAUDE_R1),
            "Grok=" + self.write("g.md", GROK_R1),
            "Quiet=" + self.write("q.md", NO_SCORE),
            "OpenRouter Free=" + self.write("o.md", SKIPPED),
        )
        self.assertIn("Rounds: 1 (continue)", out)
        self.assertIn("| Delegate | Round 1 |", out)
        self.assertIn("| Claude Opus | 7/10 |", out)
        self.assertIn("| Quiet | no score |", out)
        self.assertIn("| OpenRouter Free | skipped (limit) |", out)
        self.assertIn("| Average | 7.5 |", out)
        self.assertIn("2 blocker, 2 should, 2 nit", out)
        self.assertIn("Stop rule: none", out)
        state = json.loads(self.state.read_text())
        self.assertEqual(len(state["rounds"]), 1)
        self.assertIsNone(state["rounds"][0]["members"]["Quiet"]["score"])

    def test_skipped_flag(self):
        out = self.run_tally("--no-save", "--skipped", "Local", "a=" + self.write("a.md", "9/10"))
        self.assertIn("| Local | skipped (limit) |", out)
        self.assertIn("stopped: target met", out)

    def test_target_met_ignores_skipped_member(self):
        self.run_tally("--state", str(self.state), "a=" + self.write("a1.md", CLAUDE_R1), "b=" + self.write("b1.md", GROK_R1))
        out = self.run_tally(
            "--state", str(self.state),
            "a=" + self.write("a2.md", "Score: 9/10\n- nit: x.py:1 spacing"),
            "b=" + self.write("b2.md", SKIPPED),
        )
        self.assertIn("Rounds: 2 (stopped: target met)", out)
        self.assertIn("| a | 7/10 | 9/10 |", out)
        self.assertIn("| b | 8/10 | skipped (limit) |", out)

    def test_no_score_member_blocks_target_met(self):
        out = self.run_tally("--no-save", "a=" + self.write("a.md", "9/10"), "q=" + self.write("q.md", "- should: a.py:2 rename"))
        self.assertNotIn("target met", out)

    def test_only_nits_left(self):
        out = self.run_tally("--no-save", "a=" + self.write("a.md", "Score 6/10\n- nit: a.py:1 x"))
        self.assertIn("stopped: only nits left", out)

    def test_plateau(self):
        self.run_tally("--state", str(self.state), "a=" + self.write("a1.md", CLAUDE_R1))
        out = self.run_tally("--state", str(self.state), "a=" + self.write("a2.md", "Score 7.25/10\n- should: b.py:3 x"))
        self.assertIn("stopped: plateau", out)
        self.assertIn("7 -> 7.25", out)

    def test_same_finding_survives_two_fixes(self):
        reply = "Score {}/10\n- blocker: src/x.py:10 still broken"
        for i, s in enumerate((4, 5, 6)):
            out = self.run_tally("--state", str(self.state), "a=" + self.write(f"a{i}.md", reply.format(s)))
        self.assertIn("plateau", out)
        self.assertIn("survived two fix attempts", out)

    def test_round_cap_default_three(self):
        for i, s in enumerate((3, 4, 5)):
            out = self.run_tally("--state", str(self.state), "a=" + self.write(f"a{i}.md", f"Score {s}/10\n- should: f{i}.py:1 x"))
        self.assertIn("Rounds: 3 (stopped: round cap)", out)
        self.assertIn("3 of 3", out)

    def test_target_raises_cap_to_five(self):
        for i, s in enumerate((3, 4, 5)):
            out = self.run_tally("--state", str(self.state), "--target", "9", "a=" + self.write(f"a{i}.md", f"Score {s}/10\n- should: f{i}.py:1 x"))
        self.assertIn("Rounds: 3 (continue)", out)
        state = json.loads(self.state.read_text())
        self.assertEqual(state["target"], 9.0)

    def test_user_target_respected(self):
        out = self.run_tally("--no-save", "--target", "9", "a=" + self.write("a.md", "8/10\n- should: a.py:1 x"))
        self.assertNotIn("target met", out)

    def test_name_from_file_stem(self):
        out = self.run_tally("--no-save", self.write("grok.md", GROK_R1))
        self.assertIn("| grok | 8/10 |", out)


if __name__ == "__main__":
    unittest.main()
