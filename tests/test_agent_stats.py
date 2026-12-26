"""agent-stats: how a brief is attributed to a chunk, a wave or a delivery."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "scripts", "agent-stats.py")
spec = importlib.util.spec_from_file_location("agent_stats", SCRIPT)
stats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stats)


class TagBrief(unittest.TestCase):
    def test_delivery_from_the_executors_brief(self):
        self.assertEqual(stats.tag_brief("Delivery mode. Build delivery 2 of v1.\n\nPlan: x"), ("v1", "d2", None))

    def test_delivery_from_a_closing_brief(self):
        self.assertEqual(stats.tag_brief("Completion review of delivery 3 of v1.2: plan `x`"), ("v1.2", "d3", None))
        self.assertEqual(stats.tag_brief("Review the diff of branch `v1-d2`"), ("v1", "d2", None))

    def test_waves_and_chunks_are_tagged_as_before(self):
        self.assertEqual(stats.tag_brief("Wave preflight for v3.2 wave 6 (build plan"), ("v3.2", 6, None))
        self.assertEqual(stats.tag_brief("Chunk mode. Build chunk 23 — x of v3.2, wave 6."), ("v3.2", 6, "23"))
        self.assertIsNone(stats.tag_brief("Find where the delivery of mail is handled"))


class DeliveryCommand(unittest.TestCase):
    def test_counts_the_executor_and_not_a_wave(self):
        with tempfile.TemporaryDirectory() as home:
            repo = os.path.join(home, "repo")
            os.mkdir(repo)
            base = os.path.join(home, ".claude", "projects", stats.re.sub(r"[^A-Za-z0-9]", "-", repo))
            subs = os.path.join(base, "s1", "subagents")
            os.makedirs(subs)

            def turn(i, when):
                return {"type": "assistant", "timestamp": when, "message": {
                    "id": i, "model": "claude-fable-5-2", "content": [],
                    "usage": {"input_tokens": 10, "output_tokens": 100}}}

            def write(path, *lines):
                with open(path, "w") as fh:
                    fh.write("\n".join(json.dumps(x) for x in lines))

            write(os.path.join(base, "s1.jsonl"), turn("m0", "2026-12-26T10:00:30Z"))
            for name, role, brief in (("a", "fable-executor", "Delivery mode. Build delivery 2 of v1."),
                                      ("b", "documentalist", "Wave preflight, branch v1-w7")):
                path = os.path.join(subs, f"agent-{name}")
                write(path + ".meta.json", {"agentType": role, "spawnDepth": 1})
                write(path + ".jsonl",
                      {"type": "user", "uuid": name, "message": {"content": brief}},
                      turn(name + "1", "2026-12-26T10:00:00Z"), turn(name + "2", "2026-12-26T10:01:00Z"))
            env = dict(os.environ, HOME=home)

            def run(*args):
                return subprocess.run([sys.executable, SCRIPT, *args, "--project", repo, "--release", "v1"],
                                      env=env, capture_output=True, text=True, check=True).stdout

            roles = json.loads(run("delivery", "2", "--json"))["by_role"]
            self.assertEqual(set(roles), {"fable-executor", "driver (top level)"})
            self.assertEqual(run("list").splitlines(), ["v1 wave 7: chunks -", "v1 delivery 2"])


if __name__ == "__main__":
    unittest.main()
