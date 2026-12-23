# Graph Report - dinh-vang-computer  (2026-12-23)

## Corpus Check
- 39 files · ~146,496 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .csv 1)

## Summary
- 17 nodes · 19 edges · 6 communities (2 shown, 4 thin omitted)
- Extraction: 63% EXTRACTED · 37% INFERRED · 0% AMBIGUOUS · INFERRED: 7 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4b10260a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- 4. CUSTOM PC BUILDING
- Skill
- 03 Chinh Sach Va Huong Dan
- Danh Sach Camera Quan Sat Bao 
- Danh_sach_may_in.md
- Gemini

## God Nodes (most connected - your core abstractions)
1. `Skill` - 8 edges
2. `1. ROUTING — LOAD ONLY MATCHING FILES` - 3 edges
3. `2. CONTEXT & FILE LOOKUP` - 3 edges
4. `3. PRODUCT FILTERING` - 3 edges
5. `4. CUSTOM PC BUILDING` - 3 edges
6. `5. POLICIES & SUPPORT` - 3 edges
7. `6. RESPONSE STYLE` - 3 edges
8. `7. STRICT GUARDRAILS & UPDATES` - 2 edges
9. `DINH VANG COMPUTER` - 2 edges
10. `Danh sách sản phẩm: Laptop VP - Gaming` - 1 edges

## Surprising Connections (you probably didn't know these)
- `3. PRODUCT FILTERING` --conceptually_related_to--> `4. CUSTOM PC BUILDING`  [INFERRED]
  SKILL.md → SKILL.md  _Bridges community 1 → community 0_

## Communities (6 total, 4 thin omitted)

### Community 0 - "4. CUSTOM PC BUILDING"
Cohesion: 0.50
Nodes (4): 4. CUSTOM PC BUILDING, 5. POLICIES & SUPPORT, 6. RESPONSE STYLE, 7. STRICT GUARDRAILS & UPDATES

### Community 1 - "Skill"
Cohesion: 0.70
Nodes (5): Skill, 1. ROUTING — LOAD ONLY MATCHING FILES, 2. CONTEXT & FILE LOOKUP, 3. PRODUCT FILTERING, DINH VANG COMPUTER

## Knowledge Gaps
- **2 isolated node(s):** `graphify`, `Gemini`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 8 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Skill` connect `Skill` to `4. CUSTOM PC BUILDING`?**
  _High betweenness centrality (0.150) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `1. ROUTING — LOAD ONLY MATCHING FILES` (e.g. with `2. CONTEXT & FILE LOOKUP` and `DINH VANG COMPUTER`) actually correct?**
  _`1. ROUTING — LOAD ONLY MATCHING FILES` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `graphify`, `Gemini` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Are the 2 inferred relationships involving `2. CONTEXT & FILE LOOKUP` (e.g. with `1. ROUTING — LOAD ONLY MATCHING FILES` and `3. PRODUCT FILTERING`) actually correct?**
  _`2. CONTEXT & FILE LOOKUP` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Are the 2 inferred relationships involving `3. PRODUCT FILTERING` (e.g. with `2. CONTEXT & FILE LOOKUP` and `4. CUSTOM PC BUILDING`) actually correct?**
  _`3. PRODUCT FILTERING` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Are the 2 inferred relationships involving `4. CUSTOM PC BUILDING` (e.g. with `3. PRODUCT FILTERING` and `5. POLICIES & SUPPORT`) actually correct?**
  _`4. CUSTOM PC BUILDING` has 2 INFERRED edges - model-reasoned connections that need verification._