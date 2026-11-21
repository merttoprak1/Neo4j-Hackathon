---
title: 'Copy the build and inspection Cypher exactly'
type: feature
ticket: '2'
created: '2026-11-21'
status: built
baseline_revision: '9e5393401df4e693a2d749d799eac8da029f9c40'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `kitwise/queries.py` does not exist, so a later build has no schema statements, no build Cypher, and no inspection or fingerprint statements. Those texts have to match the spec, because a later story runs them and must not rewrite them.

**Approach:** Create `kitwise/queries.py` only. Copy the §6.2 Python schema tuple exactly. Store each `// NAME` block from the §6.2 and §6.3 Cypher fences as a Python string constant of that name, and the string value is that block's text. Do not run the statements.

## Boundaries & Constraints

**Always:** `SCHEMA_STATEMENTS` is the §6.2 Python fence, unchanged. Each other constant's value equals its `// NAME` block from the fence: the comment line plus the statement lines, with the blank line that only separates blocks left out. The module starts with `from __future__ import annotations` so it matches the repo rule. The file parses as Python.

**Never:** Do not edit `CODEX_SPEC.md`. Do not add §8.3 evaluation Cypher, `store.py`, the build script, or a `.rl` file. Do not execute these statements against a store. Do not reformat the Cypher inside the strings.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Schema tuple | §6.2 Python fence | `SCHEMA_STATEMENTS` in `queries.py` equals that fence body | Any edited constraint text fails the check |
| Build blocks | 22 `// NAME` blocks in the §6.2 Cypher fence | Each name is a string constant whose value is that block | A missing name or a changed statement fails the check |
| Inspection blocks | 5 `// NAME` blocks in the §6.3 fence | `STATS_LABELS`, `STATS_RELATIONSHIPS`, `STATS_TOTALS`, `FINGERPRINT_NODES`, and `FINGERPRINT_RELATIONSHIPS` match those blocks | A missing or rewritten block fails the check |
| Module loads | `kitwise/queries.py` | `ast.parse` succeeds and the future import is present | A syntax error fails the check |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 661–674 — Python fence. Copy that assignment into `kitwise/queries.py` as `SCHEMA_STATEMENTS`. Eleven `CREATE CONSTRAINT` strings.
- `CODEX_SPEC.md` lines 677–823 — Cypher fence of the build statements. Line 825 says to store each `// NAME` block as a Python string constant of that name. The names, in order, are `CREATE_BRANDS`, `CREATE_MOUNTS`, `CREATE_SENSOR_FORMATS`, `CREATE_IMAGE_CIRCLE_COVERS`, `CREATE_BATTERY_STANDARDS`, `CREATE_CARD_FORMATS`, `CREATE_SPEED_CLASSES`, `CREATE_SPEED_CLASS_MEETS`, `CREATE_BODIES`, `CREATE_BODY_4K_NEEDS`, `CREATE_LENSES`, `CREATE_ADAPTERS`, `CREATE_BATTERIES`, `CREATE_CHARGERS`, `CREATE_MEMORY_CARDS`, `CREATE_CARD_RATINGS`, `CREATE_ALIASES`, `CREATE_LISTINGS`, `CREATE_OFFERS`, `CREATE_UNRESOLVED`, `CREATE_SUGGESTIONS`, `CREATE_KITS`.
- `CODEX_SPEC.md` lines 829–853 — Cypher fence of the inspection and fingerprint statements. Same rule. Names: `STATS_LABELS`, `STATS_RELATIONSHIPS`, `STATS_TOTALS`, `FINGERPRINT_NODES`, `FINGERPRINT_RELATIONSHIPS`.
- `kitwise/__init__.py` and `kitwise/__main__.py` already exist from story 1.1. Do not change them. `kitwise/queries.py` does not exist yet.
- epic-engine later adds §8.3 to this same file and must not rewrite these constants. This story stops at §6.3.

## Tasks & Acceptance

**Execution:**
- [ ] `kitwise/queries.py` -- future import, then `SCHEMA_STATEMENTS` copied from the §6.2 Python fence, then one triple-quoted constant per `// NAME` block in §6.2 and §6.3 -- the Cypher text inside each string is the fence block

**Acceptance Criteria:**
- Given `queries.py`, when it is parsed, then it is valid Python and begins with `from __future__ import annotations`.
- Given the §6.2 Python fence, when `SCHEMA_STATEMENTS` is read from the module, then its source text equals that fence.
- Given each `// NAME` block in the §6.2 and §6.3 Cypher fences, when the matching constant is evaluated, then its value equals that block.
- Given the module, when its constant names are listed, then they are `SCHEMA_STATEMENTS` plus those 27 blocks, and no other uppercase names.

## Implementation Notes

## Plan Change Log

## Review Triage Log

- quick review reported no findings. The schema tuple and all 27 Cypher blocks match the spec fences, and the module has no other uppercase names.

## Design Notes

Use triple-quoted strings so the Cypher is not escaped. A block is the `// NAME` line plus the following statement lines, and not the blank line before the next `// NAME`. That blank line is only a separator in the fence. The closing quotes sit on the next line, so the string value ends with a newline after the last statement. The check expects that newline. The comment line stays in the string, because `//` is a Cypher comment.

## Verification

**Commands:**
- `python3 -c "import ast,pathlib; t=pathlib.Path('CODEX_SPEC.md').read_text().splitlines(); q=chr(96)*3
def fences(a,b):
 i=next(n for n,l in enumerate(t) if l.startswith(a)); j=next(n for n,l in enumerate(t) if l.startswith(b)); out=[]
 while i<j:
  if t[i].startswith(q):
   i+=1; body=[]
   while t[i]!=q: body.append(t[i]); i+=1
   out.append(body)
  i+=1
 return out
f=fences('### 6.2','### 6.4'); schema='\n'.join(f[0]); cy=f[1]+f[2]; blocks=[]; cur=None
for line in cy:
 if line.startswith('// '):
  if cur: blocks.append(cur)
  cur=[line]
 elif cur is not None and line!='': cur.append(line)
if cur: blocks.append(cur)
src=pathlib.Path('kitwise/queries.py').read_text(); ast.parse(src); assert src.startswith('from __future__ import annotations'); assert schema in src
ns={}; exec(compile(src,'kitwise/queries.py','exec'), ns)
schema_ns={}; exec(schema, schema_ns); assert ns['SCHEMA_STATEMENTS']==schema_ns['SCHEMA_STATEMENTS']
for b in blocks:
 name=b[0][3:].strip(); assert ns[name]=='\n'.join(b)+'\n', name
names=['SCHEMA_STATEMENTS']+[b[0][3:].strip() for b in blocks]; assert sorted(k for k in ns if k.isupper())==sorted(names); print('queries ok', len(names))"` -- expected: prints `queries ok 28`
