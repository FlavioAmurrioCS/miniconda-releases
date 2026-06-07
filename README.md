# miniconda-releases

A daily-updated, **sortable and filterable** view of the Miniconda installers
published at <https://repo.anaconda.com/miniconda/>.

Behind a corporate proxy/artifact mirror you often can't browse the upstream
index to see what the latest installer is. This repo scrapes that index once a
day and publishes it as a GitHub Pages site so you can quickly find, e.g., the
newest Miniconda for **Python 3.11 on Linux x86_64** and copy its exact
filename / SHA256 to request through your artifact factory.

## How it works

- **`scripts/build.py`** — fetches the upstream HTML index (Python stdlib only,
  no dependencies), decodes each filename into structured fields
  (distribution, Python version, conda version, OS, arch, type, size, date,
  SHA256) and writes `site/data.json`.
- **`site/index.html`** — a static page that loads `data.json` and renders a
  table you can sort by any column and filter by Python version, OS, arch,
  type, or filename text. Click a SHA to copy it.
- **`.github/workflows/pages.yml`** — runs `build.py` daily at **07:00 UTC**
  (`workflow_dispatch` for manual runs too) and deploys `site/` to GitHub Pages.

## One-time setup

1. Push this repo to GitHub.
2. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
3. Trigger the workflow once (Actions tab → *Build and deploy…* → *Run
   workflow*), or just wait for the next scheduled run.

The site will be served at `https://<user>.github.io/miniconda-releases/`.

## Local preview

```sh
python3 scripts/build.py        # writes site/data.json
python3 -m http.server -d site  # open http://localhost:8000
```

## Notes

- GitHub Actions cron is **UTC only**. See the comment in `pages.yml` for how to
  shift `07:00` to your local time.
- `site/data.json` is a build artifact (git-ignored); it is regenerated on every
  deploy.
