---
trigger: model_decision
description: "Load when building, styling, refining, or auditing frontend UI, data visualizations, slide decks, Canvas/SVG/WebGL/3D animations, or rendered video and audio pipelines."
---

# Visual, Animation, and Media Verification Guide

- **Anchor visual intent first**: Before writing layout code or running batch renders, align on 1–2 concrete visual references or lock typography, color palette, spacing, hierarchy, and motion pacing in a lightweight style spec so every view stays coherent.
- **Match the right rendering stack**: Prefer crisp vector HTML/SVG or code-driven graphics for exact numbers, text, charts, and diagrams; reserve generative image models for organic textures and illustrations. Code-driven 2D/3D motion must respect real physical easing, framing depth, and legibility at actual viewing size—never crudely stretch static bitmaps as fake animation.
- **Closed-loop visual and audio verification**: Never declare visual or media work done based on compilation or unit tests alone. Before handoff:
  1. Render in a real browser or target pipeline at actual viewing dimensions and verify zero console/runtime errors.
  2. Directly inspect rendered screenshots, consecutive animation keyframes, and decoded video/audio tracks for layout clipping, typography rendering, temporal continuity, and A/V sync.
  3. For multi-page or batch visual fixes, build a reproducible automated inspection baseline, fix root causes in clusters, and re-run for zero regressions.
  4. Report engineering/console checks, static visual frame inspection, and dynamic motion/audio review as three separate verification results.
