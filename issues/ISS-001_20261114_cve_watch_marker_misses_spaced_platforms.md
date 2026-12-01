# Issue: cve-watch's item marker never matches platform names that contain a space

**ID:** `ISS-001_20261114_cve_watch_marker_misses_spaced_platforms`
**Ref:** `ISS-001`
**Date:** 2026-11-14
**Severity:** Medium
**Status:** Open
**Component:** `scripts/cve-watch.py`
**Affects:** `update_todo()` (ticking and reopening), `todo_markers()` (deduplication of new items), the open-item count in the projects listing, every project's `SECURITY_TODO.md` whose `.tech` names a platform with a space (e.g. `OpenSSH server and client`, `nginx (bastion web front, health-check status page)`), the `security-advisor` triage
**Seen on:** dev_team c652c30; `~/work/db_audit_gm/SECURITY_TODO.md` (sweep items found 2026-10-27 onwards)
**Reported by:** found while coding (the db_audit_gm security clean-up, 2026-11-14; the security advisor noticed the OpenSSH and nginx items never tick)

---

## Summary

Each `SECURITY_TODO.md` item ends with a marker `<!-- cve-watch:<key> -->`.
A platform finding's key is `<id>:platform/<name>`, where `<name>` is the
platform's name as written in `.tech`, spaces included. The regex that reads
markers back is `<!-- cve-watch:(\S+) -->`. It stops at the first space, so
it never matches those keys. Those items are invisible to the sweep:

- it never ticks them, whether they are fixed or accepted in `.tech`;
- it never reopens them;
- it leaves them out of the open count;
- it doesn't see them when deciding whether a finding is already listed.

In db_audit_gm, that is 30 open items: 15 OpenSSH and 15 nginx. Their 10
new `.tech` ignores (2026-11-14) will never tick them.

---

## What happens

### Expected

A sweep recognizes every item it wrote by its marker (the file's header says
so). It ticks an item when the finding is gone or accepted in `.tech`
("accepted risk in .tech <date>"), and it doesn't add an item already listed.

### Observed

- Items whose platform name has a space stay `- [ ]` forever. In
  db_audit_gm, every OpenSSH item is still open, even CVE-2008-3844, which
  has an `[[ignore]]` in `.tech`. Meanwhile `sudo`'s CVE-2025-32463 (no
  space) was ticked "accepted risk in .tech 2026-11-11".
- `cve-watch`'s projects listing undercounts "open in SECURITY_TODO.md".
- **Duplicates possible:** `todo_markers()` misses these keys, so the
  `f.key in markers` filter never skips them. Only the `seen` state stops
  them from being re-added. A run with `--all`, or a finding published
  inside the cutoff window, writes the item again on every sweep, and the
  sweep's report shows it as new each time.

### How to reproduce

1. ```
   python3 -c "import re; M=re.compile(r'<!-- cve-watch:(\S+) -->'); print(M.search('x <!-- cve-watch:CVE-2008-3844:platform/OpenSSH server and client -->'))"
   ```
   It prints `None`.
2. In `~/work/db_audit_gm`, run a sweep (`cve-watch --dry-run` for that
   project). CVE-2008-3844 is ignored in `.tech`, but it is not in the ticked
   list.
3. Guessed, not run: `cve-watch --all` on db_audit_gm appends a second copy
   of each OpenSSH and nginx item.

---

## Cause

**Confirmed**: read in the code, and shown by step 1.

```
scripts/cve-watch.py:80   MARK = re.compile(r"<!-- cve-watch:(\S+) -->")
scripts/cve-watch.py:592  key=f"{c['id']}:platform/{name}", ...   # name may hold spaces
scripts/cve-watch.py:716  ... <!-- cve-watch:{f.key} -->          # written with the spaces
scripts/cve-watch.py:733  m = MARK.search(line)                   # update_todo: no match -> skipped
scripts/cve-watch.py:768  {m.group(1) for m in MARK.finditer(...)} # todo_markers: key missing
scripts/cve-watch.py:949  if ... or f.key in markers: continue    # dedup misses it
scripts/cve-watch.py:1146 ... and MARK.search(line))              # open count misses it
```

### Where this pattern exists today

Every reader of `MARK` (lines 733, 768, 1146) fails the same way. Any
project whose `.tech` platform `name` has a space is affected. In
db_audit_gm, these are `OpenSSH server and client` and
`nginx (bastion web front, health-check status page)`. `OpenSSL`, `Python`
and `sudo` are not.

---

## Spec and intent

- Specs and decisions: `SECURITY_TODO.md`'s header (written by `cve-watch`):
  "the marker on each item is how later sweeps recognize it". The
  `security-advisor` agent's rules leave ticking to the sweep.
- Intent records: none recorded.
- Verdict: **code bug**.

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | High: every sweep, every spaced platform name |
| Impact | Medium: stale open items hide what is really open; accepted risks look untriaged; possible duplicates |
| Detectability | Low: no error; noticed only by reading the file |
| Current mitigation | the `seen` state limits duplicates; hand ticking |

---

## Recommended fix

**Short term:** `MARK = re.compile(r"<!-- cve-watch:(.+?) -->")`. The marker
always ends with ` -->`, and no key contains `-->`.

**Medium term:** after the fix, run one sweep on db_audit_gm and check that
its OpenSSH and nginx items with `.tech` ignores are ticked "accepted risk
in .tech", and that no item is duplicated (each marker appears once).

**Long term:** a key without spaces, such as a slug of the platform name or
its CPE. That would need existing markers migrated, so the regex fix is
enough.

**Test:** a unit test that round-trips `todo_line()`'s marker through `MARK`
for a platform name with spaces and parentheses. Add a case to
`update_todo()` where such an item, ignored in `.tech`, gets ticked.

---

## Extra data

db_audit_gm `SECURITY_TODO.md`, 2026-11-14: platform markers by name are
OpenSSL 19, OpenSSH server and client 15, nginx (…) 15, Python 10, sudo 2.
No duplicates today: the `seen` state has held so far.

---

## References

- `scripts/cve-watch.py:80, 592, 716, 733, 768, 949, 1146`
- `~/work/db_audit_gm/SECURITY_TODO.md`, `~/work/db_audit_gm/.tech`
  (ignores on branch `security-2026-11-14`, commit e3a065f)

---

## Change log

- **2026-11-14**: filed.
