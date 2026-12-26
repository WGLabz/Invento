# Workflows

## 1. Quick Restock (`+ Stock`)

From `/components`, click the **`+`** icon button on any component row:

1. Enter **Quantity to add** (autofocused, defaults to `1`).
2. Optionally adjust **Unit cost** (pre-filled with current average price).
3. Press **Enter** or click **Add stock** — records a delivered order line and updates stock immediately.

## 2. Quick Consume for a Project (`− Use`)

From `/components`, click the **`−`** icon button on any component row:

1. Pick a **Target** (active project or **General usage** — last selection is remembered).
2. Enter **Quantity used** (shows an amber warning if it exceeds current stock).
3. Press **Enter** or click **Log usage**.

## 3. Zero-Navigation Quick Add

- **Topbar `+ Add` menu:** create a Component, Storage Box, Category, Vendor, or start a Purchase Order from any screen.
- **Command Palette (`Ctrl+K`):** search components, boxes, projects, and vendors; typing 2+ characters also offers instant `Add component`, `Add storage box`, and `Add category` actions pre-filled with your query.
- **Inline Category & Box creation:** inside the Component dialog, click `+` next to Category or Storage Box to create and auto-select without closing the form.

## 4. A4 Box QR Label Printing

Open **Storage Boxes → Print labels** (`/boxes/labels`):

- Select boxes (or **All**), set physical label **Width × Height** in inches (legacy default `3 × 1 in`), and **Copies** (default `2`).
- QR codes scale to `min(W, H) * 0.85 in`; bold `box_code` and `box_label` scale to `min(W, H) * 10 pt`.
- Click **Print A4** — uses CSS `@page { size: A4; margin: 0.5in; }` for accurate physical print sizing.
