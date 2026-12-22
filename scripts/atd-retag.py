#!/usr/bin/env python3
"""Move a project's old file-wide link tags onto declarations, with a small model.

  atd-retag plan  [paths...]   ask the model, one file at a time; changes no code
  atd-retag show               what the plan would do
  atd-retag apply              write the plan with `atd links move`

Run it at the root of a project with a `.atd`. Only files that hold file-wide
tags are sent. A file with a single declaration needs no model. Tags whose
atom type code never links (REQUIREMENT, USER_STORY, VISION, CONTRACT) are
not sent either; `apply --drop-banned` deletes them.

The model is asked twice about each file, and a tag goes only on declarations
both answers name (`--votes 1` asks once). It stays file-wide when they have
none in common, or more than --max-decls. atd writes the tag and refuses a
target it can't find.

The plan is saved after each file in .git/atd-retag.json, so `plan` can be
stopped and run again: it goes on with the files it has no answer for, or
that changed since. `apply` wants a clean tree, skips a file that changed
since its plan, and never commits: read `git diff`, then commit yourself.

A moved tag can still be wrong. Review the diff.
"""

import argparse
import collections
import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ATD = os.environ.get("ATD", "atd")
MODEL = "claude-haiku-5-5"
MAX_SOURCE = 400_000  # characters; a longer file is left for a person
MAX_ATOMS = 12  # per question

SYSTEM = "You place traceability tags on code. Answer with one JSON object only."
PROMPT = """\
The tags at the top of this file say that it implements (or, for a test file,
tests) the atoms below, without saying where. For each atom, name the
declarations its tag belongs on.

- Choose the declarations that enforce or embody what the atom states (in a
  test file, the tests that check it), not those that only use, call, hold or
  mention it.
- Usually one to three. Add another only if it carries a part of the rule that
  the others don't. Don't add a type, constant or constructor beside a
  function unless the atom is about that type, constant or construction.
- An empty list if no declaration here does it, or if you can't tell.

{atoms}

<file path="{path}">
{source}
</file>

Declarations, to be named exactly like this:
{names}

Answer: {{"<atom id>": ["<declaration>", ...], ...}} with every atom id: {ids}
"""


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, **kw)


def die(msg):
    sys.exit(f"atd-retag: {msg}")


def atd_json(*args):
    r = run([ATD, "links", "--json", *args])
    try:
        return json.loads(r.stdout or "[]") or []
    except json.JSONDecodeError:
        die(f"`{ATD} links --json` failed: {(r.stderr or r.stdout).strip()[:300]}")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def plan_path():
    r = run(["git", "rev-parse", "--git-dir"])
    if r.returncode:
        die("not in a git repository")
    return Path(r.stdout.strip()) / "atd-retag.json"


def load(path):
    return json.loads(path.read_text()) if path.exists() else {"files": {}}


def save(path, plan):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(plan, indent=1, ensure_ascii=False))
    tmp.replace(path)


def atom_files():
    try:
        docs = json.loads(Path(".atd").read_text()).get("docs_path", "docs")
    except (OSError, ValueError, AttributeError):
        docs = "docs"
    root = Path(docs) if isinstance(docs, str) and Path(docs).is_dir() else Path("docs")
    return {p.name.removesuffix(".atom.md"): p for p in root.rglob("*.atom.md")}


def survey(paths):
    """{file: {"wide": [atom...], "banned": [(line, atom)...]}}"""
    out = collections.defaultdict(lambda: {"wide": [], "banned": []})
    problems = atd_json("--problems", *(paths or ["."]))
    banned = {(p["tag"]["file"], p["atom_id"]) for p in problems if p["code"] == "type-not-linkable"}
    for p in problems:
        key = (p["tag"]["file"], p["atom_id"])
        if p["code"] == "type-not-linkable":
            out[key[0]]["banned"].append([p["tag"]["line"], p["atom_id"]])
        elif p["code"] == "file-wide" and key not in banned and key[1] not in out[key[0]]["wide"]:
            out[key[0]]["wide"].append(key[1])
    return out


def ask(model, prompt):
    """The model's answer as a dict, and its cost; (None, cost, error) if unusable."""
    r = run(
        ["claude", "-p", "--model", model, "--output-format", "json", "--no-session-persistence",
         "--tools", "", "--system-prompt", SYSTEM],
        input=prompt, timeout=240,
    )
    cost = 0.0
    try:
        reply = json.loads(r.stdout)
        cost = reply.get("total_cost_usd") or 0.0
        if reply.get("is_error"):
            return None, cost, str(reply.get("result"))[:200]
        found = re.search(r"\{.*\}", reply["result"], re.S)
        answer = json.loads(found[0]) if found else None
        if isinstance(answer, dict):
            return answer, cost, None
        return None, cost, "no JSON object in the answer"
    except (ValueError, KeyError, TypeError) as e:
        return None, cost, f"{e}: {(r.stderr or r.stdout).strip()[:160]}"


def bare(name):
    return re.sub(r"^(type|class|struct|interface|enum|const|var|func|function|table) ", "", name).strip()


def resolve(name, names):
    """The declaration a model meant: its exact name, or the only one that
    differs by a leading keyword."""
    if name in names:
        return name
    near = [n for n in names if bare(n) == bare(name)]
    return near[0] if len(near) == 1 else None


def decide(answers, atom, names, max_decls):
    """(targets, reason it stays) for one atom, from the votes."""
    picks = []
    for a in answers:
        got = a.get(atom)
        if not isinstance(got, list):
            return [], "no answer for this atom"
        picks.append({resolve(n, names) for n in got if isinstance(n, str)} - {None})
    common = sorted(set.intersection(*picks))
    if not common:
        if any(picks):
            return [], "answers differ: " + " / ".join(", ".join(sorted(p)) or "none" for p in picks)
        return [], "no declaration fits: maybe the wrong file"
    if len(common) > max_decls:
        return [], "more declarations than --max-decls: " + ", ".join(common)
    return common, None


def plan_file(path, wide, atoms, opt):
    entry = {"hash": digest(path), "tags": {}, "cost": 0.0}

    def stay(ids, why):
        for a in ids:
            entry["tags"][a] = {"to": [], "why": why}

    info = atd_json(path)
    decls = [d for d in (info[0].get("decls") or [])] if info else []
    names = [d["name"] for d in decls if d.get("named")]
    twice = {n for n, k in collections.Counter(names).items() if k > 1}
    names = [n for n in dict.fromkeys(names) if n not in twice]
    if info and info[0].get("unsure"):
        stay(wide, "atd can't read the file: " + info[0]["unsure"])
        return entry
    if not names:
        stay(wide, "no declaration to tag")
        return entry
    if len(names) == 1 and not twice:
        for a in wide:
            entry["tags"][a] = {"to": names, "why": "only declaration"}
        return entry
    known = [a for a in wide if a in atoms]
    stay([a for a in wide if a not in atoms], "no atom file")
    source = Path(path).read_text(errors="replace")
    if len(source) > MAX_SOURCE:
        stay(known, "file too long")
        return entry
    for i in range(0, len(known), MAX_ATOMS):
        ids = known[i:i + MAX_ATOMS]
        prompt = PROMPT.format(
            atoms="\n\n".join(f'<atom id="{a}">\n{atoms[a].read_text(errors="replace")}\n</atom>' for a in ids),
            path=path, source=source, names=json.dumps(names, ensure_ascii=False), ids=", ".join(ids))
        answers = []
        for _ in range(opt.votes):
            for _try in range(2):
                answer, cost, err = ask(opt.model, prompt)
                entry["cost"] += cost
                if answer is not None:
                    break
            if answer is None:
                raise RuntimeError(err)
            answers.append(answer)
        for a in ids:
            to, why = decide(answers, a, set(names), opt.max_decls)
            entry["tags"][a] = {"to": to, "why": why or "model"}
    return entry


def cmd_plan(opt):
    store = plan_path()
    plan = load(store)
    found = {f: v["wide"] for f, v in survey(opt.paths).items() if v["wide"]}
    todo = [f for f in sorted(found)
            if f not in plan["files"] or plan["files"][f]["hash"] != digest(f)
            or set(found[f]) - set(plan["files"][f]["tags"])]
    print(f"{sum(map(len, found.values()))} file-wide tags to place in {len(found)} files; "
          f"{len(found) - len(todo)} files already planned")
    if opt.limit:
        todo = todo[:opt.limit]
    atoms, cost, failed = atom_files(), 0.0, []
    pool = ThreadPoolExecutor(opt.jobs)
    jobs = {pool.submit(plan_file, f, found[f], atoms, opt): f for f in todo}
    try:
        for i, job in enumerate(as_completed(jobs), 1):
            f = jobs[job]
            try:
                entry = job.result()
            except Exception as e:  # one file's failure must not lose the others
                failed.append(f)
                print(f"[{i}/{len(todo)}] {f}: FAILED, {e}", file=sys.stderr)
                if len(failed) >= 5 and len(failed) == i:
                    die("the first five files all failed; stopping")
                continue
            plan["files"][f] = entry
            save(store, plan)
            cost += entry["cost"]
            moved = sum(bool(t["to"]) for t in entry["tags"].values())
            print(f"[{i}/{len(todo)}] {f}: {moved} of {len(entry['tags'])} tags placed")
    except (KeyboardInterrupt, SystemExit):
        pool.shutdown(wait=False, cancel_futures=True)
        print("stopped; run plan again to go on", file=sys.stderr)
        raise
    print(f"\nList price of this run: ${cost:.2f}. Plan: {store}")
    if failed:
        print(f"{len(failed)} files failed; run plan again for them")
    summary(plan)
    return 1 if failed else 0


def summary(plan):
    tags = [t for e in plan["files"].values() for t in e["tags"].values()]
    print(f"{len(tags)} tags in {len(plan['files'])} files: {sum(bool(t['to']) for t in tags)} would move")
    why = collections.Counter(t["why"].split(":")[0] for t in tags if not t["to"])
    for reason, n in why.most_common():
        print(f"  {n:5} stay: {reason}")


def cmd_show(opt):
    plan = load(plan_path())
    for f, e in sorted(plan["files"].items()):
        print(f)
        for a, t in e["tags"].items():
            print(f"  [[{a}]] -> {', '.join(t['to'])}" if t["to"] else f"  [[{a}]] stays ({t['why']})")
    summary(plan)


def drop_banned(path, tags):
    """Delete tags of types code never links; only lines that hold nothing else."""
    lines = Path(path).read_text().splitlines(keepends=True)
    dropped = 0
    for line, atom in sorted(tags, reverse=True):
        text = lines[line - 1] if line <= len(lines) else ""
        alone = rf"\s*(//|#|--|/?\*+|<!--)\s*@(spec|test)-link\s+\[\[{re.escape(atom)}\]\]\s*(\*/|-->)?\s*"
        if re.fullmatch(alone, text) and not (("/*" in text) ^ ("*/" in text)):
            del lines[line - 1]
            dropped += 1
    if dropped:
        Path(path).write_text("".join(lines))
    return dropped


def cmd_apply(opt):
    if run(["git", "status", "--porcelain", "--untracked-files=no"]).stdout.strip():
        die("the tree has uncommitted changes; commit them first")
    plan = load(plan_path())
    if not plan["files"] and not opt.drop_banned:
        die("no plan; run `atd-retag plan` first")
    moved = refused = stale = dropped = 0
    for f, e in sorted(plan["files"].items()):
        targets = {a: t["to"] for a, t in e["tags"].items() if t["to"]}
        if not targets:
            continue
        if not Path(f).exists() or digest(f) != e["hash"]:
            stale += 1
            continue
        for atom, to in targets.items():
            r = run([ATD, "links", "move", f, "--atom", atom, *(x for n in to for x in ("--to", n))])
            if r.returncode:
                refused += 1
                print(f"{f} [[{atom}]]: {(r.stderr or r.stdout).strip().splitlines()[0]}", file=sys.stderr)
            else:
                moved += 1
    if opt.drop_banned:
        # Surveyed after the moves: they shift lines.
        for f, v in survey([]).items():
            dropped += drop_banned(f, v["banned"]) if v["banned"] else 0
    print(f"{moved} tags moved, {refused} refused by atd, {stale} files changed since the plan and were skipped"
          + (f", {dropped} banned tags deleted" if opt.drop_banned else ""))
    print("Nothing is committed: format the code, run the tests, read `git diff`.")
    return 1 if refused else 0


def main():
    p = argparse.ArgumentParser(prog="atd-retag", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("plan", help="ask the model, one file at a time; changes no code")
    a.add_argument("paths", nargs="*")
    a.add_argument("--model", default=MODEL)
    a.add_argument("--votes", type=int, default=2, help="answers that must agree (default 2)")
    a.add_argument("--max-decls", type=int, default=4, help="most declarations for one tag (default 4)")
    a.add_argument("--limit", type=int, help="stop after this many files")
    a.add_argument("--jobs", type=int, default=4, help="files at a time (default 4)")
    a.set_defaults(run=cmd_plan)
    sub.add_parser("show", help="what the plan would do").set_defaults(run=cmd_show)
    a = sub.add_parser("apply", help="write the plan; commits nothing")
    a.add_argument("--drop-banned", action="store_true", help="also delete tags of types code never links")
    a.set_defaults(run=cmd_apply)
    opt = p.parse_args()
    if not Path(".atd").exists():
        die("run it at the root of a project with a .atd")
    if run([ATD, "links", "--help"]).returncode:
        die("this atd has no `links` command; install the current one")
    sys.exit(opt.run(opt))


if __name__ == "__main__":
    main()
