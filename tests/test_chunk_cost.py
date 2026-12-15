"""Tests for chunk-cost's plan parsing fixes and propose. Run from tool/: python3 -m unittest discover -s tests"""
import argparse
import importlib.util
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("chunk_cost", os.path.join(HERE, "..", "scripts", "chunk-cost.py"))
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

PLAN = """# Plan

## Workflow deltas

- **Shared lists**, appended by every chunk: `internal/content/register.go`,
  `schema/*.schema.json`, `testdata/invalid/`.
- **Other**: `not/shared.go`.

### Chunk 1 — Engine

Status: planned
Wave: 1
Depends on: none

- Creates: `internal/sim/a.go`
- Stubs: `internal/sim/tab.go` — filled by chunk 3; `internal/sim/tab2.go` — filled by chunk 3
- Changes: `internal/sim/state.go`, `internal/content/register.go`
- Lane: L1, position 1 of 1

### Chunk 2 — Parallel

Status: planned
Wave: 1
Depends on: none

- Changes: `internal/sim/state.go`, `schema/api.schema.json`
- Shared: `docs/lexicon.md`
- Interfaces: the engine — chunk 1; `internal/sim/big.go` (TypeA, fnB); sections — `internal/sim/big.go#Sections`
- Lane: L2, position 1 of 1

### Chunk 3 — Filler

Status: planned
Wave: 2
Depends on: 1

- Changes: `internal/sim/tab.go`, `internal/sim/tab2.go`, `internal/sim/a.go`
- Interfaces: tabs — chunk 1
- Lane: L3, position 1 of 1

### Chunk 4 — Same wave, after 1

Status: planned
Wave: 1
Depends on: 1

- Changes: `internal/sim/a.go`
- Lane: L4, position 1 of 1

### Chunk 5 — Gone

Status: dropped

- Changes: `internal/sim/state.go`
"""

TREE = {"internal/sim/state.go": 8000, "internal/content/register.go": 4000, "internal/sim/big.go": 40000,
        "schema/api.schema.json": 2000, "internal/registry/engine.go": 20000, "internal/flow/flow.go": 12000,
        "internal/sim/encode.go": 6000, "internal/x/x_test.go": 1000}


class PlanParsing(unittest.TestCase):
    def setUp(self):
        self.chunks = cc.parse_plan(PLAN, "specs/versions/v0.3/build-plan.md")
        self.by = {c["id"]: c for c in self.chunks}

    def test_fields(self):
        c1, c2 = self.by["1"], self.by["2"]
        self.assertEqual([s["path"] for s in c1["stubs"]], ["internal/sim/tab.go", "internal/sim/tab2.go"])
        self.assertEqual(c1["stubs"][0]["filled_by"], ["3"])
        self.assertEqual(c2["shared"], ["docs/lexicon.md"])
        self.assertTrue(self.by["5"]["dropped"])
        ifs = c2["interfaces"]
        self.assertEqual((ifs[0]["file"], ifs[0]["refs"]), (None, ["1"]))
        self.assertEqual((ifs[1]["file"], ifs[1]["partial"]), ("internal/sim/big.go", True))
        self.assertEqual((ifs[2]["file"], ifs[2]["partial"]), ("internal/sim/big.go", True))

    def test_shared_lists(self):
        sh = cc.shared_lists(PLAN)
        self.assertEqual(sh, ["internal/content/register.go", "schema/*.schema.json", "testdata/invalid/"])
        self.assertTrue(cc.is_shared("schema/api.schema.json", sh))
        self.assertTrue(cc.is_shared("testdata/invalid/x.yaml", sh))
        self.assertFalse(cc.is_shared("not/shared.go", sh))

    def test_check(self):
        live = [c for c in self.chunks if not c["dropped"]]
        opts = argparse.Namespace(file_cap=25000)
        ctx = cc.plan_context(live, PLAN, TREE, opts)
        _, issues = cc.structured_check(live, {}, TREE, 280000, None, ctx)
        text = "\n".join(issues)
        # created or stubbed by an earlier chunk: not "does not exist"
        self.assertNotIn("does not exist", text)
        # chunks 1 and 2 both change state.go in parallel lanes of wave 1: a conflict
        self.assertIn("chunks 1 and 2 change internal/sim/state.go", text)
        # shared lists are exempt; chunk 4 depends on 1, so a.go is not a parallel conflict
        self.assertNotIn("register.go", text)
        self.assertNotIn("schema", text)
        self.assertNotIn("chunks 1 and 4", text)
        self.assertEqual(len(issues), 1, issues)

    def test_check_shared_source_in_parallel(self):
        plan = PLAN.replace("- Changes: `internal/sim/state.go`, `schema/api.schema.json`",
                            "- Changes: `internal/sim/state.go`, `schema/api.schema.json`, "
                            "`internal/content/register.go`")
        live = [c for c in cc.parse_plan(plan, "p.md") if not c["dropped"]]
        ctx = cc.plan_context(live, plan, TREE, argparse.Namespace(file_cap=25000))
        _, issues = cc.structured_check(live, {}, TREE, 280000, None, ctx)
        text = "\n".join(issues)
        # a shared source file changed by two parallel chunks is flagged; a shared schema is not
        self.assertIn("chunks 1 and 2 both change internal/content/register.go, declared shared", text)
        self.assertNotIn("schema/api.schema.json, declared shared", text)
        self.assertEqual(len(issues), 2, issues)

    def test_check_unordered_creator(self):
        plan = PLAN.replace("Depends on: 1\n\n- Changes: `internal/sim/a.go`", "Depends on: none\n\n- Changes: `internal/sim/a.go`")
        live = [c for c in cc.parse_plan(plan, "p.md") if not c["dropped"]]
        ctx = cc.plan_context(live, plan, TREE, argparse.Namespace(file_cap=25000))
        _, issues = cc.structured_check(live, {}, TREE, 280000, None, ctx)
        self.assertTrue(any("chunk 4: Changes `internal/sim/a.go`, created by chunk 1, which is not ordered" in i
                            for i in issues), issues)


class EstimateLight(unittest.TestCase):
    """Stubs, planned Changes and partial Interfaces cost lightly (a real git repo at a temp dir)."""

    def test_estimate(self):
        with tempfile.TemporaryDirectory() as d:
            for p, n in (("internal/sim/state.go", 8000), ("internal/sim/big.go", 40000),
                         ("internal/content/register.go", 4000)):
                os.makedirs(os.path.join(d, os.path.dirname(p)), exist_ok=True)
                with open(os.path.join(d, p), "w") as fh:
                    fh.write("x" * n)
            env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                       GIT_COMMITTER_EMAIL="t@t")
            for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
                subprocess.run(["git", "-C", d] + cmd, check=True, env=env, capture_output=True)
            repo = cc.Repo(d)
            commit = repo.rev("HEAD")
            live = [c for c in self.chunks() if not c["dropped"]]
            opts = argparse.Namespace(file_cap=25000, base=30000, per_new=6000, per_edited=2000, max_new=1,
                                      max_listed=8, max_intake=120000, budget=280000)
            ctx = cc.plan_context(live, PLAN, repo.tree(commit), opts)
            by = {c["id"]: c for c in live}
            e1 = cc.estimate(repo, commit, by["1"], None, opts, None, ctx)
            self.assertEqual((e1["n_new"], e1["n_stubs"]), (1, 2))
            self.assertNotIn("new>1", e1["flags"])            # stubs are not new files
            self.assertEqual(e1["edited"], ["internal/sim/state.go"])   # register.go is a shared list
            e2 = cc.estimate(repo, commit, by["2"], None, opts, None, ctx)
            # big.go is 10k tokens: partial 2k; chunk 1's surface 1k; two shared lists 1k each
            self.assertEqual(e2["interface_tokens"], 2000 + 1000 + 2000)
            e3 = cc.estimate(repo, commit, by["3"], None, opts, None, ctx)
            self.assertEqual(sorted(e3["planned_changes"]), ["internal/sim/a.go", "internal/sim/tab.go",
                                                              "internal/sim/tab2.go"])
            self.assertEqual(e3["edited_tokens"], 3 * ctx["nominal"])
            repo._cat.stdin.close()
            repo._cat.wait()

    @staticmethod
    def chunks():
        return cc.parse_plan(PLAN, "p.md")


def item(n, creates="", changes="", deps="", tags="", size="M", extra=""):
    return ("## Item I%d — item %d\n\n- Refs: MS §%d\n- Done when: done.\n- Creates: %s\n- Changes: %s\n"
            "- Depends on: %s\n- Affinity: %s\n- Size: %s\n%s\n" % (n, n, n, creates, changes, deps or "none",
                                                                  tags or "none", size, extra))


INV = "# v9 work inventory\n\nBase: HEAD\nShared lists: `internal/content/register.go`, `schema/*.json`\n\n" + "".join([
    item(1, "`internal/a/one.go`", "`internal/sim/state.go`", tags="module:a"),
    item(2, "`internal/a/two.go`", "`internal/a/one.go`, `internal/content/register.go`", "I1", "module:a"),
    item(3, "`internal/b/three.go`", "`internal/sim/state.go`", tags="module:b"),
    item(4, "", "`internal/flow/flow.go`, `internal/registry/engine.go` (small)", tags="module:c", size="S"),
    item(5, "`internal/c/five.go`", "`internal/registry/engine.go` (small)", "I4", "module:c", "S"),
    item(6, "`internal/d/six.go`", "`internal/sim/encode.go`", "I3", "module:d", "L"),
    item(7, "`internal/e/seven.go`", "`internal/x/x_test.go`", "I2, I6", "module:e"),
    item(8, "`internal/f/eight.go`", "", "I7", "module:f", "M",
         "- Interfaces: seven's API — I7; `internal/sim/big.go` (TypeA)\n"),
    item(9, "`scenarios/s/brief.md`", "", "I8", "scenario:s", "L", "- Note: game master work, not a coding owner.\n"),
    item(10, "", "`internal/sim/state.go`", "", "", "S", "- Status: dropped\n"),
])


class Propose(unittest.TestCase):
    def packer(self, **kw):
        o = dict(cc.PROPOSE_DEFAULTS)
        o.update(kw)
        return cc.Packer(cc.parse_inventory(INV), TREE, argparse.Namespace(**o), None)

    def test_inventory_parse(self):
        inv = cc.parse_inventory(INV)
        by = {it["id"]: it for it in inv["items"]}
        self.assertEqual(inv["version"], "v9")
        self.assertEqual(by["I4"]["small"], ["internal/registry/engine.go"])
        self.assertTrue(by["I9"]["noncoding"])
        self.assertTrue(by["I10"]["dropped"])
        pk = self.packer()
        self.assertNotIn("I9", pk.items)
        self.assertNotIn("I10", pk.items)
        self.assertEqual(pk.issues, [])
        self.assertIn("I8", pk.closure["I8"] | {"I8"})
        self.assertIn("I7", pk.deps["I8"])                # implicit from `— I7`
        self.assertNotIn("internal/registry/engine.go", pk.chunk(("I4",))["edited"])

    def test_constraints(self):
        for objective in ("cost", "duration", "balanced"):
            for budget in (280000, 220000):
                pk = self.packer(budget=budget)
                for alt in pk.propose(objective, 3):
                    lay = alt["layout"]
                    self.assertTrue(pk.valid(lay))
                    pos = {}
                    for w, wave in enumerate(lay):
                        owner = {}
                        for l, lane in enumerate(wave):
                            if len(lane) > 1:   # budget
                                self.assertLessEqual(pk.lane(lane)["plan_peak"], budget)
                            for c, key in enumerate(lane):
                                if len(key) > 1:
                                    self.assertFalse(pk.chunk(key)["why"])
                                for f in pk.chunk(key)["touch"]:   # file rule
                                    self.assertEqual(owner.setdefault(f, l), l, (objective, f))
                                for i in key:
                                    pos[i] = (w, l, c)
                    self.assertEqual(set(pos), set(pk.items))
                    for i, ds in pk.deps.items():   # dependencies
                        for d in ds:
                            wi, li, ci = pos[i]
                            wd, ld, cd = pos[d]
                            self.assertTrue(wd < wi or (wd == wi and ld == li and cd <= ci), (i, d))
                    # the shared list and the small hub touch are no conflict; state.go keeps I1, I3 apart
                    self.assertTrue(pos["I1"][0] != pos["I3"][0] or pos["I1"][1] == pos["I3"][1])

    def test_l_alone(self):
        pk = self.packer()
        for alt in pk.propose("cost", 3):
            for wave in alt["layout"]:
                for lane in wave:
                    for key in lane:
                        if "I6" in key:
                            self.assertEqual(key, ("I6",))

    def test_deterministic(self):
        a = [self.packer().describe(x["layout"]) for x in self.packer().propose("balanced", 3)]
        b = [self.packer().describe(x["layout"]) for x in self.packer().propose("balanced", 3)]
        self.assertEqual([x["layout"] for x in a], [x["layout"] for x in b])

    def test_skeleton_checks_clean(self):
        pk = self.packer()
        d = pk.describe(pk.propose("cost", 1)[0]["layout"])
        text = pk.skeleton(d, "v9 — Build plan")
        live = [c for c in cc.parse_plan(text, "p.md") if not c["dropped"]]
        self.assertEqual(sum(len(c["title"].split(" / ")) for c in live), len(pk.items))
        ctx = cc.plan_context(live, text, TREE, argparse.Namespace(file_cap=25000))
        _, issues = cc.structured_check(live, {}, TREE, 280000, None, ctx)
        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()
