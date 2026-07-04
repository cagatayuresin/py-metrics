# Marketing & documentation assets

This directory contains static files referenced by the project README, docs,
and social previews.

| File | Purpose | Target size | Status |
|------|---------|-------------|--------|
| `logo.svg` | Primary logo (scalable, used in README banner) | — | ✅ |
| `social-preview.png` | GitHub social preview / OG image | 1280 × 640 px | ⏳ Phase 10 |
| `demo.gif` | Animated demo loop for README hero | ≤ 8 MB, 15–20 s | ⏳ Phase 10 |
| `screenshots/dashboard.png` | Dashboard (dark) | 1600 × 1000 px | ⏳ Phase 10 |
| `screenshots/insights.png` | Insights tab (heatmap + trend) | 1600 × 1000 px | ⏳ Phase 10 |
| `screenshots/compare.png` | Cross-repo comparison | 1600 × 1000 px | ⏳ Phase 10 |
| `screenshots/references.png` | Metric reference dictionary | 1600 × 1000 px | ⏳ Phase 10 |

## Recording the demo GIF

Use [LICEcap](https://www.cockos.com/licecap/) or [Kap](https://getkap.co/):

1. Start the app (`docker compose up --build`).
2. Open <http://localhost:3000> in an incognito window at 1600 × 1000 zoom = 100%.
3. Dark mode ON.
4. Record the following flow (≈ 18 s):
   1. Home page → click `Try a preset: Django`.
   2. Watch the live progress panel fill up.
   3. Click through to the dashboard.
   4. Open the **Insights** tab → hover the heatmap.
   5. Click **Export PDF**.
5. Target ≤ 12 fps to keep the file under 8 MB.

## Generating the social preview

1600 × 800 OG-style banner — Canva or Figma template. Keep:

- Logo on the left, title `PyMetrics` on the right.
- Tagline: *59 software metrics from any Python repo — research-grade, open-source.*
- Python-blue (#3776AB) gradient background, Python-yellow (#FFD43B) accent.
- Export as PNG, 1280 × 640, < 1 MB.

Upload via **Settings → Social preview** on the GitHub repo.
