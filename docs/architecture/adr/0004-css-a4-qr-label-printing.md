# 0004 — Client-Side `qrcode` + CSS `@page { size: A4 }` Label Printing

- **Status:** Accepted
- **Date:** 2026-12-26

## Context

The legacy Appsmith app printed A4 QR label sheets using `jsPDF` loaded from an external CDN with default label dimensions `3 × 1 in`, `0.5 in` margins, `0.1 in` gap, `2` copies per box, and `QR = min(W, H) * 0.85 in`.

## Decision

Implement `/boxes/labels` (`BoxLabelsPrint.vue`) using the already-installed `qrcode` npm package and native CSS `@page { size: A4; margin: 0.5in; }` + `window.print()` with physical inch (`in`) units.

## Consequences

- Zero new dependencies and zero external CDN calls (works fully offline on LAN).
- Exact physical scaling matching legacy defaults (`3 × 1 in`, `2` copies) while allowing custom `W × H` per print run.
- Browser print preview handles pagination and PDF export natively.
