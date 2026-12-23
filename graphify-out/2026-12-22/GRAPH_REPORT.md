# Graph Report - dinh-vang-computer  (2026-12-22)

## Corpus Check
- 39 files · ~145,760 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .csv 1)

## Summary
- 27 nodes · 29 edges · 5 communities (1 shown, 4 thin omitted)
- Extraction: 76% EXTRACTED · 24% INFERRED · 0% AMBIGUOUS · INFERRED: 7 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4b10260a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Skill
- Danh_sach_laptop.md
- Danh_sach_man_hinh_may_tinh.md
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
- None detected - all connections are within the same source files.

## Import Cycles
- None detected.

## Communities (5 total, 4 thin omitted)

### Community 1 - "Skill"
Cohesion: 0.42
Nodes (9): Skill, 1. ROUTING — LOAD ONLY MATCHING FILES, 2. CONTEXT & FILE LOOKUP, 3. PRODUCT FILTERING, 4. CUSTOM PC BUILDING, 5. POLICIES & SUPPORT, 6. RESPONSE STYLE, 7. STRICT GUARDRAILS & UPDATES (+1 more)

## Knowledge Gaps
- **2 isolated node(s):** `graphify`, `Gemini`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 17 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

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