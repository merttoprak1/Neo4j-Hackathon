---
title: 'Copy the seed catalog and listings exactly'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
baseline_revision: '83f3ddd9e555a127b4674e5fe5e4d5513102fd2f'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The repo has no seed files, so a later build cannot load the catalog or the demo listings. The graph's 105 products and the L01–L14 texts have to match the spec character for character.

**Approach:** Copy the two JSON fences in CODEX_SPEC.md §5 into `data/seed/catalog.json` and `data/seed/listings.json`. Do not re-serialize them. Do not build the store.

## Boundaries & Constraints

**Always:** The file bytes are the fence body, including its indentation, with no trailing change from a JSON library. Both files must load as JSON. Product count is the sum of bodies, lenses, adapters, batteries, chargers, and memory cards, and that sum is 105. Listing ids are L01 through L14 in that order.

**Never:** Do not edit CODEX_SPEC.md. Do not add queries, the store, the build script, or a `.rl` file. Do not add products, aliases, or listing text that the fence does not already contain.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Catalog loads | `data/seed/catalog.json` as copied | JSON object whose six product arrays sum to 105 | A parse error or a count other than 105 fails the check |
| Listings load | `data/seed/listings.json` as copied | Fourteen listings, ids L01–L14, and eight kits kit-a through kit-h | A missing id or a reordered list fails the check |
| Exact copy | Fence body compared with the file | The two texts are equal | Any formatter difference fails the check |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 385–578 — the `json` fence under §5.1. Copy that body to `data/seed/catalog.json`. Top-level keys are brands, mounts, sensor_formats, image_circle_covers, battery_standards, card_formats, speed_classes, speed_class_meets, bodies (24), lenses (46), adapters (8), batteries (8), chargers (8), memory_cards (11), ambiguous_aliases. There is no `products` key. 24+46+8+8+8+11 = 105.
- `CODEX_SPEC.md` lines 584–613 — the `json` fence under §5.2. Copy that body to `data/seed/listings.json`. It holds `listings` L01–L14 and `kits` kit-a–kit-h.
- `data/` — does not exist yet. Create `data/seed/` only. Leave the spec and `kitwise/` unchanged.
- `.gitignore` already ignores `data/.building-*.rl`. It does not ignore `data/seed/`. The seed files are meant to be committed.

## Tasks & Acceptance

**Execution:**
- [ ] `data/seed/catalog.json` -- write the §5.1 fence body exactly -- the catalog must not be reformatted
- [ ] `data/seed/listings.json` -- write the §5.2 fence body exactly -- the listing texts are the demo, including punctuation and emoji

**Acceptance Criteria:**
- Given the two files, when each is loaded as JSON, then both parse.
- Given the catalog, when the six product arrays are counted, then the sum is 105.
- Given the listings file, when the listing ids are read in order, then they are L01 through L14, and the kit ids are kit-a through kit-h.
- Given each file, when it is compared with its fence body in CODEX_SPEC.md, then the texts are equal.

## Implementation Notes

## Plan Change Log

## Review Triage Log

- quick review reported no findings. The seed files match the §5 fences, the product count is 105, and the listing ids are L01–L14.

## Design Notes

Copy the fence text. `json.dumps` would change spacing and key order, and the story says unchanged. A later story builds the store from these files. This story stops when the files match the spec.

## Verification

**Commands:**
- `python -c "import json,pathlib,re; t=pathlib.Path('CODEX_SPEC.md').read_text(); c=t[t.find('## 5. Seed data'):]; f=chr(96)*3; b=re.findall(f+'json\\n(.*?)'+f, c, re.S); cat,lst=b[0],b[1]; p=pathlib.Path; assert p('data/seed/catalog.json').read_text()==cat; assert p('data/seed/listings.json').read_text()==lst; d=json.loads(cat); n=sum(len(d[k]) for k in ('bodies','lenses','adapters','batteries','chargers','memory_cards')); assert n==105, n; ids=[x['id'] for x in json.loads(lst)['listings']]; assert ids==[f'L{i:02d}' for i in range(1,15)]; print('seed json ok', n)"` -- expected: prints `seed json ok 105`
