# Itch full render — round 5 (GitHub Actions)

Approved by Akash 2026-12-13 ("Still ঠিক আছে, full render করো").
1631 frames, 720x1280, 30 fps, Cycles 16 samples + OIDN. Voice 52.846s.

## Chunk plan
20 parallel matrix jobs, 81-82 frames each (ranges in workflow matrix).
Estimate per chunk: scene rebuild+finalize ~10-20 min + 82 frames.
At 90s/frame ≈ 2.1h render; at 150s ≈ 3.4h; at 200s ≈ 4.6h.
All under GitHub 6h job limit (timeout set 350 min).
NOTE: GitHub free ubuntu runners have limited vCPU; if a chunk times
out, re-dispatch — failed chunks only need their range re-run
(edit matrix or run 07_render_full.py -- A-B on any machine).

## Upload / dispatch steps (exact)
1. In repo 0xAkashic/zack-popcorn-test create branch `itch-round5`
   (or use a fresh repo; workflow is self-contained).
2. Upload the CONTENTS of this folder to the branch root, keeping paths:
   .github/workflows/itch-full-render.yml, package/*.py,
   package/gate_stills/APPROVED.txt, voice/vo_60s_sabbir.mp3,
   mpfb_loadpack.py, VIDEO-PLAN.md, README.md
   (GitHub web upload: "Add file > Upload files", drag all; .github
   folder must be included — if drag-drop drops it, create the workflow
   file manually via Actions > New workflow and paste its contents.)
3. Actions tab > "Itch full render (round5)" > Run workflow (branch itch-round5).
4. 20 jobs run in parallel. Each uploads artifact
   itch-frames-chunk-<n>-<range> (PNG frames k_XXXX.png, 30-day retention).
5. Download all 20 artifacts, merge PNGs into one frames/ folder,
   verify count = 1631 (k_0001..k_1631), then assemble locally
   (see ../assembly/ASSEMBLY.md in the itch project folder).

## Files
- .github/workflows/itch-full-render.yml — matrix render workflow
- package/common.py + 00..07 stage scripts (round-5 code)
- package/gate_stills/APPROVED.txt — gate approval (06/07 refuse without it)
- voice/vo_60s_sabbir.mp3 — final voice (06 checks duration 52.846s)
- mpfb_loadpack.py — MPFB asset-pack loader
- VIDEO-PLAN.md — shot/timing plan
