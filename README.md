# yuyangw.github.io

Personal academic homepage for Yuyang Wang.

## Updating Content

- Edit `data/profile.json` for bio, role, or links.
- Edit `data/publications.json` to add or update papers (set `"selected": true` and provide a thumbnail in `assets/img/thumbs/` for featured papers).
- Rebuild static files:

```bash
python3 scripts/build.py
```

Open `index.html` directly in a browser to preview, then push to `master` to auto-deploy via GitHub Actions.
