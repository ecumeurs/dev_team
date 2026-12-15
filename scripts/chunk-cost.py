#!/usr/bin/env python3
"""chunk-cost: estimate, measure and calibrate what a build-plan chunk costs a coding agent.

Commands: plan (projected costs and the plan's structural check), map, actual,
intake, calibrate, and propose (experimental: packs a work-item inventory into
chunks and waves). `chunk-cost <command> -h` for options. The calibration it
reads by default is ~/.local/share/dev_team/references/chunk-cost-coeffs.json
(rewrite it with `calibrate`). Standard library only. Token sizes are bytes/4.
"""
import argparse
import fnmatch
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from datetime import datetime

INSTALLED_COEFFS = os.path.expanduser("~/.local/share/dev_team/references/chunk-cost-coeffs.json")


def load_coeffs(args):
    """--coeffs FILE, else the installed calibration, else none (built-in defaults)."""
    if args.coeffs is None and os.path.exists(INSTALLED_COEFFS):
        args.coeffs = INSTALLED_COEFFS
    return json.load(open(args.coeffs)) if args.coeffs else None

DEFAULTS = dict(base=30000, max_new=5, max_listed=8, max_intake=120000, budget=380000, split_peak=350000,
                per_new=6000, per_edited=2000, file_cap=25000)
# Generated or data files an owner never reads whole: they count 0 toward intake.
UNREAD = re.compile(r"(\.ndjson|package-lock\.json|\.lock|go\.sum|\.svg|\.png|\.woff2?)$")
SOURCE_EXT = (".go", ".ts", ".tsx", ".js", ".mjs", ".vue", ".py")
TS_EXT = (".ts", ".tsx", ".js", ".mjs", ".vue")
TS_CANDIDATES = ("", ".ts", ".vue", ".js", ".tsx", ".mjs", ".d.ts", "/index.ts", "/index.js")


def tok(nbytes):
    return int(round(nbytes / 4.0))


def k(n):
    if n is None:
        return "-"
    return "%.1fk" % (n / 1000.0)


# --------------------------------------------------------------------------- git

class Repo:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self._trees = {}
        self._cat = None
        self._blob_cache = {}
        self._merges = None

    def git(self, *args, check=True):
        p = subprocess.run(["git", "-C", self.path] + list(args), capture_output=True, text=True)
        if check and p.returncode != 0:
            raise RuntimeError("git %s: %s" % (" ".join(args), p.stderr.strip()))
        return p.stdout

    def rev(self, ref):
        return self.git("rev-parse", "--verify", ref + "^{commit}").strip()

    def tree(self, commit):
        """path -> size in bytes, for every blob at commit."""
        if commit not in self._trees:
            out = self.git("ls-tree", "-r", "-l", "-z", commit)
            t = {}
            for rec in out.split("\0"):
                if not rec:
                    continue
                meta, path = rec.split("\t", 1)
                parts = meta.split()
                if parts[1] != "blob":
                    continue
                t[path] = int(parts[3]) if parts[3] != "-" else 0
            self._trees[commit] = t
        return self._trees[commit]

    def show(self, commit, path):
        key = (commit, path)
        if key in self._blob_cache:
            return self._blob_cache[key]
        if self._cat is None:
            self._cat = subprocess.Popen(["git", "-C", self.path, "cat-file", "--batch"],
                                         stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self._cat.stdin.write(("%s:%s\n" % (commit, path)).encode())
        self._cat.stdin.flush()
        header = self._cat.stdout.readline().decode().split()
        if len(header) < 3 or header[1] == "missing":
            text = None
        else:
            size = int(header[2])
            data = self._cat.stdout.read(size)
            self._cat.stdout.read(1)
            text = data.decode("utf-8", "replace")
        self._blob_cache[key] = text
        return text

    def go_module(self, commit):
        txt = self.show(commit, "go.mod") or ""
        m = re.search(r"^module\s+(\S+)", txt, re.M)
        return m.group(1) if m else None


# --------------------------------------------------------------------------- imports

def ts_imports(text):
    specs = re.findall(r"""(?:^|[;\s}])(?:import|export)\s[^;'"]*?from\s*["']([^"']+)["']""", text)
    specs += re.findall(r"""(?:^|\s)import\s*["']([^"']+)["']""", text)
    specs += re.findall(r"""import\(\s*["']([^"']+)["']\s*\)""", text)
    return specs


def ts_alias_root(repo, commit, tree):
    """Where `@/` points: read from a tsconfig*.json `paths` entry, else web/src/."""
    for p in sorted(tree):
        if re.match(r"^(?:[^/]+/)?tsconfig[\w.]*\.json$", p):
            m = re.search(r'"@/\*"\s*:\s*\[\s*"\.?/?([^"*]*)\*"', repo.show(commit, p) or "")
            if m:
                return os.path.normpath(os.path.join(os.path.dirname(p), m.group(1))) + "/"
    return "web/src/"


def resolve_ts(src, spec, tree, alias="web/src/"):
    if spec.startswith("@/"):
        base = alias + spec[2:]
    elif spec.startswith("."):
        base = os.path.normpath(os.path.join(os.path.dirname(src), spec))
    else:
        return None
    for ext in TS_CANDIDATES:
        if base + ext in tree:
            return base + ext
    return None


def go_imports(text):
    out = []
    for block in re.findall(r"^import\s*\((.*?)^\)", text, re.M | re.S):
        out += re.findall(r'"([^"]+)"', block)
    out += re.findall(r'^import\s+(?:[\w.]+\s+)?"([^"]+)"', text, re.M)
    return out


def py_imports(path, text, tree):
    """One-hop Python imports resolved to repo files: relative imports and the repo's own packages."""
    out = set()
    here = os.path.dirname(path)

    def mod_file(parts):
        base = "/".join(parts)
        for cand in (base + ".py", base + "/__init__.py"):
            if cand in tree:
                return cand
        return None
    for m in re.finditer(r"^\s*from\s+(\.*)([\w.]*)\s+import\s+\(?([\w\s,*]+)", text, re.M):
        dots, mod, names = m.group(1), m.group(2), m.group(3)
        if dots:
            root = here
            for _ in range(len(dots) - 1):
                root = os.path.dirname(root)
            parts = ([root] if root else []) + (mod.split(".") if mod else [])
        else:
            parts = mod.split(".")
        f = mod_file(parts) if mod or not dots else None
        if f:
            out.add(f)
        for n in re.findall(r"\w+", names):
            g = mod_file(parts + [n])
            if g:
                out.add(g)
    for m in re.finditer(r"^\s*import\s+([\w.]+)", text, re.M):
        f = mod_file(m.group(1).split("."))
        if f:
            out.add(f)
    return out


def go_pkg_files(dirpath, tree):
    return sorted(p for p in tree if os.path.dirname(p) == dirpath and p.endswith(".go")
                  and not p.endswith("_test.go"))


class ImportGraph:
    """One-hop imports of files at a commit, resolved to repo paths."""

    def __init__(self, repo, commit):
        self.repo, self.commit = repo, commit
        self.tree = repo.tree(commit)
        self.module = repo.go_module(commit)
        self.alias = ts_alias_root(repo, commit, self.tree)
        self._memo = {}

    def imports(self, path):
        if path in self._memo:
            return self._memo[path]
        res = set()
        text = self.repo.show(self.commit, path) if path in self.tree else None
        if text is not None:
            if path.endswith(".go"):
                for imp in go_imports(text):
                    if self.module and (imp == self.module or imp.startswith(self.module + "/")):
                        d = imp[len(self.module):].lstrip("/")
                        res.update(go_pkg_files(d, self.tree))
            elif path.endswith(TS_EXT):
                for spec in ts_imports(text):
                    r = resolve_ts(path, spec, self.tree, self.alias)
                    if r:
                        res.add(r)
            elif path.endswith(".py"):
                res.update(py_imports(path, text, self.tree))
        res.discard(path)
        self._memo[path] = sorted(res)
        return self._memo[path]


# --------------------------------------------------------------------------- plan parsing

# `Name:`, `- Name:`, `- **Name:**`, `**Name.**` (older plans)
FIELD_START = re.compile(r"^(?:- )?(?:\*\*)?([A-Z][A-Za-z ]{1,30})(?::(?:\*\*)?|\.\*\*)")


def field_blocks(body):
    """Ordered list of (name, text) for top-level fields of a chunk section."""
    blocks, cur, buf = [], None, []
    for line in body.split("\n"):
        m = FIELD_START.match(line)
        if m and not line.startswith(" "):
            if cur:
                blocks.append((cur, "\n".join(buf)))
            cur, buf = m.group(1).strip(), [line[m.end():]]
        elif cur:
            if line.strip() == "" and cur not in ("Files", "Spec sections"):
                blocks.append((cur, "\n".join(buf)))
                cur, buf = None, []
            else:
                buf.append(line)
    if cur:
        blocks.append((cur, "\n".join(buf)))
    return blocks


def ids_in(text):
    text = re.sub(r"\b[A-Z]{1,2}\d+(?:-[a-z])?\b", " ", text)
    return re.findall(r"(?<![\w.])(\d+[a-z]?)(?![\w.])", text)


def parse_design(text, plan_dir):
    docs = {}
    for m in re.finditer(r"\[[^\]]*\]\(([^)\s]+\.md)(?:#[^)]*)?\)\s*(?:\(((?:[^()]|\([^()]*\))*)\))?", text):
        target = os.path.normpath(os.path.join(plan_dir, m.group(1)))
        pieces = [p.strip() for p in (m.group(2) or "").replace("\n", " ").split(";") if p.strip()]
        docs.setdefault(target, []).extend(pieces)
    return docs


def backticks(text):
    return re.findall(r"`([^`]+)`", text)


def path_like(s):
    s = s.strip()
    if " " in s or s.startswith(("<", "/")) or any(ch in s for ch in "({"):
        return False
    if "/" in s:
        return True
    return bool(re.match(r"^(?:[\w.-]+\.(?:md|json|ts|go|vue|js|py|sh|sql|css|yml|yaml|txt|toml|mod|sum)|Makefile|Dockerfile|\.[\w.-]+)$", s))


# Light costs for what a plan names but an owner reads little of (tokens).
STUB_TOK = 2000         # a stub file: a few lines, written once
IFACE_REF_TOK = 1000    # an Interfaces surface defined by a chunk/item of the plan, no path
PARTIAL_SHARE, PARTIAL_MIN = 0.2, 1000   # `file` (Names) / `file#Section`: 20% of the file, at least 1k
SHARED_TOK = 1000       # a declared shared list the owner appends to
SMALL_TOK = 1000        # an inventory Changes path marked `(small)`: a small touch of a hub


def split_items(text):
    """`;`-separated items, ignoring `;` inside parentheses."""
    out, depth, cur = [], 0, []
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == ";" and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return [" ".join(x.split()) for x in out if x.strip()]


def parse_refs(text):
    """Plan ids named in text: `chunk 3`, `chunks 6, 9`, `I3`."""
    ids = re.findall(r"\bI\d+[a-z]?\b", text)
    for m in re.finditer(r"\bchunks?\s+(\d+[a-z]?(?:\s*(?:,|and|&)\s*\d+[a-z]?)*)", text):
        ids += re.findall(r"\d+[a-z]?", m.group(1))
    return list(dict.fromkeys(ids))


def parse_interfaces(text):
    """Interfaces items: `<surface> — `file``, `` `file` (Names) `` or `file#Section` (partial),
    or `<surface> — chunk N` / `— I3` (defined by the plan, no path)."""
    out = []
    for item in split_items(text or ""):
        if item.strip(" .").lower() in ("none", "-", "n/a"):
            continue
        path, partial = None, False
        for m in re.finditer(r"`([^`]+)`(\s*\([^)]*\))?", item):
            base, hsh, _ = m.group(1).strip().rstrip(",.;").partition("#")
            if path_like(base):
                path, partial = base, bool(hsh) or bool(m.group(2))
        surface = " ".join(item.split("—")[0].split()) if "—" in item else ""
        if path:
            out.append(dict(surface=surface, file=path, partial=partial, refs=[], raw=item))
        else:
            tail = item.rsplit("—", 1)[-1]
            out.append(dict(surface=surface, file=None, partial=False, refs=parse_refs(tail) or parse_refs(item),
                            raw=item))
    return out


def parse_stubs(text):
    """`path` — filled by chunk N (or I7); `;`-separated."""
    out = []
    for piece in split_items(text or ""):
        m = re.search(r"filled by\s+(.*)", piece)
        refs = parse_refs(m.group(1)) if m else []
        for p in backticks(piece):
            p = p.rstrip(",.;")
            if path_like(p):
                out.append(dict(path=p, filled_by=refs))
    return out


SHARED_HDR = re.compile(r"^[ \t]*(?:[-*][ \t]+)?(?:\*\*)?Shared lists(?:\*\*)?[ \t]*[:,]?", re.M | re.I)


def shared_lists(text):
    """Paths declared shared: a `Shared lists: ...` line or bullet (workflow deltas), up to the next
    blank line, heading or top-level bullet. Entries may be files, directories (`dir/`) or globs."""
    out = []
    for m in SHARED_HDR.finditer(text):
        lines = text[m.end():].split("\n")
        block = [lines[0]]
        for ln in lines[1:]:
            if not ln.strip() or ln.startswith("#") or re.match(r"^[-*] ", ln):
                break
            block.append(ln)
        for b in backticks("\n".join(block)):
            b = b.strip().rstrip(",.;")
            if path_like(b) and b not in out:
                out.append(b)
    return out


def is_shared(path, shared):
    for s in shared:
        if path == s or (s.endswith("/") and path.startswith(s)) or \
                (any(ch in s for ch in "*?[") and fnmatch.fnmatch(path, s)):
            return True
    return False


def transitive_deps(deps):
    """id -> set of everything it depends on, directly or not."""
    memo = {}

    def walk(i, stack=()):
        if i in memo:
            return memo[i]
        acc = set()
        for d in deps.get(i, ()):
            if d in stack or d == i:
                continue
            acc.add(d)
            acc |= walk(d, stack + (i,))
        memo[i] = acc
        return acc
    for i in list(deps):
        walk(i)
    return memo


def parse_plan(text, plan_rel):
    plan_dir = os.path.dirname(plan_rel)
    chunks = []
    parts = re.split(r"^### Chunk ", text, flags=re.M)
    for part in parts[1:]:
        head, _, body = part.partition("\n")
        m = re.match(r"(\S+)\s+[—-]+\s+(.*)", head)
        if not m:
            continue
        cid, title = m.group(1), m.group(2).strip()
        body = re.split(r"^#{1,3} ", body, flags=re.M)[0]
        f = {}
        for name, val in field_blocks(body):
            f.setdefault(name, val)
        c = dict(id=cid, title=title, status=" ".join((f.get("Status") or "").split()))
        c["dropped"] = bool(re.match(r"dropped\b", c["status"], re.I))
        c["merges"] = (re.findall(r"\b[0-9a-f]{7,40}\b", c["status"])
                       if re.match(r"(merged|done)\b", c["status"]) else [])
        wm = re.search(r"\d+", f.get("Wave", ""))
        c["wave"] = int(wm.group()) if wm else None
        c["depends"] = ids_in(f.get("Depends on", ""))
        c["structured"] = "Creates" in f or "Changes" in f or "Stubs" in f
        c["stubs"] = parse_stubs(f.get("Stubs", ""))
        c["shared"] = [b.rstrip(",.;") for b in backticks(f.get("Shared", "")) if path_like(b)]
        if c["structured"]:
            c["creates"] = [b.rstrip(",.;") for b in backticks(f.get("Creates", "")) if path_like(b)]
            c["changes"] = [b.rstrip(",.;") for b in backticks(f.get("Changes", "")) if path_like(b)]
            c["files_raw"] = c["creates"] + [s["path"] for s in c["stubs"]] + c["changes"]
        else:
            c["files_raw"] = []
            for b in backticks(f.get("Files", "")):
                if path_like(b) and b not in c["files_raw"]:
                    c["files_raw"].append(b)
        c["interfaces"] = parse_interfaces(f.get("Interfaces", ""))
        c["has_interfaces"] = "Interfaces" in f
        lm = re.match(r"\s*([^,]+),\s*position\s+(\d+)\s+of\s+(\d+)", f.get("Lane", ""))
        c["lane"] = dict(id=lm.group(1).strip(), pos=int(lm.group(2)), of=int(lm.group(3))) if lm else None
        spec_txt = f.get("Spec sections", "")
        design_txt = f.get("Design docs", "")
        if "Design docs:" in spec_txt:
            spec_txt, _, more = spec_txt.partition("Design docs:")
            design_txt += "\n" + more
        anchors = []
        for a in re.findall(r"master-spec\.md#([\w-]+)", spec_txt):
            if a not in anchors:
                anchors.append(a)
        c["spec_sections"] = anchors
        c["design"] = parse_design(design_txt, plan_dir)
        c["atoms"] = list(dict.fromkeys(backticks(f.get("Atoms", ""))))
        c["split_rule"] = " ".join((f.get("Split rule") or "").split())
        chunks.append(c)
    return chunks


def resolve_listed(raw, tree, also=None):
    """Map plan paths to repo paths. Slashless names resolve by unique basename; globs expand."""
    out, notes = [], []
    pool = set(tree) | set(also or ())
    for p in raw:
        p = p.rstrip(",.;")
        if any(ch in p for ch in "*?["):
            hits = sorted(x for x in pool if fnmatch.fnmatch(x, p))
            out += hits or [p]
            if not hits:
                notes.append("glob %s matched nothing" % p)
        elif p.endswith("/"):
            out.append(p)
        elif "/" not in p and p not in pool:
            hits = [x for x in pool if os.path.basename(x) == p]
            if len(hits) == 1:
                out.append(hits[0])
                notes.append("%s -> %s" % (p, hits[0]))
            else:
                notes.append("dropped bare name %s (%d matches)" % (p, len(hits)))
        else:
            out.append(p)
    return list(dict.fromkeys(out)), notes


# --------------------------------------------------------------------------- doc-get

class PackRunner:
    """Runs doc-get pack in one temporary detached worktree, checked out per commit."""

    def __init__(self, repo, plan_text, plan_rel):
        self.repo, self.plan_text, self.plan_rel = repo, plan_text, plan_rel
        self.wt = None
        self.cur = None
        self.cache = {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        if self.wt:
            self.repo.git("worktree", "remove", "--force", self.wt, check=False)
            shutil.rmtree(os.path.dirname(self.wt), ignore_errors=True)
            self.repo.git("worktree", "prune", check=False)

    def pack(self, commit, cid):
        if (commit, cid) in self.cache:
            return self.cache[(commit, cid)]
        if shutil.which("doc-get") is None:
            return None, "doc-get not on PATH"
        if self.wt is None:
            self.wt = os.path.join(tempfile.mkdtemp(prefix="chunk-cost-"), "wt")
            self.repo.git("worktree", "add", "--detach", "-q", self.wt, commit)
            self.cur = commit
        elif self.cur != commit:
            subprocess.run(["git", "-C", self.wt, "checkout", "-q", "-f", "--detach", commit],
                           check=True, capture_output=True)
            subprocess.run(["git", "-C", self.wt, "clean", "-fdq"], check=True, capture_output=True)
            self.cur = commit
        dest = os.path.join(self.wt, self.plan_rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w") as fh:
            fh.write(self.plan_text)
        p = subprocess.run(["doc-get", "--plan", self.plan_rel, "pack", cid, "--refs-only"],
                           cwd=self.wt, capture_output=True)
        note = None
        if p.returncode != 0:
            note = "doc-get exit %d: %s" % (p.returncode, p.stderr.decode("utf-8", "replace").strip()[:120])
        res = (len(p.stdout), note)
        self.cache[(commit, cid)] = res
        return res


# --------------------------------------------------------------------------- estimate

def project(e, coeffs, opts):
    """Projected first-edit context and peak for an estimate dict."""
    if coeffs and coeffs.get("version") == 2:
        fx = coeffs["fixed"]
        fixed = fx["per_project"].get(getattr(opts, "project", None) or "", fx["pooled"])
        vp = coeffs.get("var_plan_per_project", {}).get(getattr(opts, "project", None) or "", coeffs["var_plan"])
        var = max(0.0, vp["w0"] + vp["w_new"] * e["n_new"] + vp["w_edited"] * e["n_edited"])
        e["proj_fixed"], e["proj_var"] = int(fixed), int(var)
        e["proj_first_edit"] = int(fixed)
        e["proj_peak"] = int(fixed + var)
        e["peak_model"] = "fixed + variable (v2)"
    elif coeffs:
        lm = coeffs["lines_model"]
        lines = max(0.0, lm["f0"] + lm["f1"] * e["n_new"] + lm["f2"] * e["n_edited"])
        e["proj_lines_added"] = int(lines)
        e["proj_first_edit"] = int(coeffs["a"] * e["intake"])
        e["proj_peak"] = int(coeffs["b"] + coeffs["c"] * e["intake"] + coeffs["d"] * lines + coeffs["e"] * e["n_new"])
        e["peak_model"] = "calibrated"
    else:
        e["proj_first_edit"] = None
        e["proj_peak"] = e["intake"] + opts.per_new * e["n_new"] + opts.per_edited * e["n_edited"]
        e["proj_fixed"], e["proj_var"] = e["intake"], e["proj_peak"] - e["intake"]
        e["peak_model"] = "default (intake + %d/new + %d/edited)" % (opts.per_new, opts.per_edited)


def read_tokens(paths, tree, cap):
    """Tokens an owner would read: data files excluded, each file capped (Read's default window)."""
    total = 0
    for p in paths:
        if p.endswith("/"):
            total += read_tokens([x for x in tree if x.startswith(p)], tree, cap)
        elif not UNREAD.search(p):
            total += min(cap, tok(tree.get(p, 0)))
    return total


def nominal_tokens(tree, cap):
    """Size assumed for a file the plan creates before it exists: the median source file at the commit."""
    sizes = sorted(tok(n) for p, n in tree.items() if p.endswith(SOURCE_EXT) and "node_modules/" not in p)
    return min(cap, sizes[len(sizes) // 2]) if sizes else 2000


def estimate(repo, commit, chunk, packer, opts, coeffs=None, ctx=None):
    """ctx (optional, from plan_context): shared = declared shared lists; created = path -> ids of the
    plan's chunks that create or stub it; nominal = tokens assumed for a file the plan creates."""
    tree = repo.tree(commit)
    graph = ImportGraph(repo, commit)
    ctx = ctx or {}
    shared, created = ctx.get("shared", ()), ctx.get("created", {})
    nominal = ctx.get("nominal") or nominal_tokens(tree, opts.file_cap)
    notes = []
    stubs, shared_hit = [], []
    if chunk["structured"]:
        new = list(dict.fromkeys(chunk["creates"]))
        stubs = [s["path"] for s in chunk["stubs"] if s["path"] not in new]
        shared_hit = [p for p in dict.fromkeys(chunk["changes"] + chunk["shared"])
                      if p in chunk["shared"] or is_shared(p, shared)]
        edited = [p for p in dict.fromkeys(chunk["changes"]) if p not in shared_hit and p not in stubs]
    else:
        listed, rn = resolve_listed(chunk["files_raw"], tree)
        notes += rn
        new = [p for p in listed if p not in tree and not (p.endswith("/") and any(x.startswith(p) for x in tree))]
        edited = [p for p in listed if p not in new]
    # A Changes path the plan creates earlier is not at the commit yet: count it at the nominal size.
    planned = [p for p in edited if p not in tree and p in created]
    edited_tok = read_tokens([p for p in edited if p not in planned], tree, opts.file_cap) + nominal * len(planned)
    listed_set = set(new) | set(edited) | set(stubs)
    neigh = set()
    for p in edited:
        if p in tree:
            neigh.update(graph.imports(p))
    neigh -= listed_set
    neigh_tok = read_tokens(sorted(neigh), tree, opts.file_cap)
    # Interfaces count at whole-file size, uncapped (an upper bound); a partial citation 20% of it;
    # a surface a chunk of the plan defines, a fixed small cost.
    per_file, n_refs = {}, 0
    for i in chunk["interfaces"]:
        if not i["file"]:
            n_refs += 1 if i["refs"] else 0
            continue
        if i["file"] in listed_set:
            continue
        t = tok(tree[i["file"]]) if i["file"] in tree else (nominal if i["file"] in created else 0)
        if i["partial"]:
            t = max(PARTIAL_MIN, int(PARTIAL_SHARE * t))
        per_file[i["file"]] = max(per_file.get(i["file"], 0), t)
    iface_files = list(per_file)
    iface_tok = sum(per_file.values()) + IFACE_REF_TOK * n_refs + SHARED_TOK * len(shared_hit)
    nbytes, pnote = packer.pack(commit, chunk["id"]) if packer else (None, "pack skipped")
    if pnote:
        notes.append(pnote)
    pack_tok = tok(nbytes) if nbytes is not None else 0
    # With declared Interfaces the owner is told what to read: they replace the guessed neighbours.
    reads = iface_tok if chunk["has_interfaces"] else neigh_tok
    e = dict(id=chunk["id"], wave=chunk["wave"], commit=commit[:10], structured=chunk["structured"],
             new=new, edited=edited, n_new=len(new), n_edited=len(edited), edited_tokens=edited_tok,
             stubs=stubs, n_stubs=len(stubs), shared=shared_hit, planned_changes=planned,
             neighbours=sorted(neigh), neighbour_tokens=neigh_tok,
             interfaces=iface_files, interface_tokens=iface_tok,
             interface_tokens_upper_bound=bool(chunk["has_interfaces"]),
             pack_tokens=pack_tok, n_spec=len(chunk["spec_sections"]), n_design_docs=len(chunk["design"]),
             n_design_pieces=sum(max(1, len(v)) for v in chunk["design"].values()),
             n_atoms=len(chunk["atoms"]), base=opts.base,
             intake=opts.base + pack_tok + edited_tok + reads, notes=notes)
    project(e, coeffs, opts)
    if stubs:   # a stub is written once and is a few lines: a fixed light cost, not a new file
        e["proj_peak"] += STUB_TOK * len(stubs)
        if e.get("proj_var") is not None:
            e["proj_var"] += STUB_TOK * len(stubs)
    flags = []
    if e["n_new"] > opts.max_new:
        flags.append("new>%d" % opts.max_new)
    if e["n_new"] + e["n_edited"] > opts.max_listed:
        flags.append("listed>%d" % opts.max_listed)
    if e["intake"] > opts.max_intake:
        flags.append("intake>%s" % k(opts.max_intake))
    if e["proj_peak"] > opts.budget:
        flags.append("peak>budget")
    elif e["proj_peak"] > getattr(opts, "split_peak", DEFAULTS["split_peak"]):
        flags.append("peak>%s: split" % k(opts.split_peak))
    e["flags"] = flags
    return e


# --------------------------------------------------------------------------- lanes

def pair_overlap(a, b, ea, eb):
    fa, fb = set(ea["new"]) | set(ea["edited"]), set(eb["new"]) | set(eb["edited"])
    na, nb = set(ea["neighbours"]) | fa, set(eb["neighbours"]) | fb
    shared_files = sorted(fa & fb)
    shared_reads = sorted((na & nb) - set(shared_files))
    shared_spec = sorted(set(a["spec_sections"]) & set(b["spec_sections"]))
    shared_design = sorted(set(a["design"]) & set(b["design"]))
    score = 3 * len(shared_files) + len(shared_reads) + 2 * len(shared_spec) + 2 * len(shared_design)
    return score, dict(files=shared_files, reads=shared_reads, spec=shared_spec, design=shared_design)


def topo_order(ids, chunks_by_id):
    ids = list(ids)
    out, seen = [], set()

    def visit(i, stack=()):
        if i in seen or i in stack:
            return
        for d in chunks_by_id[i]["depends"]:
            if d in ids:
                visit(d, stack + (i,))
        seen.add(i)
        out.append(i)
    for i in sorted(ids, key=idkey):
        visit(i)
    return out


def idkey(cid):
    m = re.match(r"(\d+)(.*)", cid)
    return (int(m.group(1)), m.group(2)) if m else (10 ** 6, cid)


def lane_cost(order, ests, carry):
    """Projected peak of one owner running `order`. carry None: sum of the chunks' peaks (v1 rule).
    Otherwise the fixed cost is paid once and chunk k peaks at fixed + var_k + carry * (earlier vars)."""
    if carry is None:
        return sum(ests[i]["proj_peak"] for i in order)
    fixed = max(ests[i]["proj_fixed"] for i in order)
    best, earlier = 0, 0.0
    for i in order:
        best = max(best, fixed + ests[i]["proj_var"] + carry * earlier)
        earlier += ests[i]["proj_var"]
    return int(best)


def suggest_lanes(chunks, ests, budget, carry=None):
    by_id = {c["id"]: c for c in chunks}
    waves = {}
    for c in chunks:
        if c["id"] in ests:
            waves.setdefault(c["wave"], []).append(c["id"])
    result = []
    for w in sorted(waves, key=lambda x: (x is None, x)):
        ids = waves[w]
        pairs = []
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                s, why = pair_overlap(by_id[a], by_id[b], ests[a], ests[b])
                if s > 0:
                    pairs.append((s, a, b, why))
        pairs.sort(key=lambda x: (-x[0], idkey(x[1]), idkey(x[2])))
        lane_of = {i: [i] for i in ids}
        rejected = []
        for s, a, b, why in pairs:
            la, lb = lane_of[a], lane_of[b]
            if la is lb:
                continue
            merged = la + lb
            total = lane_cost(topo_order(merged, by_id), ests, carry)
            if total > budget:
                rejected.append(dict(pair=[a, b], score=s, projected_peak_sum=total, **why))
                continue
            for i in merged:
                lane_of[i] = merged
        lanes, seen = [], set()
        for i in ids:
            if id(lane_of[i]) in seen:
                continue
            seen.add(id(lane_of[i]))
            lanes.append(lane_of[i])
        out = []
        for lane in lanes:
            order = topo_order(lane, by_id)
            total = lane_cost(order, ests, carry)
            just = []
            for x in range(len(order)):
                for y in range(x + 1, len(order)):
                    s, why = pair_overlap(by_id[order[x]], by_id[order[y]], ests[order[x]], ests[order[y]])
                    if s > 0:
                        just.append(dict(pair=[order[x], order[y]], score=s, **why))
            out.append(dict(chunks=order, projected_peak_sum=total, why=just))
        result.append(dict(wave=w, lanes=out, rejected_over_budget=rejected[:3]))
    return result


# --------------------------------------------------------------------------- check

def plan_context(chunks, text, tree, opts):
    """Plan-wide facts estimate and check need: shared lists, files the plan creates, nominal size."""
    shared = shared_lists(text)
    for c in chunks:
        for p in c.get("shared", []):
            if p not in shared:
                shared.append(p)
    created = {}
    for c in chunks:
        if c["structured"]:
            for p in c["creates"] + [s["path"] for s in c["stubs"]]:
                created.setdefault(p, []).append(c["id"])
    return dict(shared=shared, created=created, nominal=nominal_tokens(tree, opts.file_cap))


def structured_check(chunks, ests, tree, budget, carry=None, ctx=None):
    """Issues in the structured fields. Dropped chunks are left out by the caller."""
    ctx = ctx or {}
    shared, created = ctx.get("shared", ()), ctx.get("created", {})
    issues = []
    by_id = {c["id"]: c for c in chunks}
    deps = transitive_deps({c["id"]: [d for d in c["depends"] if d in by_id] for c in chunks})

    def lane_of(c):
        return c["lane"]["id"] if c["lane"] else "solo-" + c["id"]

    def before(x, y):
        """x is merged before y starts: a dependency, an earlier wave, or earlier in the same lane."""
        a, b = by_id[x], by_id[y]
        if x in deps.get(y, ()):
            return True
        if a["wave"] is not None and b["wave"] is not None and a["wave"] < b["wave"]:
            return True
        return bool(a["lane"] and b["lane"] and a["lane"]["id"] == b["lane"]["id"] and a["lane"]["pos"] < b["lane"]["pos"])

    any_struct = False
    for c in chunks:
        if not c["structured"]:
            continue
        any_struct = True
        for p in c["creates"]:
            if p in tree:
                issues.append("chunk %s: Creates `%s` already exists at the commit" % (c["id"], p))
        for p in c["changes"]:
            if p in tree or p in c["creates"] or is_shared(p, shared):
                continue
            makers = [x for x in created.get(p, []) if x != c["id"]]
            if not makers:
                issues.append("chunk %s: Changes `%s` does not exist at the commit and no chunk creates it"
                              % (c["id"], p))
            elif not any(before(x, c["id"]) for x in makers):
                issues.append("chunk %s: Changes `%s`, created by chunk %s, which is not ordered before it "
                              "(no dependency, earlier wave or earlier lane position)" % (c["id"], p, ", ".join(makers)))
        for s in c["stubs"]:
            for f in s["filled_by"]:
                if f not in by_id:
                    issues.append("chunk %s: stub `%s` is filled by chunk %s, not in the plan" % (c["id"], s["path"], f))
                elif s["path"] not in (by_id[f].get("changes") or []) + (by_id[f].get("creates") or []):
                    issues.append("chunk %s: stub `%s` is filled by chunk %s, whose Changes do not list it"
                                  % (c["id"], s["path"], f))
    for c in chunks:
        for i in c["interfaces"]:
            if i["file"]:
                if i["file"] not in tree and i["file"] not in c.get("creates", []) and i["file"] not in created:
                    issues.append("chunk %s: Interfaces file `%s` does not exist and no chunk creates it"
                                  % (c["id"], i["file"]))
            else:
                missing = [r for r in i["refs"] if r not in by_id]
                if missing:
                    issues.append("chunk %s: Interfaces `%s` names chunk %s, not in the plan (or dropped)"
                                  % (c["id"], i["surface"], ", ".join(missing)))

    # Same file in one wave: same lane, or a later wave. Two chunks in parallel lanes of one wave
    # changing (or creating) one non-shared file is a conflict; a chunk that depends on the other
    # (directly or not) starts after its merge, so the pair is not parallel.
    def touched(c):
        if c["structured"]:
            fs = set(c["changes"]) | set(c["creates"]) | {s["path"] for s in c["stubs"]}
        else:
            fs = set(ests.get(c["id"], {}).get("edited", []))
        return {p for p in fs if p not in c.get("shared", []) and not is_shared(p, shared)}

    def shared_source(c):
        """Declared-shared source files (tests aside) the chunk changes: shared lists that may hide an order."""
        fs = set(c["changes"]) | set(c.get("shared", [])) if c["structured"] else set()
        return {p for p in fs if p.endswith(SOURCE_EXT) and not TEST_RX.search(p)
                and (p in c.get("shared", []) or is_shared(p, shared))}
    waves = {}
    for c in chunks:
        waves.setdefault(c["wave"], []).append(c)
    for w, cs in waves.items():
        for i, a in enumerate(cs):
            for b in cs[i + 1:]:
                la, lb = lane_of(a), lane_of(b)
                if la == lb:
                    continue
                if not (a["lane"] or b["lane"] or (a["structured"] and b["structured"])):
                    continue
                if a["id"] in deps.get(b["id"], ()) or b["id"] in deps.get(a["id"], ()):
                    continue
                both = sorted(touched(a) & touched(b))
                if both:
                    issues.append("wave %s: chunks %s and %s change %s in parallel lanes (%s, %s): same lane "
                                  "or a later wave" % (w, a["id"], b["id"], ", ".join(both), la, lb))
                src = sorted(shared_source(a) & shared_source(b))
                if src:
                    issues.append("wave %s: chunks %s and %s both change %s, declared shared, in parallel lanes "
                                  "(%s, %s): a source file is a shared list only if the chunks just append to it; "
                                  "where its order matters (phase calls, a build sequence), same lane or a later "
                                  "wave; otherwise say in the deltas why it is append-only"
                                  % (w, a["id"], b["id"], ", ".join(src), la, lb))
    lanes = {}
    for c in chunks:
        if c["lane"]:
            lanes.setdefault(c["lane"]["id"], []).append(c)
    for lid, cs in sorted(lanes.items()):
        any_struct = True
        pos = {c["id"]: c["lane"]["pos"] for c in cs}
        ms = {c["lane"]["of"] for c in cs}
        if len(ms) > 1 or sorted(pos.values()) != list(range(1, len(cs) + 1)) or ms != {len(cs)}:
            issues.append("lane %s: positions %s do not run 1..%d (declared of %s)"
                          % (lid, sorted(pos.values()), len(cs), sorted(ms)))
        for c in cs:
            for d in c["depends"]:
                if d in pos and pos[d] >= pos[c["id"]]:
                    issues.append("lane %s: chunk %s (position %d) depends on chunk %s (position %d)"
                                  % (lid, c["id"], pos[c["id"]], d, pos[d]))
        order = [c["id"] for c in sorted(cs, key=lambda c: c["lane"]["pos"]) if c["id"] in ests]
        total = lane_cost(order, ests, carry) if order else 0
        if total > budget:
            issues.append("lane %s: projected lane peak %s passes the budget %s" % (lid, k(total), k(budget)))
    return any_struct, issues


# --------------------------------------------------------------------------- transcripts

EDIT_TOOLS = ("Edit", "Write", "NotebookEdit", "MultiEdit")
BASH_EDIT = [re.compile(r"\bfedit\s+(?:-\S+\s+)*([^\s<|;&]+)"),
             re.compile(r"\bcat\s+>>?\s*([^\s<|;&]+)"),
             re.compile(r"\bcat\s*<<-?\s*['\"]?\w+['\"]?\s*>>?\s*([^\s|;&]+)"),
             re.compile(r"\btee\s+(?:-a\s+)?([^\s|;&>]+)")]


def scratch_target(path):
    path = path.strip("'\"")
    return path.startswith("/tmp") or path.startswith("/dev/") or "scratchpad" in path


def edit_in_block(block):
    if block.get("type") != "tool_use":
        return False
    name, inp = block.get("name"), block.get("input") or {}
    if name in EDIT_TOOLS:
        target = inp.get("file_path") or inp.get("notebook_path") or ""
        return not scratch_target(target)
    if name == "Bash":
        cmd = inp.get("command") or ""
        for line in cmd.split("\n"):
            for rx in BASH_EDIT:
                for m in rx.finditer(line):
                    if not scratch_target(m.group(1)):
                        return True
    return False


def parse_ts(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


RELEASE_RX = re.compile(r"(v\d+(?:\.\d+)*|split)\b,?\s+wave\s+(\d+)")
RESUME_RX = re.compile(r"resum|finishing|second owner|third owner|fresh owner", re.I)
ANALYSIS_VERSION = 3


def norm_release(r):
    r = (r or "").lower()
    while r.endswith(".0"):
        r = r[:-2]
    return r


def first_prompt(path, max_lines=80):
    with open(path) as fh:
        for i, line in enumerate(fh):
            if i >= max_lines:
                break
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("type") == "user" and not r.get("isMeta"):
                c = (r.get("message") or {}).get("content")
                if isinstance(c, list):
                    c = " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                return c or ""
    return ""


def map_prompt(prompt):
    """Chunk id, release, wave, half and kind from an owner's first prompt (or the brief file it names)."""
    head = prompt[:600]
    first = prompt.split("\n", 1)[0]
    if not first.startswith("Chunk mode"):
        m = re.search(r"(/[^\s`'\"]+?\.(?:txt|md))", head)
        if not m or not os.path.exists(m.group(1)):
            return None
        with open(m.group(1)) as fh:
            line = fh.readline()
        if not line.startswith("Chunk mode"):
            return None
        first, head = line, line + head
    cm = re.search(r"\bchunk\s+(\d+[a-z]?)\b", first)
    rv = RELEASE_RX.findall(first)
    if not cm or not rv:
        return None
    cid = cm.group(1)
    tail = first[first.rfind(rv[-1][0]):]
    hm = re.search(r"\b(\d+[a-z])\b", tail)
    half = cid if re.search(r"[a-z]$", cid) else (hm.group(1) if hm else None)
    return dict(id=cid, release=rv[-1][0], wave=int(rv[-1][1]), half=half,
                kind="resume" if RESUME_RX.search(head) else "build")


def scan_owners(dirs, cache):
    """Chunk owners (coding-leader subagents, or top-level sessions opened in chunk mode) under dirs.
    A transcript file name seen twice (a copy) is read once."""
    idx = cache.setdefault("index", {})
    seen, owners, unmapped = set(), [], []
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(os.path.expanduser(d), "**", "*.jsonl"), recursive=True)):
            b = os.path.basename(f)
            if b in seen:
                continue
            seen.add(b)
            st = os.stat(f)
            key = "%s|%d|%d" % (f, st.st_size, int(st.st_mtime))
            if key not in idx:
                meta = f[:-len(".jsonl")] + ".meta.json"
                atype = None
                if os.path.exists(meta):
                    try:
                        atype = json.load(open(meta)).get("agentType")
                    except (OSError, ValueError):
                        atype = "?"
                ent = dict(path=f, agent_type=atype, owner=None, prompt=None)
                if atype in ("coding-leader", "chunk-builder", None):
                    prompt = first_prompt(f)
                    mp = map_prompt(prompt) if prompt else None
                    ent["owner"] = mp
                    if atype in ("coding-leader", "chunk-builder") and not mp:
                        ent["prompt"] = " ".join(prompt.split())[:90]
                idx[key] = ent
            ent = idx[key]
            if ent["owner"]:
                owners.append(dict(ent["owner"], path=f, agent=b[:-len(".jsonl")].replace("agent-", "")))
            elif ent.get("prompt"):
                unmapped.append(dict(agent=b[:-len(".jsonl")].replace("agent-", ""), prompt=ent["prompt"]))
    return owners, unmapped


# ---- intake anatomy: what entered the context before the first edit

READ_VERBS = {"cat", "sed", "head", "tail", "nl", "awk", "less", "bat", "jq", "yq", "diff"}
SEARCH_VERBS = {"grep", "rg", "find", "ls", "tree", "wc", "fd", "egrep", "stat", "file"}
DOCGET_SPEC = {"spec", "section", "decision", "question", "intent", "atom", "ui"}
TASK_TOOLS = {"TaskCreate", "TaskUpdate", "TaskList", "TaskGet", "TodoWrite", "EnterPlanMode", "ExitPlanMode"}


def content_bytes(content):
    if isinstance(content, str):
        return len(content.encode("utf-8", "replace"))
    n = 0
    for x in content or []:
        if not isinstance(x, dict):
            continue
        if x.get("type") == "text":
            n += len((x.get("text") or "").encode("utf-8", "replace"))
        elif x.get("type") == "image":
            n += 6400  # an image is about 1.6k tokens
        else:
            n += len(json.dumps(x))
    return n


def norm_path(p, work, base=None):
    """Repo-relative paths become '@rel'; anything else stays absolute."""
    p = p.strip("'\"`,;")
    if p.startswith("~"):
        p = os.path.expanduser(p)
    if not p.startswith("/"):
        if base and base.startswith(("/", "~")):
            p = os.path.normpath(os.path.join(os.path.expanduser(base), p))
        else:
            return "@" + os.path.normpath(os.path.join(base or "", p))
    m = re.match(r"^/home/[^/]+/work/%s(?:-wt/[^/]+|[^/]*)/(.*)$" % re.escape(work), p)
    return "@" + m.group(1) if m else p


def pathish(a):
    if a.startswith("-") or any(ch in a for ch in "^$*{}()[]|\\=<>"):
        return False
    return "/" in a or bool(re.match(r"^[\w.-]+\.[A-Za-z]{1,5}$", a))


def classify_call(name, inp, work):
    """Raw kind of a tool call's result, with the paths it read."""
    inp = inp or {}
    if name == "Read":
        return "read", [norm_path(inp.get("file_path") or "", work)]
    if name in ("Grep", "Glob"):
        return "search", []
    if name == "Skill":
        return "refs", []
    if name in ("Agent", "Task"):
        return "sub", []
    if name in TASK_TOOLS:
        return "harness", []
    if name != "Bash":
        return "other", []
    cmd = inp.get("command") or ""
    base = None
    for seg in re.split(r"\s*(?:&&|\|\||;|\n)\s*", cmd):
        seg = seg.strip()
        if not seg or seg.startswith("#"):
            continue
        if seg.startswith("cd "):
            base = seg[3:].strip().strip("'\"")
            continue
        part = seg.split("|")[0]
        try:
            toks = shlex.split(part)
        except ValueError:
            toks = part.split()
        while toks and (re.match(r"^\w+=", toks[0]) or toks[0] in ("rtk", "command", "env", "time")):
            toks = toks[1:]
        if toks and toks[0] == "timeout":
            toks = toks[2:]
        if not toks or toks[0] in ("export", "set", "echo", "printf", "true", "mkdir", "source"):
            continue
        verb, args = os.path.basename(toks[0]), toks[1:]
        if verb == "doc-get":
            pos, skip = [], False
            for a in args:
                if skip:
                    skip = False
                elif a in ("-C", "--plan", "--release", "--spec", "--max-bytes", "-f", "--field"):
                    skip = True
                elif not a.startswith("-"):
                    pos.append(a)
            sub = pos[0] if pos else ""
            if sub == "pack":
                return "pack", []
            if sub == "chunk":
                return "plan", []
            if sub in DOCGET_SPEC:
                return "specdoc_dg", []
            return "docget", []
        if verb in READ_VERBS:
            return "read", [norm_path(a, work, base) for a in args if pathish(a)]
        if verb == "git":
            sub = args[0] if args else ""
            if sub == "show":
                paths = [a.split(":", 1)[1] for a in args if re.match(r"^[\w^~./-]*:[\w./-]+$", a)]
                if paths:
                    return "read", ["@" + p for p in paths]
            if sub in ("grep", "ls-files", "ls-tree"):
                return "search", []
            return "cmd", []
        if verb in SEARCH_VERBS:
            return "search", []
        return "cmd", []
    return "cmd", []


def analyze_owner(path, work, cache):
    """Metrics of one owner transcript and the pieces of context it took in before its first edit."""
    st = os.stat(path)
    key = "%s|%d|%d|%s|v%d" % (path, st.st_size, int(st.st_mtime), work, ANALYSIS_VERSION)
    store = cache.setdefault("owners", {})
    if key in store:
        return store[key]
    turns, order = {}, []
    first_ts = last_ts = None
    boundaries, pre_tokens = 0, []
    calls = {}
    pieces = []          # [kind, paths, bytes, mid]
    commits = []         # [mid, command]
    started = done = False
    edit_mid = None
    prompt_bytes = 0
    with open(path) as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            t = r.get("type")
            ts = parse_ts(r.get("timestamp"))
            if ts:
                first_ts = first_ts or ts
                last_ts = ts
            if t == "system" and (r.get("subtype") == "compact_boundary"
                                  or "compact" in str(r.get("content", "")).lower()):
                boundaries += 1
                pt = (r.get("compactMetadata") or {}).get("preTokens")
                if pt:
                    pre_tokens.append(pt)
            if t == "assistant":
                msg = r.get("message") or {}
                mid = msg.get("id")
                if not mid:
                    continue
                started = True
                if mid not in turns:
                    turns[mid] = dict(usage=None, edit=False)
                    order.append(mid)
                if msg.get("usage"):
                    turns[mid]["usage"] = msg["usage"]
                for b in msg.get("content") or []:
                    if not isinstance(b, dict) or b.get("type") != "tool_use":
                        continue
                    calls[b.get("id")] = (b.get("name"), b.get("input"))
                    if edit_in_block(b):
                        turns[mid]["edit"] = True
                        if not done:
                            done, edit_mid = True, mid
                    if not done:
                        pieces.append(["toolin", [], len(json.dumps(b.get("input") or {})), mid])
                    if b.get("name") == "Bash" and "git commit" in ((b.get("input") or {}).get("command") or ""):
                        commits.append([mid, b["input"]["command"][:240]])
            elif t == "user":
                c = (r.get("message") or {}).get("content")
                if not started:
                    if not r.get("isMeta") and not prompt_bytes:
                        prompt_bytes = content_bytes(c)
                    continue
                if done:
                    continue
                if isinstance(c, list):
                    for b in c:
                        if isinstance(b, dict) and b.get("type") == "tool_result":
                            name, inp = calls.get(b.get("tool_use_id"), (None, None))
                            kind, paths = classify_call(name, inp, work)
                            pieces.append([kind, paths, content_bytes(b.get("content")), None])
                        elif isinstance(b, dict) and b.get("type") == "text":
                            pieces.append(["harness", [], len((b.get("text") or "").encode()), None])
                elif isinstance(c, str):
                    pieces.append(["harness", [], len(c.encode()), None])
            elif t == "attachment" and started and not done:
                n = sum(len(str(x.get("content", ""))) for x in (r.get("rendered") or []) if isinstance(x, dict))
                pieces.append(["harness", [], n, None])
    ctx, first_edit, cache_reads, output, out_before = [], None, 0, 0, 0
    fe_idx = None
    reached = False
    for mid in order:
        u = turns[mid]["usage"] or {}
        c = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + \
            (u.get("cache_creation_input_tokens") or 0)
        ctx.append(c)
        cache_reads += u.get("cache_read_input_tokens") or 0
        output += u.get("output_tokens") or 0
        if mid == edit_mid:
            reached = True
        if not reached:
            out_before += u.get("output_tokens") or 0
        if first_edit is None and turns[mid]["edit"]:
            first_edit, fe_idx = c, len(ctx) - 1
    pieces = [p[:3] for p in pieces if p[3] is None or p[3] != edit_mid]
    mid_index = {m: i for i, m in enumerate(order)}
    drops = sum(1 for i in range(1, len(ctx)) if ctx[i] < 0.5 * ctx[i - 1] and ctx[i - 1] - ctx[i] > 40000)
    res = dict(turns=len(order), first_edit_context=first_edit, first_edit_index=fe_idx,
               peak_context=max(ctx + pre_tokens) if ctx else None,
               baseline=ctx[0] if ctx else None, prompt_tokens=tok(prompt_bytes),
               cache_reads=cache_reads, output=output, output_before_edit=out_before,
               compaction_boundaries=boundaries, compaction_drops=drops, compactions=max(boundaries, drops),
               wall_seconds=(last_ts - first_ts).total_seconds() if first_ts and last_ts else None,
               start=first_ts.isoformat() if first_ts else None,
               pieces=pieces if first_edit is not None else [],
               ctx=ctx, commits=[[mid_index.get(m, -1), cmd] for m, cmd in commits])
    store[key] = res
    return res


INTAKE_CLASSES = [
    ("brief", "brief"), ("refs", "dev_team refs/skills"), ("plan", "plan"), ("pack", "doc-get pack"),
    ("docget", "doc-get other"), ("specdoc", "spec/design/intent"), ("listed", "code listed"),
    ("same", "code unlisted, same area"), ("otherarea", "code unlisted, other area"), ("tests", "tests"),
    ("files", "other files"), ("search", "search (grep/ls/find)"), ("cmd", "command output (git, builds)"),
    ("sub", "subagent reports"), ("harness", "harness: listings, reminders, tasks"), ("toolin", "own tool inputs"),
    ("out", "own thinking+text"),
]
TEST_RX = re.compile(r"(_test\.(?:go|py)|\.(?:spec|test)\.[jt]sx?|(^|/)tests?/|(^|/)test_[^/]*\.py)$|(^|/)tests?/")
CODE_EXT = SOURCE_EXT + (".sh", ".css", ".html", ".sql", ".mjs", ".cjs")


def area_of(rel):
    parts = rel.split("/")
    if parts[0] in ("src", "tools") and len(parts) > 2:
        return "/".join(parts[:2])
    return parts[0]


def chunk_listing(chunk):
    files = [p.rstrip(",.;") for p in chunk["files_raw"]]
    return dict(full=set(f for f in files if "/" in f and not f.endswith("/")),
                dirs=[f for f in files if f.endswith("/")],
                bare=set(f for f in files if "/" not in f),
                areas=set(area_of(f) for f in files if "/" in f))


def classify_path(p, lst):
    base = os.path.basename(p)
    if not p.startswith("@"):
        if "/tool-results/" in p:
            return "cmd"
        if "brief" in base:
            return "brief"
        if "/dev_team" in p or "/.claude/" in p or "/.config/opencode" in p:
            return "refs"
        if base.startswith("pack") or "-pack" in base:
            return "pack"
        if "build-plan" in base:
            return "plan"
        return "files"
    rel = p[1:]
    if "build-plan" in base or "split-plan" in base:
        return "plan"
    if rel in lst["full"] or base in lst["bare"] or any(rel.startswith(d) for d in lst["dirs"]):
        return "listed"
    if rel.startswith(("specs/", "ui_ux/", "intent/", "docs/")) and rel.endswith(".md"):
        return "specdoc"
    if TEST_RX.search(rel):
        return "tests"
    if rel.endswith(CODE_EXT):
        return "same" if area_of(rel) in lst["areas"] else "otherarea"
    return "files"


def fit_bytes_per_token(owners):
    """Fit context growth (first edit - turn 1) = bytes / bpt + own output; returns bpt."""
    num = den = 0.0
    for a in owners:
        if a["first_edit_context"] is None or not a["pieces"]:
            continue
        b = sum(p[2] for p in a["pieces"])
        g = a["first_edit_context"] - a["baseline"] - a["output_before_edit"]
        num += b * b
        den += b * g
    return num / den if den > 0 else 4.0


def intake_breakdown(owner, chunk, bpt=4.0):
    """Tokens per intake class before the first edit, plus the paths read."""
    lst = chunk_listing(chunk)
    cls = dict((c, 0) for c, _ in INTAKE_CLASSES)
    paths = {}
    tool_in = 0
    for kind, ps, nbytes in owner["pieces"]:
        t = nbytes / bpt
        if kind == "toolin":
            tool_in += t
            cls["toolin"] += t
        elif kind == "read" and ps:
            for p in ps:
                c = classify_path(p, lst)
                cls[c] += t / len(ps)
                paths[p] = paths.get(p, 0) + t / len(ps)
        elif kind == "read":
            cls["cmd"] += t
        elif kind == "specdoc_dg":
            cls["specdoc"] += t
        elif kind in cls:
            cls[kind] += t
        else:
            cls["files"] += t
    cls["out"] = max(0.0, owner["output_before_edit"] - tool_in)
    explained = sum(cls.values())
    fe, base = owner["first_edit_context"], owner["baseline"]
    return dict(classes=cls, paths=paths, baseline=base, first_edit=fe, prompt=owner["prompt_tokens"] * 4.0 / bpt,
                unexplained=(fe - base - explained) if fe is not None and base is not None else None)


def chunk_actual(agents):
    agents = sorted(agents, key=lambda a: a["start"] or "")
    fe = next((a["first_edit_context"] for a in agents if a["first_edit_context"] is not None), None)
    peaks = [a["peak_context"] for a in agents if a["peak_context"]]
    var = sum(a["peak_context"] - a["first_edit_context"] for a in agents
              if a["first_edit_context"] is not None and a["peak_context"])
    return dict(agents=len(agents), turns=sum(a["turns"] for a in agents),
                first_edit_context=fe, first_edit_from_first_agent=agents[0]["first_edit_context"] is not None,
                peak_context=max(peaks) if peaks else None, variable=var,
                cache_reads=sum(a["cache_reads"] for a in agents), output=sum(a["output"] for a in agents),
                compactions=sum(a["compactions"] for a in agents),
                wall_seconds=sum(a["wall_seconds"] or 0 for a in agents))


# --------------------------------------------------------------------------- diffs

def merge_commits(repo, chunk, version):
    found = []
    for h in chunk["merges"]:
        try:
            found.append(repo.rev(h))
        except RuntimeError:
            pass
    if found:
        return found, "status line"
    if version:
        if repo._merges is None:
            repo._merges = [l.split("\t", 1) for l in
                            repo.git("log", "--merges", "--all", "--format=%H\t%s", check=False).splitlines() if "\t" in l]
        rv, cid = re.escape(version), re.escape(chunk["id"])
        rx = re.compile(r"\b%s-c%s[a-z]?-|\b%s[ -]chunk[ -]%s[a-z]?\b|\b%s-chunk-%s\b" % (rv, cid, rv, cid, rv, cid))
        hits = [h for h, s in repo._merges if rx.search(s)]
        if hits:
            return hits[-1:], "merge subject (fallback)"
    return [], "no merge found"


def diff_stats(repo, merges, chunk):
    added, modified, deleted, la, lr = set(), set(), set(), 0, 0
    binary = 0
    for m in merges:
        for line in repo.git("diff", "--name-status", "--no-renames", m + "^1", m).splitlines():
            st, _, p = line.partition("\t")
            (added if st.startswith("A") else deleted if st.startswith("D") else modified).add(p)
        for line in repo.git("diff", "--numstat", "--no-renames", m + "^1", m).splitlines():
            a, r, _ = line.split("\t", 2)
            if a == "-":
                binary += 1
                continue
            la += int(a)
            lr += int(r)
    touched = added | modified | deleted
    tests_added = sum(1 for p in added if TEST_RX.search(p))
    tree = repo.tree(merges[-1])
    listed, notes = resolve_listed(chunk["files_raw"], repo.tree(merges[0] + "^1"), also=tree)

    def hit(p):
        if p.endswith("/"):
            return any(t.startswith(p) for t in touched)
        return p in touched
    not_touched = [p for p in listed if not hit(p)]
    not_listed = sorted(t for t in touched if not any(t == p or (p.endswith("/") and t.startswith(p)) for p in listed))
    return dict(merges=[m[:7] for m in merges], files_added=len(added), files_modified=len(modified),
                files_deleted=len(deleted), files_touched=len(touched), tests_added=tests_added,
                n_listed=len(listed), n_listed_touched=len(listed) - len(not_touched),
                lines_added=la, lines_removed=lr, binary_files=binary,
                listed_not_touched=not_touched, touched_not_listed=not_listed, resolve_notes=notes)


# --------------------------------------------------------------------------- least squares

def solve(A, y):
    n = len(A[0])
    M = [[sum(r[i] * r[j] for r in A) for j in range(n)] + [sum(r[i] * v for r, v in zip(A, y))] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            return None
        M[col], M[piv] = M[piv], M[col]
        for r in range(n):
            if r != col:
                f = M[r][col] / M[col][col]
                M[r] = [x - f * z for x, z in zip(M[r], M[col])]
    return [M[i][n] / M[i][i] for i in range(n)]


def r2(y, pred):
    mean = sum(y) / len(y)
    sst = sum((v - mean) ** 2 for v in y)
    sse = sum((v - p) ** 2 for v, p in zip(y, pred))
    return 1 - sse / sst if sst else float("nan")


# --------------------------------------------------------------------------- helpers

def load_plan(repo, plan):
    plan = os.path.abspath(plan)
    text = open(plan).read()
    if plan.startswith(repo.path + os.sep):
        rel = os.path.relpath(plan, repo.path)
    else:
        m = re.search(r"(versions/v[\d.]+/[^/]+)$", plan)
        rel = os.path.join("specs", m.group(1)) if m else os.path.basename(plan)
    vm = re.search(r"/(v\d+\.\d+)/", "/" + rel)
    return text, rel, (vm.group(1) if vm else None)


def add_common(p):
    p.add_argument("--repo", required=True)
    p.add_argument("--json", action="store_true")


def add_est_opts(p):
    p.add_argument("--base", type=int, default=DEFAULTS["base"], help="system prompt + brief tokens (30000)")
    p.add_argument("--max-new", type=int, default=DEFAULTS["max_new"])
    p.add_argument("--max-listed", type=int, default=DEFAULTS["max_listed"])
    p.add_argument("--max-intake", type=int, default=DEFAULTS["max_intake"])
    p.add_argument("--split-peak", type=int, default=DEFAULTS["split_peak"],
                   help="projected chunk peak above which the chunk needs a split rule (350000)")
    p.add_argument("--budget", type=int, default=DEFAULTS["budget"], help="lane peak budget (280000)")
    p.add_argument("--per-new", type=int, default=DEFAULTS["per_new"])
    p.add_argument("--per-edited", type=int, default=DEFAULTS["per_edited"])
    p.add_argument("--file-cap", type=int, default=DEFAULTS["file_cap"],
                   help="max tokens counted per edited/neighbour file (25000)")


# --------------------------------------------------------------------------- commands

def cmd_plan(args):
    repo = Repo(args.repo)
    commit = repo.rev(args.at or "HEAD")
    text, rel, version = load_plan(repo, args.plan)
    every = parse_plan(text, rel)
    dropped = [c["id"] for c in every if c["dropped"]]
    chunks = [c for c in every if not c["dropped"]]
    ctx = plan_context(chunks, text, repo.tree(commit), args)
    coeffs = load_coeffs(args)
    v2 = bool(coeffs and coeffs.get("version") == 2)
    args.project = args.project or os.path.basename(repo.path)
    carry = None
    if v2:
        carry = args.carry if args.carry is not None else coeffs["carry"]["used"]
    ests = {}
    with PackRunner(repo, text, rel) as packer:
        for c in chunks:
            ests[c["id"]] = estimate(repo, commit, c, packer, args, coeffs, ctx)
            done = [m for m in c["merges"] if subprocess.run(
                ["git", "-C", repo.path, "merge-base", "--is-ancestor", m, commit], capture_output=True).returncode == 0]
            if done:
                ests[c["id"]]["already_merged"] = True
                ests[c["id"]]["flags"].insert(0, "ALREADY-MERGED")
    open_chunks = [c for c in chunks if not ests[c["id"]].get("already_merged")]
    lanes = suggest_lanes(open_chunks, ests, args.budget, carry)
    any_struct, issues = structured_check(chunks, ests, repo.tree(commit), args.budget, carry, ctx)
    if args.json:
        print(json.dumps(dict(plan=rel, commit=commit, coeffs=bool(coeffs), carry=carry, chunks=list(ests.values()),
                              dropped=dropped, shared_lists=ctx["shared"], lanes=lanes,
                              check=dict(structured=any_struct, issues=issues)), indent=1))
        return
    print("chunk-cost plan  %s  at %s  base %s  budget %s  peak model: %s"
          % (rel, commit[:10], k(args.base), k(args.budget),
             "calibrated (%s)" % args.coeffs if coeffs else "default"))
    if v2:
        fx = coeffs["fixed"]
        vpp = coeffs.get("var_plan_per_project", {})
        vp = vpp.get(args.project, coeffs["var_plan"])
        fixed = fx["per_project"].get(args.project, fx["pooled"])
        print("v2 model: first edit = fixed cost %s (%s measured mean); peak = fixed + variable, variable = "
              "%.0f + %.0f*new + %.0f*edited (%s plan-time fit, R2=%.2f, n=%d)."
              % (k(fixed), args.project if args.project in fx["per_project"] else "pooled",
                 vp["w0"], vp["w_new"], vp["w_edited"], args.project if args.project in vpp else "pooled",
                 vp["r2"], vp["n"]))
        print("lane rule: fixed paid once; chunk k peaks at fixed + var_k + carry * (earlier chunks' var); "
              "lane peak = the highest. carry = %.2f (%s)." % (carry, "--carry" if args.carry is not None
                                                               else coeffs["carry"]["source"]))
    elif coeffs:
        r = coeffs["r2"]
        print("calibration fit quality: first edit R2=%.2f, peak R2=%.2f, lines-added projection R2=%.2f (n=%d); "
              "treat projections as rough." % (r["first_edit"], r["peak"], r["lines"], coeffs["n"]["peak"]))
    print("tokens = bytes/4, each edited/neighbour file capped at %s, data files (.ndjson, lockfiles) not counted.\n"
          "intake = base + pack + edited + neighbours (Interfaces instead, when declared: whole files, an upper bound;\n"
          "a partial citation 20%% of the file, min %s; a surface a chunk defines %s; a shared list %s).\n"
          "A file the plan creates earlier counts %s (median source file); a stub %s, not a new file."
          % (k(args.file_cap), k(PARTIAL_MIN), k(IFACE_REF_TOK), k(SHARED_TOK), k(ctx["nominal"]), k(STUB_TOK)))
    if dropped:
        print("dropped (left out): chunk %s" % ", ".join(dropped))
    if ctx["shared"]:
        print("shared lists (no conflict, not counted as listed): %s" % ", ".join(ctx["shared"]))
    print()
    hdr = "%-5s %-2s %3s %3s %7s %5s %7s %7s %3s %3s %4s %3s %8s %8s %8s  %s" % (
        "chunk", "w", "new", "ed", "edited", "nbrs", "nbrTok", "pack", "sec", "dd", "dp", "at",
        "intake", "1stEdit", "peak", "flags")
    print(hdr)
    print("-" * len(hdr))
    for c in chunks:
        e = ests[c["id"]]
        reads = "%s%s" % (k(e["interface_tokens"]), "^") if c["has_interfaces"] else k(e["neighbour_tokens"])
        print("%-5s %-2s %3d %3d %7s %5d %7s %7s %3d %3d %4d %3d %8s %8s %8s  %s" % (
            e["id"], e["wave"] or "-", e["n_new"], e["n_edited"], k(e["edited_tokens"]), len(e["neighbours"]),
            reads, k(e["pack_tokens"]), e["n_spec"], e["n_design_docs"], e["n_design_pieces"], e["n_atoms"],
            k(e["intake"]), k(e["proj_first_edit"]), k(e["proj_peak"]), " ".join(e["flags"])))
    if any(e.get("already_merged") for e in ests.values()):
        print("ALREADY-MERGED: the chunk's merge commit is an ancestor of %s; its estimate is meaningless and it "
              "is left out of the lanes." % commit[:10])
    print("\ncolumns: new/ed = new/edited listed files; nbrs = one-hop imports of edited files (^ = Interfaces, "
          "upper bound); sec = spec sections; dd/dp = design docs/pieces; at = atoms.")
    notes = [(c["id"], n) for c in chunks for n in ests[c["id"]]["notes"]]
    if notes:
        print("\nparsing notes:")
        for cid, n in notes:
            print("  %s: %s" % (cid, n))
    print("\nlane candidates (per wave; greedy on shared files/sections/design docs; %s <= %s):"
          % ("projected lane peak" if carry is not None else "sum of projected peaks", k(args.budget)))
    for w in lanes:
        multi = [l for l in w["lanes"] if len(l["chunks"]) > 1]
        solo = [l["chunks"][0] for l in w["lanes"] if len(l["chunks"]) == 1]
        print("  wave %s:" % w["wave"])
        for l in multi:
            print("    lane %s  (lane peak %s)" % (" -> ".join(l["chunks"]), k(l["projected_peak_sum"])))
            for j in l["why"]:
                bits = []
                if j["files"]:
                    bits.append("files " + ", ".join(j["files"][:4]) + (" +%d" % (len(j["files"]) - 4) if len(j["files"]) > 4 else ""))
                if j["reads"]:
                    bits.append("%d shared reads" % len(j["reads"]))
                if j["spec"]:
                    bits.append("spec " + ", ".join("#" + s.split("-")[0] for s in j["spec"]))
                if j["design"]:
                    bits.append("design " + ", ".join(d.split("ui_ux/")[-1] for d in j["design"]))
                print("      %s+%s: %s" % (j["pair"][0], j["pair"][1], "; ".join(bits)))
        if solo:
            print("    alone: %s" % ", ".join(solo))
        for j in w["rejected_over_budget"]:
            print("    over budget: %s+%s (score %d, lane peak %s): %d shared files, %d shared reads, %d sections, "
                  "%d design docs" % (j["pair"][0], j["pair"][1], j["score"], k(j["projected_peak_sum"]),
                                      len(j["files"]), len(j["reads"]), len(j["spec"]), len(j["design"])))
    print("\ncheck (structured fields Creates/Changes/Interfaces/Lane):")
    if not any_struct:
        print("  no structured fields in this plan; nothing to check.")
    elif not issues:
        print("  no issues.")
    for i in issues:
        print("  - " + i)


def load_sample(args):
    """Projects to read: from --sample (JSON), or one project from --repo/--plan/--transcripts."""
    if getattr(args, "sample", None):
        root = os.path.dirname(os.path.abspath(args.sample))
        projects = json.load(open(args.sample))["projects"]
        for p in projects:
            p["repo"] = os.path.normpath(os.path.join(root, p["repo"]))
            p["transcripts"] = [t if t.startswith(("/", "~")) else os.path.join(root, t) for t in p["transcripts"]]
            p.setdefault("work", p["name"])
        if getattr(args, "project", None):
            projects = [p for p in projects if p["name"] == args.project]
        cache = os.path.join(root, "cache", "chunk-cost.json")
    else:
        if not (args.repo and args.plan and args.transcripts):
            raise SystemExit("give --sample, or --repo, --plan and --transcripts")
        repo = os.path.abspath(args.repo)
        plans = []
        for pl in args.plan:
            pl = os.path.abspath(pl)
            rel = os.path.relpath(pl, repo)
            vm = re.search(r"/(v\d+(?:\.\d+)*)/", "/" + rel)
            plans.append(dict(path=rel, release=vm.group(1) if vm else None))
        name = getattr(args, "name", None) or os.path.basename(repo)
        projects = [dict(name=name, work=name, repo=repo, transcripts=args.transcripts, plans=plans)]
        cache = os.path.join(os.path.dirname(repo), "cache", "chunk-cost.json")
    return projects, (getattr(args, "cache", None) or cache)


def open_cache(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


def save_cache(path, cache):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(cache, fh)
    os.replace(tmp, path)


def collect_project(proj, cache):
    """Per plan: chunks joined with their owners' transcripts and their merge diffs."""
    repo = Repo(proj["repo"])
    owners, unmapped = scan_owners(proj["transcripts"], cache)
    plans = []
    for pl in proj["plans"]:
        text = open(os.path.join(repo.path, pl["path"])).read()
        # doc_path: where the plan lived when it was run (an archived plan is packed from there)
        doc_path = pl.get("doc_path", pl["path"])
        chunks = parse_plan(text, doc_path)
        ids = {c["id"] for c in chunks}
        rel_owners = [o for o in owners if norm_release(o["release"]) == norm_release(pl["release"])]
        by_chunk, stray = {}, []
        for o in rel_owners:
            cid = o["id"] if o["id"] in ids else re.sub(r"[a-z]$", "", o["id"])
            if cid in ids:
                by_chunk.setdefault(cid, []).append(o)
            else:
                stray.append(o)
        rows = []
        for c in chunks:
            ags = []
            for o in by_chunk.get(c["id"], []):
                a = dict(analyze_owner(o["path"], proj["work"], cache))
                a.update(agent=o["agent"], kind=o["kind"], half=o["half"], owner_id=o["id"])
                ags.append(a)
            ags.sort(key=lambda a: a["start"] or "")
            merges, how = merge_commits(repo, c, pl["release"])
            diff = diff_stats(repo, merges, c) if merges else None
            rows.append(dict(id=c["id"], wave=c["wave"], chunk=c, agents=ags,
                             total=chunk_actual(ags) if ags else None, merge_source=how, diff=diff))
        n_own = sum(1 for r in rows if r["agents"])
        n_merge = sum(1 for r in rows if r["diff"])
        n_both = sum(1 for r in rows if r["agents"] and r["diff"])
        plans.append(dict(path=pl["path"], doc_path=doc_path, release=pl["release"], text=text, chunks=chunks, rows=rows,
                          stray=stray, counts=dict(chunks=len(chunks), owner=n_own, merge=n_merge, both=n_both)))
    return dict(name=proj["name"], repo=repo, plans=plans, unmapped=unmapped)


def collect(args):
    projects, cache_path = load_sample(args)
    cache = open_cache(cache_path)
    out = [collect_project(p, cache) for p in projects]
    save_cache(cache_path, cache)
    return out


def coverage_lines(proj):
    out = ["%-48s %6s %6s %6s %6s %s" % ("plan (%s)" % proj["name"], "chunks", "owner", "merge", "both",
                                          "owners not matched to a chunk")]
    for pl in proj["plans"]:
        c = pl["counts"]
        out.append("%-48s %6d %6d %6d %6d %s" % (pl["path"], c["chunks"], c["owner"], c["merge"], c["both"],
                                                 ", ".join(sorted({o["id"] for o in pl["stray"]}, key=idkey)) or "-"))
    return out


def cmd_actual(args):
    projects = collect(args)
    if args.json:
        print(json.dumps([dict(project=p["name"], plans=[dict(path=pl["path"], release=pl["release"],
                                                               counts=pl["counts"],
                                                               rows=[{k_: v for k_, v in r.items() if k_ != "chunk"}
                                                                     for r in pl["rows"]])
                                                          for pl in p["plans"]], unmapped=p["unmapped"])
                          for p in projects], default=str, indent=1))
        return
    for proj in projects:
        print("chunk-cost actual  project %s\n" % proj["name"])
        print("\n".join(coverage_lines(proj)))
        for pl in proj["plans"]:
            print("\n== %s (%s)" % (pl["path"], pl["release"]))
            hdr = "%-5s %-9s %-7s %5s %8s %8s %9s %7s %3s %6s" % (
                "chunk", "agent", "kind", "turns", "1stEdit", "peak", "cacheRd", "output", "cmp", "wall")
            print(hdr)
            print("-" * len(hdr))
            for r in pl["rows"]:
                if not r["agents"]:
                    print("%-5s %s" % (r["id"], "no owner transcript (not measured)"))
                for a in r["agents"]:
                    print("%-5s %-9s %-7s %5d %8s %8s %9s %7s %3d %5.0fm" % (
                        r["id"], a["agent"][:9], (a["half"] or "") + ("R" if a["kind"] == "resume" else ""),
                        a["turns"], k(a["first_edit_context"]), k(a["peak_context"]), k(a["cache_reads"]),
                        k(a["output"]), a["compactions"], (a["wall_seconds"] or 0) / 60))
                t = r["total"]
                if t and len(r["agents"]) > 1:
                    print("%-5s %-9s %-7s %5d %8s %8s %9s %7s %3d %5.0fm" % (
                        r["id"], "TOTAL", "", t["turns"], k(t["first_edit_context"]), k(t["peak_context"]),
                        k(t["cache_reads"]), k(t["output"]), t["compactions"], t["wall_seconds"] / 60))
                d = r["diff"]
                if d:
                    print("      diff %s (%s): +%d files, ~%d modified, -%d deleted, +%d/-%d lines; listed %d, "
                          "%d of them touched" % (",".join(d["merges"]), r["merge_source"], d["files_added"],
                                                  d["files_modified"], d["files_deleted"], d["lines_added"],
                                                  d["lines_removed"], d["n_listed"], d["n_listed_touched"]))
                    tnl = d["touched_not_listed"]
                    if tnl:
                        print("      touched, not listed (%d): %s%s" % (len(tnl), ", ".join(tnl[:6]),
                                                                       " ..." if len(tnl) > 6 else ""))
                else:
                    print("      diff: %s" % r["merge_source"])
        print("\nkind: a/b = split half, R = resumed; cmp = compactions (max of compact_boundary records and >50% "
              "context drops). first edit = first Edit/Write/NotebookEdit or Bash fedit/cat>/tee outside /tmp.")
        if proj["unmapped"]:
            print("coding-leaders not in chunk mode (release gates, fix rounds): %d" % len(proj["unmapped"]))


def owner_rows(projects, bpt):
    """Every owner with a first edit, with its intake breakdown."""
    rows = []
    for proj in projects:
        for pl in proj["plans"]:
            for r in pl["rows"]:
                for i, a in enumerate(r["agents"]):
                    if a["first_edit_context"] is None:
                        continue
                    b = intake_breakdown(a, r["chunk"], bpt)
                    rows.append(dict(project=proj["name"], release=pl["release"], id=r["id"], agent=a["agent"],
                                     kind=a["kind"], first_owner=(i == 0), **b))
    return rows


def intake_aggregate(rows, title):
    out = []
    if not rows:
        return ["%s: no owners" % title]
    n = len(rows)
    fe = sum(r["first_edit"] for r in rows) / n
    base = sum(r["baseline"] for r in rows) / n
    out.append("%s (n=%d): mean first-edit context %s; mean turn-1 baseline %s (%.0f%%), of which the first "
               "prompt %s" % (title, n, k(fe), k(base), 100.0 * base / fe, k(sum(r["prompt"] for r in rows) / n)))
    out.append("  %-36s %8s %8s %8s" % ("class", "mean", "share", "max"))
    for c, label in INTAKE_CLASSES:
        vals = [r["classes"][c] for r in rows]
        share = sum(v / r["first_edit"] for v, r in zip(vals, rows)) / n
        out.append("  %-36s %8s %7.1f%% %8s" % (label, k(sum(vals) / n), 100 * share, k(max(vals))))
    un = [r["unexplained"] for r in rows]
    out.append("  %-36s %8s %7.1f%% %8s" % ("unexplained (fe - base - sum)", k(sum(un) / n),
                                            100 * sum(u / r["first_edit"] for u, r in zip(un, rows)) / n,
                                            k(max(un, key=abs))))
    return out


def cmd_intake(args):
    projects = collect(args)
    owners = [a for p in projects for pl in p["plans"] for r in pl["rows"] for a in r["agents"]]
    bpt = args.bytes_per_token or fit_bytes_per_token(owners)
    rows = owner_rows(projects, bpt)
    if args.json:
        print(json.dumps(dict(bytes_per_token=bpt, rows=rows), indent=1))
        return
    short = dict(brief="brf", refs="ref", plan="pln", pack="pck", docget="dg", specdoc="spc", listed="lst",
                 same="sam", otherarea="oth", tests="tst", files="fil", search="srch", cmd="cmd", sub="sub",
                 harness="hrn", toolin="tin", out="out")
    for proj in projects:
        prow = [r for r in rows if r["project"] == proj["name"]]
        print("chunk-cost intake  project %s" % proj["name"])
        print("What entered each chunk owner's context before its first edit, from its transcript.")
        print("tokens = bytes / %.2f for tool results and inputs (%s: context growth before the first edit = "
              "bytes/bpt + own output,\nleast squares over the owners; bytes/4 left about 20%% unexplained). "
              "own thinking+text = output tokens before the first edit minus tool inputs.\n"
              "base = context at turn 1 (system prompt, tools, first prompt). unexpl = first edit - base - all "
              "classes.\n" % (bpt, "--bytes-per-token" if args.bytes_per_token else "fitted"))
        print("\n".join(coverage_lines(proj)))
        hdr = "%-6s %-5s %-8s %-4s %5s " % ("plan", "chunk", "agent", "kind", "base") + \
            " ".join("%4s" % short[c] for c, _ in INTAKE_CLASSES) + " %6s %6s" % ("unexpl", "1stE")
        print("\n" + hdr)
        print("-" * len(hdr))
        for r in prow:
            print("%-6s %-5s %-8s %-4s %5.0f " % (r["release"], r["id"], r["agent"][:8],
                                                  "R" if r["kind"] == "resume" else "B", r["baseline"] / 1000) +
                  " ".join("%4.0f" % (r["classes"][c] / 1000) for c, _ in INTAKE_CLASSES) +
                  " %6.0f %6.0f" % (r["unexplained"] / 1000, r["first_edit"] / 1000))
        print("(values in k tokens; kind B = first build, R = resumed owner)\n")
        print("legend: " + "; ".join("%s = %s" % (short[c], label) for c, label in INTAKE_CLASSES))
        print("area: first path segment (two under src/ and tools/); same area = an area of a listed file.\n")
        build = [r for r in prow if r["kind"] != "resume"]
        print("\n".join(intake_aggregate(build, "first-build owners")))
        print()
        print("\n".join(intake_aggregate([r for r in prow if r["kind"] == "resume"], "resumed owners")))
        tops = {}
        for r in build:
            for p, t in r["paths"].items():
                key = p if not p.startswith("@") else p[1:]
                if "/scratchpad/" in key or key.startswith("/tmp/"):
                    key = re.sub(r"^.*/", "<scratchpad>/", key)
                tops.setdefault(key, [0, 0])
                tops[key][0] += t
                tops[key][1] += 1
        print("\nmost-read files before the first edit (first-build owners; total tokens, owners reading it):")
        for p, (t, n) in sorted(tops.items(), key=lambda x: -x[1][0])[:15]:
            print("  %8s %3d  %s" % (k(t), n, p))
        print()
    if len(projects) > 1:
        print("== pooled over %s" % ", ".join(p["name"] for p in projects))
        print("\n".join(intake_aggregate([r for r in rows if r["kind"] != "resume"], "first-build owners")))
        print()
        print("\n".join(intake_aggregate([r for r in rows if r["kind"] == "resume"], "resumed owners")))


def fit_ols(X, y):
    sol = solve(X, y) if len(y) > len(X[0]) else None
    if not sol:
        return None, float("nan")
    return sol, r2(y, [sum(w * v for w, v in zip(sol, row)) for row in X])


def carry_measurements(projects):
    """Same-owner halves: after half a's commit, how much of its variable part is still in context."""
    same, resumes = [], []
    for proj in projects:
        for pl in proj["plans"]:
            for r in pl["rows"]:
                base_id = re.sub(r"[a-z]$", "", r["id"])
                for a in r["agents"]:
                    fe, fi, ctx = a["first_edit_context"], a["first_edit_index"], a["ctx"]
                    if fe is None:
                        continue
                    rx = re.compile(r"\b%s[a-z]\b" % re.escape(base_id))
                    for idx, cmd in a["commits"]:
                        if idx <= fi or idx >= len(ctx) - 3 or not rx.search(cmd) or "WIP" in cmd:
                            continue
                        var_a = ctx[idx] - fe
                        if var_a < 20000:
                            continue
                        after = min(ctx[idx + 1:idx + 4])
                        same.append(dict(project=proj["name"], release=pl["release"], id=r["id"], agent=a["agent"],
                                         var_a=var_a, carry=(after - fe) / var_a,
                                         rest=max(ctx[idx:]) - ctx[idx]))
                        break
                if len(r["agents"]) > 1 and r["agents"][0]["first_edit_context"]:
                    first = r["agents"][0]
                    for a in r["agents"][1:]:
                        if a["first_edit_context"]:
                            resumes.append(dict(project=proj["name"], release=pl["release"], id=r["id"],
                                                first_fixed=first["first_edit_context"],
                                                resume_fixed=a["first_edit_context"]))
    return same, resumes


def median(xs):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2.0


def cmd_calibrate(args):
    projects = collect(args)
    out = ["chunk-cost calibrate  projects: %s  base %s" % (", ".join(p["name"] for p in projects), k(args.base)),
           "fixed = context at the first owner's first edit; variable = sum over the chunk's owners of "
           "(peak - first edit).",
           "estimate taken at the chunk's first merge's first parent. Sample: chunks with an owner and a merge.\n"]
    for proj in projects:
        out += coverage_lines(proj)
    points = []
    for proj in projects:
        for pl in proj["plans"]:
            todo = [r for r in pl["rows"] if r["total"] and r["diff"] and r["total"]["first_edit_context"]]
            if not todo:
                continue
            with PackRunner(proj["repo"], pl["text"], pl["doc_path"]) as packer:
                for r in todo:
                    start = proj["repo"].rev(r["diff"]["merges"][0] + "^1")
                    e = estimate(proj["repo"], start, r["chunk"], packer, args)
                    t, d = r["total"], r["diff"]
                    points.append(dict(project=proj["name"], release=pl["release"], id=r["id"], est=e,
                                       fixed=t["first_edit_context"], var=t["variable"], peak=t["peak_context"],
                                       censored=t["compactions"] > 0, agents=t["agents"],
                                       lines=d["lines_added"], new=d["files_added"], touched=d["files_touched"],
                                       changed=d["lines_added"] + d["lines_removed"], owners=r["agents"],
                                       tests=d["tests_added"], n_listed=d["n_listed"],
                                       n_listed_touched=d["n_listed_touched"]))
    names = [p["name"] for p in projects]
    groups = [(n, [p for p in points if p["project"] == n]) for n in names] + [("pooled", points)]

    out.append("\n## Fixed cost (context at the first edit)")
    out.append("%-14s %4s %8s %8s %8s %8s %8s" % ("project", "n", "mean", "median", "sd", "min", "max"))
    for n, ps in groups:
        xs = [p["fixed"] for p in ps]
        if not xs:
            continue
        mean = sum(xs) / len(xs)
        sd = (sum((x - mean) ** 2 for x in xs) / len(xs)) ** 0.5
        out.append("%-14s %4d %8s %8s %8s %8s %8s" % (n, len(xs), k(mean), k(median(xs)), k(sd), k(min(xs)), k(max(xs))))
    out.append("per plan: " + "; ".join(
        "%s %s %s (n=%d)" % (pn, rl, k(sum(p["fixed"] for p in ps) / len(ps)), len(ps))
        for (pn, rl), ps in sorted(_group(points, lambda p: (p["project"], p["release"])).items())))
    out.append("first edit ~= a*intake estimate:")
    for n, ps in groups:
        if len(ps) < 3:
            continue
        xs, ys = [p["est"]["intake"] for p in ps], [p["fixed"] for p in ps]
        a = sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)
        out.append("  %-14s a=%.2f R2=%.2f (n=%d; R2<0 = worse than the mean)" % (n, a, r2(ys, [a * x for x in xs]), len(ps)))

    out.append("\n## Variable part (peak - first edit), chunks without compaction")
    feats = [("lines/1k", lambda p: p["lines"] / 1000.0), ("new", lambda p: p["new"]),
             ("touched", lambda p: p["touched"]), ("tests+", lambda p: p["tests"])]
    pooled_diff = None
    mass = [p for p in points if p["touched"] > args.mass_files or p["lines"] > args.mass_lines]
    if mass:
        out.append("left out of the variable fits as mass changes (> %d files or > %d lines added): %s"
                   % (args.mass_files, args.mass_lines, "; ".join("%s %s %s (%d files, +%d lines)" % (
                       p["project"], p["release"], p["id"], p["touched"], p["lines"]) for p in mass)))
    out.append("diff-based fit: var ~= v0 + v1*lines_added/1000 + v2*new_files + v3*files_touched + v4*tests_added")
    out.append("%-14s %4s %8s %8s %8s %8s %8s %6s %10s" % ("project", "n", "v0", "lines/1k", "new", "touched",
                                                          "tests+", "R2", "pooled R2"))
    unc = [p for p in points if not p["censored"] and p not in mass]
    X_all = [[1.0] + [f(p) for _, f in feats] for p in unc]
    pooled_diff, r2_pd = fit_ols(X_all, [p["var"] for p in unc])
    for n, ps in groups:
        ps = [p for p in ps if not p["censored"] and p not in mass]
        X = [[1.0] + [f(p) for _, f in feats] for p in ps]
        y = [p["var"] for p in ps]
        sol, rr = fit_ols(X, y) if len(ps) >= 10 else (None, float("nan"))
        pr = r2(y, [sum(w * v for w, v in zip(pooled_diff, row)) for row in X]) if pooled_diff and len(y) > 1 else float("nan")
        if sol:
            out.append("%-14s %4d %8.0f %8.0f %8.0f %8.0f %8.0f %6.2f %10.2f" % (n, len(ps), *sol, rr, pr))
        else:
            out.append("%-14s %4d %s %10.2f" % (n, len(ps), "too few points for its own fit (<10)".ljust(53), pr))
    out.append("pooled R2 = the pooled coefficients applied to that project's chunks.")
    out.append("plan-time fit (what `plan` uses: the project's own when n >= 30, else pooled): "
               "var ~= w0 + w_new*new_listed + w_edited*edited_listed")
    Xp = [[1.0, p["est"]["n_new"], p["est"]["n_edited"]] for p in unc]
    var_plan, r2_vp = fit_ols(Xp, [p["var"] for p in unc])
    var_plan_proj = {}
    for n, ps in groups:
        ps = [p for p in ps if not p["censored"] and p not in mass]
        X = [[1.0, p["est"]["n_new"], p["est"]["n_edited"]] for p in ps]
        y = [p["var"] for p in ps]
        sol, rr = fit_ols(X, y) if len(ps) >= 8 else (None, float("nan"))
        if sol and n != "pooled" and len(ps) >= 30:
            var_plan_proj[n] = dict(w0=sol[0], w_new=sol[1], w_edited=sol[2], r2=rr, n=len(ps))
        pr = r2(y, [sum(w * v for w, v in zip(var_plan, row)) for row in X]) if var_plan and len(y) > 1 else float("nan")
        mean_v = sum(y) / len(y) if y else 0
        out.append("  %-14s n=%3d mean var %7s  %s  pooled R2 %.2f" % (
            n, len(ps), k(mean_v), ("w0=%.0f w_new=%.0f w_edited=%.0f R2=%.2f" % (*sol, rr)) if sol else "too few points",
            pr))
    fixed_mean = {n: sum(p["fixed"] for p in ps) / len(ps) for n, ps in groups if ps}

    out.append("\n## Peak = fixed + variable (plan-time projection vs actual)")
    for n, ps in groups:
        ps = [p for p in ps if p not in mass]
        if len(ps) < 3 or not var_plan:
            continue
        fm = fixed_mean[n if n != "pooled" else "pooled"]
        pred = [(fixed_mean[p["project"]] if n == "pooled" else fm) + max(0.0, var_plan[0] + var_plan[1] * p["est"]["n_new"]
                + var_plan[2] * p["est"]["n_edited"]) for p in ps]
        y = [p["peak"] for p in ps]
        out.append("  %-14s n=%3d R2=%.2f  mean |error| %s" % (n, len(ps), r2(y, pred),
                                                              k(sum(abs(a - b) for a, b in zip(y, pred)) / len(y))))
    out.append("  (fixed = the project's mean; compacted chunks included, their peak is capped near 370k)")

    out.append("\n## Scope accuracy: files in the diff vs files listed")
    out.append("%-14s %-6s %4s %8s %8s %8s %10s" % ("project", "plan", "n", "listed", "touched", "ratio", "listed hit"))
    for (pn, rl), ps in sorted(_group([p for p in points if p["n_listed"]], lambda p: (p["project"], p["release"])).items()):
        ratios = [p["touched"] / p["n_listed"] for p in ps]
        out.append("%-14s %-6s %4d %8.1f %8.1f %8.2f %9.0f%%" % (
            pn, rl, len(ps), sum(p["n_listed"] for p in ps) / len(ps), sum(p["touched"] for p in ps) / len(ps),
            median(ratios), 100.0 * sum(p["n_listed_touched"] for p in ps) / sum(p["n_listed"] for p in ps)))
    out.append("ratio = median of touched/listed per chunk; listed hit = share of listed files the diff touched.")
    worst = sorted([p for p in points if p["n_listed"]], key=lambda p: -p["touched"] / p["n_listed"])[:5]
    out.append("widest misses: " + "; ".join("%s %s %s: %d touched / %d listed" % (
        p["project"], p["release"], p["id"], p["touched"], p["n_listed"]) for p in worst))

    out.append("\n## Carry-over between chunks in one context")
    same, resumes = carry_measurements(projects)
    if same:
        cs = [s["carry"] for s in same]
        out.append("  same owner, two halves in one context (n=%d): after half a's commit, %.0f%%-%.0f%% (median "
                   "%.0f%%) of its variable part is still in context; no owner compacted between halves."
                   % (len(same), 100 * min(cs), 100 * max(cs), 100 * median(cs)))
        out.append("  half b then added a median %s (half a's variable: median %s)."
                   % (k(median([s["rest"] for s in same])), k(median([s["var_a"] for s in same]))))
    if resumes:
        ratio = median([r_["resume_fixed"] / r_["first_fixed"] for r_ in resumes])
        out.append("  resumed owners (n=%d): fixed cost paid again, median %.0f%% of the first owner's"
                   % (len(resumes), 100 * ratio))
    measured = median([s["carry"] for s in same]) if len(same) >= 3 else None
    used = measured if measured is not None else args.carry_default
    source = ("measured, median of %d same-owner halves" % len(same)) if measured is not None else \
        "default (%d same-owner halves measured, fewer than 3)" % len(same)
    out.append("  carry used for lanes: %.2f (%s)" % (used, source))

    out.append("\n## Worst outliers, peak vs fixed(project) + plan-time variable")
    if var_plan:
        res = []
        for p in points:
            if p in mass:
                continue
            pred = fixed_mean[p["project"]] + max(0.0, var_plan[0] + var_plan[1] * p["est"]["n_new"]
                                                  + var_plan[2] * p["est"]["n_edited"])
            res.append((p["peak"] - pred, p))
        for rr, p in sorted(res, key=lambda t: -abs(t[0]))[:6]:
            out.append("  %s %s %s: %+.0fk (fixed %s, var %s, +%d lines, %d touched / %d listed, %d agents%s)" % (
                p["project"], p["release"], p["id"], rr / 1000, k(p["fixed"]), k(p["var"]), p["lines"],
                p["touched"], p["n_listed"], p["agents"], ", compacted" if p["censored"] else ""))

    out.append("\n## Per chunk")
    out.append("%-13s %-6s %-5s %2s %7s %7s %7s %7s %6s %4s %4s %4s %4s" % (
        "project", "plan", "chunk", "ag", "intake", "fixed", "var", "peak", "+lines", "new", "tch", "lst", "cmp"))
    for p in points:
        out.append("%-13s %-6s %-5s %2d %7s %7s %7s %7s %6d %4d %4d %4d %4s" % (
            p["project"], p["release"], p["id"], p["agents"], k(p["est"]["intake"]), k(p["fixed"]), k(p["var"]),
            k(p["peak"]), p["lines"], p["new"], p["touched"], p["n_listed"], "C" if p["censored"] else ""))
    coeffs = dict(version=2, base=args.base,
                  fixed=dict(pooled=fixed_mean.get("pooled"), per_project={n: v for n, v in fixed_mean.items() if n != "pooled"}),
                  var_plan=dict(w0=var_plan[0], w_new=var_plan[1], w_edited=var_plan[2], r2=r2_vp, n=len(unc)) if var_plan else None,
                  var_plan_per_project=var_plan_proj,
                  var_diff=dict(zip(["v0"] + [f for f, _ in feats], pooled_diff), r2=r2_pd, n=len(unc)) if pooled_diff else None,
                  carry=dict(used=used, measured=measured, source=source, same_owner=same, resumes=resumes),
                  n=len(points))
    pm = fit_propose([p for p in points if not p["censored"] and p not in mass])
    out.append("\n## For propose: own work by item size, turns and cache reads")
    out += pm.pop("lines")
    coeffs["propose"] = pm
    if args.out:
        with open(args.out, "w") as fh:
            json.dump(coeffs, fh, indent=1)
        out.append("\ncoefficients written to %s" % args.out)
    print("\n".join(out))


SIZE_BOUNDS = (300, 900)   # inventory sizes: S < 300 changed lines <= M <= 900 < L


def size_of(lines):
    return "S" if lines < SIZE_BOUNDS[0] else ("M" if lines <= SIZE_BOUNDS[1] else "L")


def fit_propose(points):
    """propose's model from measured chunks (no compaction, no mass change): own work (variable part) by
    size class of changed lines; owner turns against own work; cache reads against turns and context."""
    out = []
    size_own, size_n = {}, {}
    for s in "SML":
        vs = [p["var"] for p in points if size_of(p["changed"]) == s]
        size_n[s] = len(vs)
        size_own[s] = int(median(vs)) if vs else None
        q = sorted(vs)
        out.append("  size %s (%s changed lines): n=%3d  own work median %s, p25 %s, p75 %s" % (
            s, {"S": "< %d" % SIZE_BOUNDS[0], "M": "%d-%d" % SIZE_BOUNDS, "L": "> %d" % SIZE_BOUNDS[1]}[s], len(vs),
            k(size_own[s]), k(q[len(q) // 4]) if q else "-", k(q[3 * len(q) // 4]) if q else "-"))
    solo = [p for p in points if len(p["owners"]) == 1 and p["owners"][0]["first_edit_index"] is not None
            and p["owners"][0]["ctx"]]
    pre = [o["first_edit_index"] for o in (p["owners"][0] for p in solo)]
    share = [sum(o["ctx"][:o["first_edit_index"] + 1]) / (o["first_edit_index"] + 1) / o["first_edit_context"]
             for o in (p["owners"][0] for p in solo)]
    post = [p["owners"][0]["turns"] - p["owners"][0]["first_edit_index"] for p in solo]
    (t0, t1), r2_t = fit_ols([[1.0, p["var"] / 1000.0] for p in solo], post) if solo else ((0, 0), float("nan"))
    m = dict(pre_turns=median(pre) if pre else 26, pre_ctx_share=median(share) if share else 0.71,
             post_t0=t0, post_t1=t1)

    def reads(fe, var):
        return m["pre_turns"] * m["pre_ctx_share"] * fe + (t0 + t1 * var / 1000.0) * (fe + var / 2.0)
    y = [p["owners"][0]["cache_reads"] for p in solo]
    fixed = sum(p["fixed"] for p in points) / len(points) if points else 0
    r2s = dict(measured=r2(y, [reads(p["fixed"], p["var"]) for p in solo]),
               fixed_start=r2(y, [reads(fixed, p["var"]) for p in solo]),
               size_class=r2(y, [reads(fixed, size_own[size_of(p["changed"])] or 0) for p in solo]))
    out.append("  owner turns: %.0f before the first edit (median), then %.1f + %.2f per 1k own work "
               "(R2=%.2f, n=%d single-owner chunks)" % (m["pre_turns"], t0, t1, r2_t, len(solo)))
    out.append("  context before the first edit averages %.0f%% of the first-edit context" % (100 * m["pre_ctx_share"]))
    out.append("  cache reads ~= pre_turns*share*start + turns(own)*(start + own/2): R2=%.2f with measured start "
               "and own work, %.2f with the mean start, %.2f with own work from the size class"
               % (r2s["measured"], r2s["fixed_start"], r2s["size_class"]))
    m.update(size_own=size_own, size_n=size_n, size_bounds=list(SIZE_BOUNDS), post_r2=r2_t, reads_r2=r2s,
             n=len(solo), lines=out)
    return m


def _group(items, key):
    g = {}
    for it in items:
        g.setdefault(key(it), []).append(it)
    return g


def cmd_map(args):
    repo = Repo(args.repo)
    commit = repo.rev(args.at or "HEAD")
    tree = repo.tree(commit)
    graph = ImportGraph(repo, commit)
    prefixes = [p.rstrip("/") + "/" for p in (args.paths or [])]
    every = sorted(p for p in tree if p.endswith(SOURCE_EXT) and "node_modules/" not in p
                   and "/testdata/" not in "/" + p)
    files = [p for p in every if not prefixes or any(p.startswith(x) for x in prefixes)]
    imports = {f: graph.imports(f) for f in every}
    importers = {}
    for f, imps in imports.items():
        for i in imps:
            importers.setdefault(i, []).append(f)
    nb_tok = {f: tok(sum(tree.get(i, 0) for i in imps)) for f, imps in imports.items()}
    mods = {}
    for f in files:
        mods.setdefault(os.path.dirname(f), []).append(f)
    data = dict(commit=commit, modules=[], largest=[], hubs=[], detail=[])
    for d in sorted(mods):
        fs = mods[d]
        ext_in = {x for f in fs for x in importers.get(f, []) if os.path.dirname(x) != d}
        ext_out = {x for f in fs for x in imports[f] if os.path.dirname(x) != d}
        data["modules"].append(dict(dir=d, files=len(fs), tests=sum(1 for f in fs if re.search(r"(_test\.go|\.spec\.ts|\.test\.ts)$", f)),
                                    tokens=tok(sum(tree[f] for f in fs)), imports_files=len(ext_out),
                                    imported_by_files=len(ext_in)))
    data["largest"] = [dict(file=f, tokens=tok(tree[f])) for f in sorted(files, key=lambda f: -tree[f])[:args.top]]
    # Hubs: a Go package is one unit (importing it brings every non-test file); a TS/Vue file is its own unit.
    units = {}
    for f in files:
        if f in importers:
            key = os.path.dirname(f) + "/ (Go package)" if f.endswith(".go") else f
            u = units.setdefault(key, dict(file=key, importers=set(), tokens=0))
            u["importers"].update(importers[f])
            u["tokens"] += tok(tree[f])
    data["hubs"] = [dict(file=u["file"], importers=len(u["importers"]), tokens=u["tokens"])
                    for u in sorted(units.values(), key=lambda u: (-len(u["importers"]), u["file"]))[:args.top]]
    for dd in args.detail or []:
        dd = dd.rstrip("/")
        for f in mods.get(dd, []):
            data["detail"].append(dict(file=f, tokens=tok(tree[f]), imports=imports[f], neighbourhood_tokens=nb_tok[f],
                                       importers=sorted(importers.get(f, []))))
    if args.json:
        print(json.dumps(data, indent=1))
        return
    print("chunk-cost map  at %s  (%d source files%s; tokens = bytes/4)" % (
        commit[:10], len(files), ", under " + ", ".join(prefixes) if prefixes else ""))
    print("Go imports resolve to a package's non-test files; TS/Vue relative and @/ (web/src/) imports to one file.\n")
    print("%-46s %5s %5s %8s %7s %7s" % ("module (directory)", "files", "tests", "tokens", "imports", "imp.by"))
    for m in data["modules"]:
        print("%-46s %5d %5d %8s %7d %7d" % (m["dir"] or ".", m["files"], m["tests"], k(m["tokens"]),
                                            m["imports_files"], m["imported_by_files"]))
    print("\nimports / imp.by = distinct files outside the directory it imports / that import it.")
    print("\nlargest files:")
    for x in data["largest"]:
        print("  %8s  %s" % (k(x["tokens"]), x["file"]))
    print("\nhubs (most-imported; a Go package is one unit, its tokens are its non-test files):")
    for x in data["hubs"]:
        print("  %4d importers  %8s  %s" % (x["importers"], k(x["tokens"]), x["file"]))
    if data["detail"]:
        print("\ndetail:")
        for x in data["detail"]:
            print("  %s  %s  one-hop neighbourhood %s in %d files; %d importers" % (
                x["file"], k(x["tokens"]), k(x["neighbourhood_tokens"]), len(x["imports"]), len(x["importers"])))
            if x["imports"]:
                print("    imports: " + ", ".join(x["imports"]))
            if x["importers"]:
                print("    imported by: " + ", ".join(x["importers"]))


# --------------------------------------------------------------------------- inventory and propose

# Fallback when --coeffs has no "propose" section (calibrate writes one). Fitted on data/sample.json:
# 152 chunks without compaction or mass change, 129 single-owner chunks for turns and reads.
PROPOSE_MODEL = dict(size_own=dict(S=21000, M=41100, L=94200), size_n=dict(S=7, M=42, L=97),
                     size_bounds=[300, 900], pre_turns=26, pre_ctx_share=0.71, post_t0=4.96, post_t1=0.64,
                     post_r2=0.87, reads_r2=dict(measured=0.91, fixed_start=0.75, size_class=0.21), n=129)
PROPOSE_DEFAULTS = dict(start=128000, budget=380000, max_new=5, max_listed=8, own_cap=120000, margin=1.25,
                        kappa=3, wave_overhead=400000, slot_weight=8000000, alternatives=3, file_cap=25000)


def parse_inventory(text):
    """A work-item inventory (inventory-format.md): Base, Shared lists, `## Item <id> — <title>` sections."""
    parts = re.split(r"^## Item ", text, flags=re.M)
    head = parts[0]
    bm = re.search(r"^Base:\s*`?([^\s`]+)`?", head, re.M)
    items = []
    for part in parts[1:]:
        line, _, body = part.partition("\n")
        m = re.match(r"(\S+)\s+[—-]+\s+(.*)", line)
        iid, title = (m.group(1), m.group(2).strip()) if m else (line.split()[0] if line.split() else "?", "")
        body = re.split(r"^#{1,3} ", body, flags=re.M)[0]
        f = {}
        for name, val in field_blocks(body):
            f.setdefault(name, val)

        def paths(name):
            return list(dict.fromkeys(b.strip().rstrip(",.;") for b in backticks(f.get(name, ""))
                                      if path_like(b.strip().rstrip(",.;"))))
        status = " ".join((f.get("Status") or "").split())
        sm = re.search(r"\b([SML])\b", f.get("Size", ""))
        note = " ".join(f.get("Note", "").split())
        kind = " ".join(f.get("Kind", "").split()).lower()
        items.append(dict(
            id=iid, title=title, status=status, dropped=bool(re.match(r"dropped\b", status, re.I)),
            refs=" ".join(f.get("Refs", "").split()), done_when=" ".join(f.get("Done when", "").split()),
            creates=paths("Creates"), stubs=parse_stubs(f.get("Stubs", "")), changes=paths("Changes"),
            small=[m_.group(1).strip() for m_ in re.finditer(r"`([^`]+)`\s*\(small\)", f.get("Changes", ""))],
            shared=paths("Shared") + [p for p in paths("Regenerates") if p not in paths("Shared")],
            interfaces=parse_interfaces(f.get("Interfaces", "")),
            noncoding=bool(re.search(r"non-coding|not a coding", kind + " " + note, re.I)),
            same_as=(re.match(r"as (I\d+[a-z]?)\b", note) or [None, None])[1],
            depends=list(dict.fromkeys(re.findall(r"\bI\d+[a-z]?\b", f.get("Depends on", "")))),
            affinity=[t.strip() for t in re.split(r"[,;]", " ".join(f.get("Affinity", "").split()))
                      if t.strip() and t.strip().lower() not in ("none", "-")],
            size=sm.group(1) if sm else None, note=note))
    by_id = {it["id"]: it for it in items}
    for it in items:   # `Note: as I69.` inherits I69's non-coding mark
        if it["same_as"] in by_id and by_id[it["same_as"]]["noncoding"]:
            it["noncoding"] = True
    vm = re.match(r"#\s+(\S+)", text)
    return dict(base=bm.group(1) if bm else None, shared=shared_lists(head), items=items,
                version=vm.group(1) if vm else None)


def idnum(iid):
    m = re.match(r"[A-Za-z]*(\d+)(.*)", iid)
    return (int(m.group(1)), m.group(2)) if m else (10 ** 6, iid)


class Packer:
    """Items -> chunks -> lanes -> waves. Holds the inventory's facts and the cost model; layouts are
    tuples of waves, a wave a tuple of lanes, a lane a tuple of chunks, a chunk a tuple of item ids."""

    def __init__(self, inv, tree, opts, coeffs=None):
        self.opts = opts
        self.tree = tree
        pm = dict(PROPOSE_MODEL)
        pm.update((coeffs or {}).get("propose") or {})
        self.model = pm
        vp = (coeffs or {}).get("var_plan") or dict(w0=51810.0, w_new=4754.0, w_edited=2019.0, r2=0.25)
        proj = getattr(opts, "project", None)
        self.var_plan = ((coeffs or {}).get("var_plan_per_project") or {}).get(proj or "", vp)
        self.nominal = nominal_tokens(tree, opts.file_cap)
        self.issues, self.notes = [], []
        self.items = {it["id"]: it for it in inv["items"] if not it["dropped"] and not it["noncoding"]}
        self.dropped = [it["id"] for it in inv["items"] if it["dropped"]]
        self.noncoding = {it["id"]: it for it in inv["items"] if it["noncoding"] and not it["dropped"]}
        for i, it in sorted(self.noncoding.items(), key=lambda t: idnum(t[0])):
            self.notes.append("%s is not coding work (Note: %s): left out of the lanes, reported apart" % (i, it["note"][:60]))
        self.order = sorted(self.items, key=idnum)
        self.shared = list(inv["shared"])
        for it in self.items.values():
            for p in it["shared"]:
                if p not in self.shared:
                    self.shared.append(p)
        self._resolve()
        self._chunk_memo, self._lane_memo = {}, {}

    # ---- inventory check, implicit dependencies, per-item facts
    def _resolve(self):
        items, tree, shared = self.items, self.tree, self.shared
        created = {}
        for i in self.order:
            for p in items[i]["creates"]:
                if p in created:
                    self.issues.append("%s and %s both create `%s`" % (created[p], i, p))
                created.setdefault(p, i)
            for s in items[i]["stubs"]:
                created.setdefault(s["path"], i)
        self.created = created
        deps = {}
        for i in self.order:
            it = items[i]
            ds = []
            for d in it["depends"]:
                if d in items:
                    ds.append(d)
                elif d in self.dropped:
                    self.notes.append("%s depends on %s, which is dropped: ignored" % (i, d))
                elif d in self.noncoding:
                    self.issues.append("%s (coding) depends on %s, which is not coding work: ignored in the "
                                       "packing; schedule it by hand" % (i, d))
                else:
                    self.issues.append("%s depends on %s, not in the inventory" % (i, d))

            def implicit(d, why):
                if d != i and d not in ds:
                    ds.append(d)
                    self.notes.append("%s after %s (%s)" % (i, d, why))
            for p in it["creates"]:
                if p in tree:
                    self.issues.append("%s: Creates `%s` already exists at Base" % (i, p))
            for p in it["changes"]:
                if is_shared(p, shared) or p in tree:
                    continue
                if p in created:
                    implicit(created[p], "changes `%s`, which %s creates" % (p, created[p]))
                else:
                    self.issues.append("%s: Changes `%s` does not exist at Base and no item creates it" % (i, p))
            for s in it["stubs"]:
                for f in s["filled_by"]:
                    if f not in items:
                        self.issues.append("%s: stub `%s` filled by %s, not in the inventory" % (i, s["path"], f))
                    elif s["path"] not in items[f]["changes"] + items[f]["creates"]:
                        self.issues.append("%s: stub `%s` filled by %s, whose Changes do not list it"
                                           % (i, s["path"], f))
            for x in it["interfaces"]:
                if x["file"]:
                    if x["file"] in tree or x["file"] in it["creates"]:
                        continue
                    if x["file"] in created:
                        implicit(created[x["file"]], "uses `%s`, which %s creates" % (x["file"], created[x["file"]]))
                    else:
                        self.issues.append("%s: Interfaces file `%s` does not exist at Base and no item creates it"
                                           % (i, x["file"]))
                elif x["refs"]:
                    for r_ in x["refs"]:
                        rid = r_ if r_.startswith("I") else "I" + r_
                        if rid in items:
                            implicit(rid, "uses %s, which %s defines" % (x["surface"] or "a surface", rid))
                        else:
                            self.issues.append("%s: Interfaces names %s, not in the inventory" % (i, rid))
                else:
                    self.notes.append("%s: Interfaces item `%s` names no file and no item: not costed"
                                      % (i, x["surface"]))
            deps[i] = ds
        # Break cycles deterministically: drop the edge that closes one, and say so.
        state = {}

        def visit(i):
            state[i] = 1
            for d in list(deps[i]):
                if state.get(d) == 1:
                    deps[i].remove(d)
                    self.issues.append("dependency cycle through %s -> %s: that edge is ignored" % (i, d))
                elif d not in state:
                    visit(d)
            state[i] = 2
        for i in self.order:
            if i not in state:
                visit(i)
        self.deps = deps
        self.closure = transitive_deps(deps)
        topo, seen = [], set()

        def walk(i):
            if i in seen:
                return
            seen.add(i)
            for d in sorted(deps[i], key=idnum):
                walk(d)
            topo.append(i)
        for i in self.order:
            walk(i)
        self.topo = {i: n for n, i in enumerate(topo)}
        cap = self.opts.file_cap
        self.facts = {}
        for i in self.order:
            it = items[i]
            small = [p for p in it["changes"] if p in it["small"] and not is_shared(p, shared)]
            changes = [p for p in it["changes"] if not is_shared(p, shared) and p not in small]
            sh = sorted(set(it["shared"]) | {p for p in it["changes"] if is_shared(p, shared)})
            reads = {}
            for p in changes:
                reads[p] = min(cap, tok(tree[p])) if p in tree else self.nominal
            for p in small:   # a small touch: read in part, not a listed file, a light fixed cost
                t = min(cap, tok(tree[p])) if p in tree else self.nominal
                reads[p] = max(PARTIAL_MIN, int(PARTIAL_SHARE * t))
            for x in it["interfaces"]:
                if x["file"]:
                    t = min(cap, tok(tree[x["file"]])) if x["file"] in tree else self.nominal
                    if x["partial"]:
                        t = max(PARTIAL_MIN, int(PARTIAL_SHARE * t))
                    reads[x["file"]] = max(reads.get(x["file"], 0), t)
                for r_ in x["refs"]:
                    reads["@" + (r_ if r_.startswith("I") else "I" + r_)] = IFACE_REF_TOK
            for p in sh:
                reads["shared:" + p] = SHARED_TOK
            stubs = [s["path"] for s in it["stubs"] if s["path"] not in it["creates"]]
            sized = it["size"] in ("S", "M", "L") and self.model["size_own"].get(it["size"])
            if sized:
                own = self.model["size_own"][it["size"]]
            else:
                own = self.var_plan["w_new"] * len(it["creates"]) + self.var_plan["w_edited"] * len(changes)
            self.facts[i] = dict(creates=set(it["creates"]), stubs=set(stubs), changes=set(changes), shared=sh,
                                 small=set(small),
                                 touch=(set(it["creates"]) | set(stubs) | set(changes) | set(small))
                                 - {p for p in it["creates"] if is_shared(p, shared)},
                                 reads=reads, own=own + STUB_TOK * len(stubs) + SMALL_TOK * len(small),
                                 sized=bool(sized),
                                 tags=set(it["affinity"]), iface_files={x["file"] for x in it["interfaces"] if x["file"]})
        unsized = [i for i in self.order if not self.facts[i]["sized"]]
        if unsized:
            self.notes.append("no Size on %s: own work from the plan-time fit (w0 %s once per chunk + %s/new + %s/edited)"
                              % (", ".join(unsized), k(self.var_plan["w0"]), k(self.var_plan["w_new"]),
                                 k(self.var_plan["w_edited"])))

    # ---- chunks
    def chunk(self, key):
        """Facts of a chunk (a tuple of item ids)."""
        m = self._chunk_memo.get(key)
        if m is not None:
            return m
        F = [self.facts[i] for i in key]
        new = set().union(*(f["creates"] for f in F))
        stubs = set().union(*(f["stubs"] for f in F))
        changes = set().union(*(f["changes"] for f in F))
        filled = stubs & changes          # a stub filled inside the chunk is a new file
        new |= filled
        stubs -= filled
        edited = changes - new - stubs
        reads = {}
        for f in F:
            for p, t in f["reads"].items():
                if p.startswith("@") and p[1:] in key:
                    continue
                if p in new or p in stubs:
                    continue
                reads[p] = max(reads.get(p, 0), t)
        own = sum(f["own"] for f in F)
        if any(not f["sized"] for f in F):
            own += self.var_plan["w0"]
        own = int(own)
        has_l = any(self.items[i]["size"] == "L" for i in key)
        o = self.opts
        why = []
        if len(new) > o.max_new:
            why.append("new %d > %d" % (len(new), o.max_new))
        if len(new | edited) > o.max_listed:
            why.append("listed %d > %d" % (len(new | edited), o.max_listed))
        if own * o.margin > o.own_cap:
            why.append("own work %s x %.2f > %s" % (k(own), o.margin, k(o.own_cap)))
        if has_l and len(key) > 1:
            why.append("an L item shares the chunk")
        m = dict(new=new, stubs=stubs, edited=edited, n_new=len(new), n_listed=len(new | edited),
                 touch=set().union(*(f["touch"] for f in F)), reads=reads, own=own, plan_own=int(own * o.margin),
                 written=new | stubs, tags=set().union(*(f["tags"] for f in F)),
                 iface_files=set().union(*(f["iface_files"] for f in F)), why=why, has_l=has_l)
        self._chunk_memo[key] = m
        return m

    def chunk_fits(self, key):
        return len(key) == 1 or not self.chunk(key)["why"]

    def norm_chunk(self, ids):
        return tuple(sorted(ids, key=lambda i: self.topo[i]))

    def affinity(self, a, b):
        """Merge score of two chunks: 3 per shared non-shared file, 2 per shared affinity tag,
        1 per shared Interfaces file; 0 when they share neither files nor tags."""
        ca, cb = self.chunk(a), self.chunk(b)
        files = len(ca["touch"] & cb["touch"])
        tags = len(ca["tags"] & cb["tags"])
        if not files and not tags:
            return 0
        return 3 * files + 2 * tags + len(ca["iface_files"] & cb["iface_files"])

    def initial_chunks(self, merge):
        """Greedy merge of items into chunks: highest affinity first, while the merged chunk fits its caps,
        the chunk graph stays acyclic and the two sit at the same dependency layer or one depends on the other."""
        chunks = [(i,) for i in self.order]
        if not merge:
            return chunks
        while True:
            of = {i: c for c in chunks for i in c}
            cdeps = {c: {of[d] for i in c for d in self.deps[i]} - {c} for c in chunks}
            layer = {}

            def lay(c):
                if c not in layer:
                    layer[c] = 0
                    layer[c] = 1 + max([lay(d) for d in cdeps[c]] or [-1])
                return layer[c]
            for c in chunks:
                lay(c)
            reach = transitive_deps({c: list(cdeps[c]) for c in chunks})
            pairs = []
            for x, a in enumerate(chunks):
                for b in chunks[x + 1:]:
                    s = self.affinity(a, b)
                    if s <= 0:
                        continue
                    direct = a in cdeps[b] or b in cdeps[a]
                    if not direct and layer[a] != layer[b]:
                        continue
                    # merging closes a cycle if one reaches the other through a third chunk
                    if any((c in reach[a] and b in reach[c]) or (c in reach[b] and a in reach[c])
                           for c in chunks if c not in (a, b)):
                        continue
                    key = self.norm_chunk(a + b)
                    if not self.chunk_fits(key):
                        continue
                    pairs.append((-s, idnum(a[0]), idnum(b[0]), a, b, key))
            if not pairs:
                return chunks
            pairs.sort(key=lambda t: t[:3])
            _, _, _, a, b, key = pairs[0]
            chunks = sorted([c for c in chunks if c not in (a, b)] + [key], key=lambda c: min(self.topo[i] for i in c))

    # ---- lanes and layouts
    def lane(self, lane):
        """Projected figures of one owner running the chunks of `lane` in order (carry 1.0)."""
        m = self._lane_memo.get(lane)
        if m is not None:
            return m
        o, md = self.opts, self.model
        seen, vs, plan = set(), [], 0
        for n, key in enumerate(lane):
            c = self.chunk(key)
            extra = 0 if n == 0 else sum(t for p, t in c["reads"].items() if p not in seen)
            seen |= set(c["reads"]) | c["written"] | {"@" + i for i in key}
            vs.append(c["own"] + extra)
            plan += c["plan_own"] + extra
        reads, carried, turns = md["pre_turns"] * md["pre_ctx_share"] * o.start, 0.0, float(md["pre_turns"])
        for v in vs:
            t = md["post_t0"] + md["post_t1"] * v / 1000.0
            reads += t * (o.start + carried + v / 2.0)
            turns += t
            carried += v
        m = dict(peak=int(o.start + sum(vs)), plan_peak=int(o.start + plan), reads=int(reads), turns=int(round(turns)),
                 own=[int(v) for v in vs])
        self._lane_memo[lane] = m
        return m

    def lane_fits(self, lane):
        return len(lane) == 1 or self.lane(lane)["plan_peak"] <= self.opts.budget

    def valid(self, layout):
        pos = {}
        for w, wave in enumerate(layout):
            owner = {}
            for l, lane in enumerate(wave):
                if not self.lane_fits(lane):
                    return False
                for c, key in enumerate(lane):
                    if not self.chunk_fits(key):
                        return False
                    for f in self.chunk(key)["touch"]:
                        if owner.setdefault(f, l) != l:
                            return False
                    for i in key:
                        pos[i] = (w, l, c)
        if len(pos) != len(self.items):
            return False
        for i, ds in self.deps.items():
            wi, li, ci = pos[i]
            for d in ds:
                wd, ld, cd = pos[d]
                if wd < wi or (wd == wi and ld == li and cd <= ci):
                    continue
                return False
        return True

    def makespan(self, lengths):
        """Longest-processing-time schedule of lane lengths on kappa owners at once."""
        loads = [0] * max(1, self.opts.kappa)
        for x in sorted(lengths, reverse=True):
            j = loads.index(min(loads))
            loads[j] += x
        return max(loads)

    def evaluate(self, layout):
        owners = sum(len(w) for w in layout)
        slots = sum(self.makespan([len(l) for l in w]) for w in layout)
        turns = sum(self.makespan([self.lane(l)["turns"] for l in w]) for w in layout)
        reads = sum(self.lane(l)["reads"] for w in layout for l in w) + len(layout) * self.opts.wave_overhead
        return dict(owners=owners, waves=len(layout), chunks=sum(len(l) for w in layout for l in w),
                    slots=slots, turns=turns, reads=reads)

    def score(self, layout, objective):
        e = self.evaluate(layout)
        if objective == "cost":
            return (e["owners"], e["waves"], e["reads"])
        if objective == "duration":
            return (e["slots"], e["owners"], e["reads"])
        return (e["reads"] + self.opts.slot_weight * e["slots"], e["owners"])

    def build(self, chunks, mode, lane_max):
        """Waves in order; within a wave, chunks whose dependencies are placed join a lane: the lane of
        their in-wave dependencies or of a file they share, else (pack) the best-affinity lane with room
        or (spread) a new lane while fewer than kappa, else the shortest lane with room."""
        of = {i: c for c in chunks for i in c}
        cdeps = {c: {of[d] for i in c for d in self.deps[i]} - {c} for c in chunks}
        down = {}
        users = {c: [x for x in chunks if c in cdeps[x]] for c in chunks}

        def depth(c):
            if c not in down:
                down[c] = 1 + max([depth(u) for u in users[c]] or [0])
            return down[c]
        prio = {c: (-depth(c), min(self.topo[i] for i in c)) for c in chunks}
        remaining, placed, layout = set(chunks), {}, []
        while remaining:
            w, wave, files = len(layout), [], {}
            progress = True
            while progress:
                progress = False
                for c in sorted((c for c in remaining if all(d in placed for d in cdeps[c])), key=prio.get):
                    forced = {placed[d][1] for d in cdeps[c] if placed[d][0] == w}
                    forced |= {files[f] for f in self.chunk(c)["touch"] if f in files}
                    if len(forced) > 1:
                        continue
                    room = [l for l in range(len(wave)) if (lane_max is None or len(wave[l]) < lane_max)
                            and self.lane_fits(tuple(wave[l] + [c]))]
                    if forced:
                        target = forced.pop()
                        if target not in room:
                            continue
                    elif mode == "pack":
                        target = max(room, key=lambda l: (sum(self.affinity(x, c) for x in wave[l]),
                                                          self.lane(tuple(wave[l]))["plan_peak"], -l)) if room else None
                    else:
                        target = None if len(wave) < self.opts.kappa or not room else \
                            min(room, key=lambda l: (len(wave[l]), self.lane(tuple(wave[l]))["plan_peak"], l))
                    if target is None:
                        wave.append([c])
                        target = len(wave) - 1
                    else:
                        wave[target].append(c)
                    placed[c] = (w, target)
                    remaining.discard(c)
                    for f in self.chunk(c)["touch"]:
                        files[f] = target
                    progress = True
                    break
            if not wave:
                raise RuntimeError("propose: no chunk could be placed (dependency on an unknown chunk?)")
            layout.append(tuple(tuple(l) for l in wave))
        return tuple(layout)

    # ---- local improvement
    @staticmethod
    def normalize(layout):
        waves = []
        for wave in layout:
            lanes = tuple(tuple(c for c in lane if c) for lane in wave)
            lanes = tuple(l for l in lanes if l)
            if lanes:
                waves.append(lanes)
        return tuple(waves)

    def moves(self, layout):
        """Local moves of a layout, as cheap descriptors, most promising first: merge a wave into the next,
        merge two lanes of a wave, merge adjacent chunks, move a chunk (another lane at any position, a new
        lane of any wave, a new wave), move an item out of a multi-item chunk (alone after it, or into a
        chunk it has affinity with)."""
        W = len(layout)
        out = [("mw", w) for w in range(W - 1)]
        out += [("ml", w, a, b) for w in range(W) for a in range(len(layout[w])) for b in range(len(layout[w])) if a != b]
        out += [("mc", w, l, c) for w in range(W) for l in range(len(layout[w])) for c in range(len(layout[w][l]) - 1)]
        for w in range(W):
            for l in range(len(layout[w])):
                for c in range(len(layout[w][l])):
                    for w2 in range(W):
                        for l2 in range(len(layout[w2])):
                            if (w2, l2) != (w, l):
                                out += [("mv", w, l, c, w2, l2, p) for p in range(len(layout[w2][l2]) + 1)]
                        if not (w2 == w and len(layout[w][l]) == 1):
                            out.append(("mv", w, l, c, w2, None, 0))
                    out += [("nw", w, l, c, w2) for w2 in range(W + 1)]
        for w in range(W):
            for l in range(len(layout[w])):
                for c in range(len(layout[w][l])):
                    key = layout[w][l][c]
                    if len(key) < 2:
                        continue
                    for i in key:
                        out.append(("it", w, l, c, i, None))
                        for w2 in range(W):
                            for l2 in range(len(layout[w2])):
                                for c2 in range(len(layout[w2][l2])):
                                    if (w2, l2, c2) != (w, l, c) and self.affinity((i,), layout[w2][l2][c2]) > 0:
                                        out.append(("it", w, l, c, i, (w2, l2, c2)))
        return out

    def apply(self, layout, mv):
        L = [[list(lane) for lane in wave] for wave in layout]
        kind = mv[0]
        if kind == "mw":
            w = mv[1]
            L[w:w + 2] = [L[w] + L[w + 1]]
        elif kind == "ml":
            _, w, a, b = mv
            L[w] = [lane for x, lane in enumerate(L[w]) if x not in (a, b)] + [L[w][a] + L[w][b]]
        elif kind == "mc":
            _, w, l, c = mv
            lane = L[w][l]
            lane[c:c + 2] = [self.norm_chunk(lane[c] + lane[c + 1])]
        elif kind == "mv":
            _, w, l, c, w2, l2, p = mv
            key = L[w][l].pop(c)
            if l2 is None:
                L[w2].append([key])
            else:
                L[w2][l2].insert(p, key)
        elif kind == "nw":
            _, w, l, c, w2 = mv
            key = L[w][l].pop(c)
            L.insert(w2, [[key]])
        elif kind == "it":
            _, w, l, c, i, tgt = mv
            key = L[w][l][c]
            L[w][l][c] = tuple(x for x in key if x != i)
            if tgt is None:
                L[w][l].insert(c + 1, (i,))
            else:
                w2, l2, c2 = tgt
                L[w2][l2][c2] = self.norm_chunk(L[w2][l2][c2] + (i,))
        return self.normalize(tuple(tuple(tuple(lane) for lane in wave) for wave in L))

    def improve(self, layout, objective, max_steps=2000):
        """First-improvement local search; after a move it resumes from the same place in the move list,
        and stops after a full pass without improvement. Deterministic."""
        best = self.score(layout, objective)
        start = 0
        for _ in range(max_steps):
            mvs = self.moves(layout)
            n = len(mvs)
            for x in range(n):
                idx = (start + x) % n
                cand = self.apply(layout, mvs[idx])
                if cand == layout or not self.valid(cand):
                    continue
                s = self.score(cand, objective)
                if s < best:
                    layout, best, start = cand, s, idx
                    break
            else:
                break
        return layout

    def hubs(self, minimum):
        """Non-shared files that `minimum` or more items touch, most-touched first."""
        count = {}
        for i in self.order:
            for f in self.facts[i]["touch"]:
                count.setdefault(f, []).append(i)
        return sorted(((f, its) for f, its in count.items() if len(its) >= minimum), key=lambda t: (-len(t[1]), t[0]))

    def propose(self, objective, n_alt, only=None):
        starts = []
        for merge in (True, False):
            chunks = self.initial_chunks(merge)
            for mode in ("pack", "spread"):
                for lane_max in (None, 2, 1):
                    if only and only != dict(merge=merge, mode=mode, lane_max=lane_max):
                        continue
                    lay = self.build(chunks, mode, lane_max)
                    if lay not in [s[0] for s in starts]:
                        starts.append((lay, dict(merge=merge, mode=mode, lane_max=lane_max)))
        results = []
        for lay, params in starts:
            better = self.improve(lay, objective)
            canon = self.canonical(better)
            if canon not in [r[1] for r in results]:
                results.append((self.score(better, objective), canon, better, params))
        results.sort(key=lambda r: (r[0], r[1]))
        picked, sigs = [], set()
        for r in results:
            e = self.evaluate(r[2])
            sig = (e["owners"], e["waves"], e["slots"], e["chunks"])
            if sig in sigs:
                continue
            sigs.add(sig)
            picked.append(r)
        for r in results:
            if len(picked) >= n_alt:
                break
            if r not in picked:
                picked.append(r)
        return [dict(layout=r[2], start=r[3]) for r in picked[:n_alt]]

    def canonical(self, layout):
        return tuple(tuple(sorted(wave, key=lambda lane: min(self.topo[i] for c in lane for i in c))) for wave in layout)

    # ---- reporting
    def relaxed(self, layout):
        out = []
        for wave in layout:
            for lane in wave:
                for key in lane:
                    c = self.chunk(key)
                    if len(key) == 1 and c["why"]:
                        out.append("%s alone: %s" % (key[0], "; ".join(c["why"])))
                if len(lane) == 1 and self.lane(lane)["plan_peak"] > self.opts.budget:
                    out.append("%s alone in its lane passes the budget: planned peak %s > %s"
                               % ("+".join(lane[0]), k(self.lane(lane)["plan_peak"]), k(self.opts.budget)))
        return out

    def describe(self, layout):
        """Numbered chunks and lanes of a layout, with figures."""
        layout = self.canonical(layout)
        num, chunks, waves = {}, [], []
        for w, wave in enumerate(layout):
            for lane in wave:
                for key in lane:
                    num[key] = "c%d" % (len(num) + 1)
        of_item = {i: key for key in num for i in key}
        for w, wave in enumerate(layout):
            lanes = []
            for l, lane in enumerate(wave):
                fig = self.lane(lane)
                lanes.append(dict(id="W%d-L%d" % (w + 1, l + 1), chunks=[num[c] for c in lane], peak=fig["peak"],
                                  plan_peak=fig["plan_peak"], reads=fig["reads"], turns=fig["turns"]))
                for p, key in enumerate(lane):
                    c = self.chunk(key)
                    deps = sorted({num[of_item[d]] for i in key for d in self.deps[i]} - {num[key]}, key=idnum)
                    chunks.append(dict(id=num[key], items=list(key), wave=w + 1, lane=lanes[-1]["id"], position=p + 1,
                                       lane_size=len(lane), new=c["n_new"], stubs=len(c["stubs"]),
                                       listed=c["n_listed"], own=c["own"], plan_own=c["plan_own"],
                                       own_in_lane=fig["own"][p], depends=deps, tags=sorted(c["tags"])))
            ms = self.makespan([len(l) for l in wave])
            waves.append(dict(wave=w + 1, lanes=lanes, makespan_slots=ms,
                              makespan_turns=self.makespan([x["turns"] for x in lanes])))
        e = self.evaluate(layout)
        crit = []
        for wv in waves:
            longest = max(wv["lanes"], key=lambda x: (len(x["chunks"]), x["turns"]))
            crit.append("%s: %s" % (longest["id"], " → ".join(longest["chunks"])))
        return dict(figures=e, chunks=chunks, waves=waves, critical_path=crit, relaxed=self.relaxed(layout),
                    layout=[[[list(key) for key in lane] for lane in wave] for wave in layout], num=num)

    def skeleton(self, desc, title):
        """The layout as a plan skeleton in the structured template, for a spec-writer to fill in."""
        num = desc["num"]
        of_path = {}
        for key, cid in num.items():
            for p in self.chunk(key)["new"] | self.chunk(key)["stubs"]:
                of_path[p] = cid[1:]
        of_item = {i: num[key][1:] for key in num for i in key}
        out = ["# %s" % title, "",
               "Skeleton from `chunk-cost.py propose`; every TODO is the spec-writer's.", ""]
        if self.shared:
            out += ["Shared lists: " + ", ".join("`%s`" % p for p in self.shared), ""]
        out += ["## Chunks", ""]
        for ch in desc["chunks"]:
            key = tuple(ch["items"])
            c = self.chunk(key)
            its = [self.items[i] for i in key]
            ifaces = []
            for it in its:
                for x in it["interfaces"]:
                    if x["file"] and (x["file"] in c["new"] or x["file"] in c["stubs"]):
                        continue
                    if x["file"]:
                        ifaces.append(x["raw"])
                    else:
                        refs = [r_ if r_.startswith("I") else "I" + r_ for r_ in x["refs"]]
                        cids = sorted({of_item[r_] for r_ in refs if r_ in of_item and r_ not in key}, key=idnum)
                        if cids:
                            ifaces.append("%s — chunk %s" % (x["surface"] or "TODO", ", ".join(cids)))
            stubs = []
            for it in its:
                for s in it["stubs"]:
                    if s["path"] in c["stubs"]:
                        fill = sorted({of_item[f] for f in s["filled_by"] if f in of_item}, key=idnum)
                        stubs.append("`%s` — filled by chunk %s" % (s["path"], ", ".join(fill) or "TODO"))
            shared = sorted({p for it in its for p in self.facts[it["id"]]["shared"]})
            out += ["### Chunk %s — %s" % (ch["id"][1:], " / ".join(it["title"] for it in its)), "",
                    "Status: planned", "Wave: %d" % ch["wave"],
                    "Depends on: %s" % (", ".join(d[1:] for d in ch["depends"]) or "none"), "",
                    "- Goal: TODO",
                    "- Items: %s" % "; ".join("%s (%s)" % (it["id"], it["title"]) for it in its),
                    "- Creates: %s" % (", ".join("`%s`" % p for p in sorted(c["new"])) or "none")]
            if stubs:
                out.append("- Stubs: " + "; ".join(stubs))
            small = sorted({p for it in its for p in self.facts[it["id"]]["small"]} - c["edited"] - c["new"])
            out.append("- Changes: %s" % (", ".join(["`%s`" % p for p in sorted(c["edited"])] +
                                                    ["`%s` (small)" % p for p in small]) or "none"))
            if shared:
                out.append("- Shared: " + ", ".join("`%s`" % p for p in shared))
            out += ["- Interfaces: %s" % ("; ".join(dict.fromkeys(ifaces)) or "none"),
                    "- Lane: %s, position %d of %d" % (ch["lane"], ch["position"], ch["lane_size"]),
                    "- Spec sections: TODO (Refs: %s)" % " | ".join(it["refs"] for it in its if it["refs"]),
                    "- Done when: %s" % " ".join(it["done_when"] for it in its if it["done_when"]) or "TODO",
                    "- Split rule: %s" % ("by item: " + ", ".join(key) if len(key) > 1 else "none"), ""]
        return "\n".join(out)


def cmd_propose(args):
    repo = Repo(args.repo)
    text = open(args.inventory).read()
    inv = parse_inventory(text)
    at = args.at or inv["base"] or "HEAD"
    commit = repo.rev(at)
    coeffs = load_coeffs(args)
    tree = repo.tree(commit)
    pk = Packer(inv, tree, args, coeffs)
    alts = pk.propose(args.objective, args.alternatives)
    descs = [pk.describe(a["layout"]) for a in alts]
    # Non-coding items (game master, playtester...): not packed; they can start after the waves of their deps.
    wave_of = {i: ch["wave"] for ch in descs[0]["chunks"] for i in ch["items"]}
    noncoding = []
    for i, it in sorted(pk.noncoding.items(), key=lambda t: idnum(t[0])):
        ws = [wave_of[d] for d in it["depends"] if d in wave_of]
        noncoding.append(dict(id=i, title=it["title"], size=it["size"], depends=it["depends"],
                              after_wave=max(ws) if ws else 0))
    # What the most-touched non-shared files cost: the same start and search with each declared shared.
    hub_rows = []
    if args.hubs and not args.emit_plan_skeleton:
        base = pk.evaluate(alts[0]["layout"])
        hubs = pk.hubs(args.hub_min)[:args.hubs]
        variants = [([f], f, len(its)) for f, its in hubs]
        if len(hubs) > 1:
            variants.append(([f for f, _ in hubs], "all %d above" % len(hubs), None))
        for files, label, n in variants:
            pk2 = Packer(dict(inv, shared=list(inv["shared"]) + files), tree, args, coeffs)
            e = pk2.evaluate(pk2.propose(args.objective, 1, only=alts[0]["start"])[0]["layout"])
            hub_rows.append(dict(file=label, items=n, owners=e["owners"] - base["owners"],
                                 waves=e["waves"] - base["waves"], slots=e["slots"] - base["slots"],
                                 reads=e["reads"] - base["reads"]))
    md = pk.model
    model = dict(start=args.start, budget=args.budget, margin=args.margin, own_cap=args.own_cap, max_new=args.max_new,
                 max_listed=args.max_listed, kappa=args.kappa, wave_overhead=args.wave_overhead,
                 slot_weight=args.slot_weight, carry=1.0, size_own=md["size_own"], size_n=md.get("size_n"),
                 turns=dict(pre=md["pre_turns"], pre_ctx_share=md["pre_ctx_share"], post_t0=md["post_t0"],
                            post_t1=md["post_t1"], r2=md.get("post_r2")), reads_r2=md.get("reads_r2"),
                 nominal_new_file=pk.nominal, stub=STUB_TOK, iface_ref=IFACE_REF_TOK, shared_list=SHARED_TOK,
                 partial=[PARTIAL_SHARE, PARTIAL_MIN], var_plan=pk.var_plan)
    if args.emit_plan_skeleton:
        title = "%s — Build plan (skeleton, alternative 1 of propose --objective %s)" % (
            inv["version"] or "<v>", args.objective)
        print(pk.skeleton(descs[0], title))
        return
    if args.json:
        for d in descs:
            d.pop("num")
        print(json.dumps(dict(inventory=args.inventory, commit=commit, objective=args.objective, model=model,
                              items=len(pk.items), dropped=pk.dropped, shared_lists=pk.shared, issues=pk.issues,
                              notes=pk.notes, noncoding=noncoding, hubs=hub_rows,
                              alternatives=[dict(start=a["start"], **d) for a, d in zip(alts, descs)]),
                         indent=1, default=sorted))
        return
    print("chunk-cost propose  %s  at %s  objective %s  (%d items%s)" % (
        args.inventory, commit[:10], args.objective, len(pk.items),
        ", dropped: " + ", ".join(pk.dropped) if pk.dropped else ""))
    print("model: lane peak = start %s + sum of own work (+ reads a later chunk adds), carry 1.0; budget %s on the "
          "planned peak (own work x %.2f margin); per chunk new <= %d, listed <= %d (stubs and shared lists apart), "
          "own work x margin <= %s; an L item alone; kappa %d lanes at once; wave overhead %s."
          % (k(args.start), k(args.budget), args.margin, args.max_new, args.max_listed, k(args.own_cap), args.kappa,
             k(args.wave_overhead)))
    print("own work: Size S %s / M %s / L %s (median variable part of measured chunks by changed lines, n=%s); "
          "unsized items: %s + %s/new + %s/edited. R2 of the plan-time variable part ~0.25: plan with the margin."
          % (k(md["size_own"]["S"]), k(md["size_own"]["M"]), k(md["size_own"]["L"]),
             "/".join(str(md.get("size_n", {}).get(s, "?")) for s in "SML"), k(pk.var_plan["w0"]),
             k(pk.var_plan["w_new"]), k(pk.var_plan["w_edited"])))
    r2s = md.get("reads_r2") or {}
    print("cache reads per owner = %.0f turns x %.2f x start + sum over chunks of (%.1f + %.2f/k own) turns x "
          "(start + carried + own/2); fit R2 %.2f with measured start and own work, %.2f from the size class alone."
          % (md["pre_turns"], md["pre_ctx_share"], md["post_t0"], md["post_t1"], r2s.get("measured", float("nan")),
             r2s.get("size_class", float("nan"))))
    print("duration: lane slots (one chunk = one slot), per wave the makespan of its lanes on kappa owners, summed.")
    if pk.shared:
        print("shared lists: " + ", ".join(pk.shared))
    if pk.issues:
        print("\ninventory issues:")
        for x in pk.issues:
            print("  - " + x)
    if pk.notes:
        print("\nnotes:")
        for x in pk.notes:
            print("  - " + x)
    for n, (a, d) in enumerate(zip(alts, descs)):
        e = d["figures"]
        print("\n== alternative %d: %d owners, %d waves, %d chunks, %d lane slots at kappa %d (~%d turns), "
              "projected cache reads %.1fM (incl. %d x %s wave overhead)"
              % (n + 1, e["owners"], e["waves"], e["chunks"], e["slots"], args.kappa, e["turns"], e["reads"] / 1e6,
                 e["waves"], k(args.wave_overhead)))
        st = a["start"]
        print("   (greedy start: items %s, lanes %s%s; then local moves)" % (
            "merged by affinity" if st["merge"] else "one per chunk", st["mode"],
            ", at most %d chunks per lane" % st["lane_max"] if st["lane_max"] else ""))
        print("   chunks:")
        for ch in d["chunks"]:
            print("     %-4s %-22s new %d%s listed %d  own %s (plan %s)%s" % (
                ch["id"], "+".join(ch["items"]), ch["new"], " stubs %d" % ch["stubs"] if ch["stubs"] else "",
                ch["listed"], k(ch["own"]), k(ch["plan_own"]),
                "  [%s]" % ", ".join(ch["tags"]) if ch["tags"] else ""))
        for wv in d["waves"]:
            print("   wave %d (%d lanes, makespan %d slots):" % (wv["wave"], len(wv["lanes"]), wv["makespan_slots"]))
            for ln in wv["lanes"]:
                print("     %s: %-24s peak %s (planned %s), reads %.1fM, ~%d turns" % (
                    ln["id"].split("-")[1], " → ".join(ln["chunks"]), k(ln["peak"]), k(ln["plan_peak"]),
                    ln["reads"] / 1e6, ln["turns"]))
        print("   critical path: " + " | ".join(d["critical_path"]))
        print("   relaxed: " + ("; ".join(d["relaxed"]) if d["relaxed"] else "none"))
    if noncoding:
        print("\nnot coding work (left out of the lanes; waves of alternative 1):")
        for x in noncoding:
            print("  %s %s (size %s): after wave %d (depends on %s)" % (
                x["id"], x["title"], x["size"] or "-", x["after_wave"], ", ".join(x["depends"]) or "none"))
    if hub_rows:
        print("\nhub files (non-shared, touched by %d+ items): change if each were declared a shared list "
              "(alternative 1's start and search, objective %s):" % (args.hub_min, args.objective))
        print("  %-44s %5s %7s %6s %6s %9s" % ("file", "items", "owners", "waves", "slots", "reads"))
        for h in hub_rows:
            print("  %-44s %5s %+7d %+6d %+6d %+8.1fM" % (h["file"], h["items"] or "", h["owners"], h["waves"],
                                                         h["slots"], h["reads"] / 1e6))
        print("  negative = the file rule on that file costs this much; 0 = it costs nothing here.")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="chunk-cost.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="static estimate per chunk, lane candidates, structured-field check")
    add_common(p)
    p.add_argument("--plan", required=True)
    p.add_argument("--at", help="commit (default HEAD)")
    p.add_argument("--coeffs", help="coefficients from calibrate")
    p.add_argument("--project", help="project whose measured fixed cost a v2 model uses (default: repo dir name)")
    p.add_argument("--carry", type=float, help="lane carry-over share (default: from the v2 coefficients)")
    add_est_opts(p)
    p.set_defaults(fn=cmd_plan)
    for name, fn, hlp in (("actual", cmd_actual, "measured cost per chunk from transcripts and merge diffs"),
                          ("intake", cmd_intake, "what entered each owner's context before its first edit"),
                          ("calibrate", cmd_calibrate, "fit fixed and variable cost, scope accuracy, carry-over")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("--sample", help="JSON list of projects (repo, transcript dirs, plans with releases)")
        p.add_argument("--project", help="with --sample: only this project")
        p.add_argument("--repo", help="without --sample: the checkout")
        p.add_argument("--plan", action="append", help="without --sample: a plan in the checkout (repeatable)")
        p.add_argument("--transcripts", action="append", help="without --sample: a transcript dir (repeatable)")
        p.add_argument("--name", help="without --sample: the project's directory name under ~/work "
                                      "(to recognise its worktree paths; default: the checkout's name)")
        p.add_argument("--cache", help="analysis cache (default: cache/chunk-cost.json beside the sample or checkout)")
        p.add_argument("--json", action="store_true")
        if name == "intake":
            p.add_argument("--bytes-per-token", type=float,
                           help="convert tool bytes to tokens with this ratio (default: fitted on the owners read)")
        if name == "calibrate":
            p.add_argument("--out", help="write coefficients JSON here")
            p.add_argument("--carry-default", type=float, default=0.3,
                           help="carry-over when fewer than 3 same-owner halves are measured (0.3)")
            p.add_argument("--mass-files", type=int, default=150,
                           help="chunks touching more files are left out of the variable fits (150)")
            p.add_argument("--mass-lines", type=int, default=15000,
                           help="chunks adding more lines are left out of the variable fits (15000)")
            add_est_opts(p)
        p.set_defaults(fn=fn)
    p = sub.add_parser("propose", help="pack an inventory's items into chunks, lanes and waves")
    add_common(p)
    p.add_argument("--inventory", required=True, help="specs/versions/<v>/inventory.md (inventory-format.md)")
    p.add_argument("--at", help="commit (default: the inventory's Base, else HEAD)")
    p.add_argument("--objective", choices=("cost", "duration", "balanced"), default="balanced")
    p.add_argument("--kappa", type=int, default=PROPOSE_DEFAULTS["kappa"], help="lanes in flight per wave (3)")
    p.add_argument("--budget", type=int, default=PROPOSE_DEFAULTS["budget"], help="owner peak budget (280000)")
    p.add_argument("--start", type=int, default=PROPOSE_DEFAULTS["start"],
                   help="owner context at its first edit (128000)")
    p.add_argument("--max-new", type=int, default=PROPOSE_DEFAULTS["max_new"])
    p.add_argument("--max-listed", type=int, default=PROPOSE_DEFAULTS["max_listed"])
    p.add_argument("--own-cap", type=int, default=PROPOSE_DEFAULTS["own_cap"],
                   help="max planned own work of a multi-item chunk (120000)")
    p.add_argument("--margin", type=float, default=PROPOSE_DEFAULTS["margin"],
                   help="planned own work = estimate x margin (1.25)")
    p.add_argument("--wave-overhead", type=int, default=PROPOSE_DEFAULTS["wave_overhead"],
                   help="cache-read tokens per wave for preflight, gate and sync (400000)")
    p.add_argument("--slot-weight", type=int, default=PROPOSE_DEFAULTS["slot_weight"],
                   help="balanced: cache-read tokens one lane slot of duration is worth (8000000)")
    p.add_argument("--alternatives", type=int, default=PROPOSE_DEFAULTS["alternatives"])
    p.add_argument("--coeffs", help="coefficients from calibrate (its propose section, var_plan)")
    p.add_argument("--project", help="use this project's plan-time variable fit for unsized items")
    p.add_argument("--file-cap", type=int, default=PROPOSE_DEFAULTS["file_cap"])
    p.add_argument("--hubs", type=int, default=5, help="what-if-shared report on the N most-touched files (5; 0 = off)")
    p.add_argument("--hub-min", type=int, default=4, help="a hub is touched by this many items or more (4)")
    p.add_argument("--emit-plan-skeleton", action="store_true",
                   help="print alternative 1 as a structured plan skeleton")
    p.set_defaults(fn=cmd_propose)
    p = sub.add_parser("map", help="code facts for a plan author: modules, sizes, imports, hubs")
    add_common(p)
    p.add_argument("--at", help="commit (default HEAD)")
    p.add_argument("--paths", nargs="+", help="limit to these directories")
    p.add_argument("--detail", action="append", help="per-file detail for this directory (repeatable)")
    p.add_argument("--top", type=int, default=15)
    p.set_defaults(fn=cmd_map)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
