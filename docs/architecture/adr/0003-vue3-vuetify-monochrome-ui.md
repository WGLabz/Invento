# 0003 — Compact Vue 3 + Vuetify 3 Monochrome UI with Semantic Stock Badges

- **Status:** Accepted
- **Date:** 2026-12-26

## Context

A home electronics lab tracks hundreds of small parts. Spacious consumer dashboards waste screen real estate, and purely monochrome stock badges hide urgent low-stock / out-of-stock warnings.

## Decision

Adopt a flat, hairline-bordered, **compact** layout (`12px 16px` container padding, `44px` topbar, `18px` headings, `34px` table rows) with monochrome chrome, paired with **semantic green / amber / red** `StatusBadge` variants exclusively for stock status (`>=10`, `1-9`, `<=0`) in both light and dark themes.

## Consequences

- More rows visible per screen without scrolling.
- Immediate visual distinction for low-stock and out-of-stock parts.
- Low-click workflows (`+` restock, `−` consume, global `+ Add`, `Ctrl+K` quick create).
