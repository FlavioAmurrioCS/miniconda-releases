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
  SHA256) and writes `site/data.json`. It also resolves the newest conda
  release into a `latest` block (`{ "conda": "...", "files": [...] }`) so
  clients don't have to parse versions themselves.
- **`site/index.html`** — a static page that loads `data.json` and renders a
  table you can sort by any column and filter by Python version, OS, arch,
  type, or filename text. Click a SHA to copy it.
- **`.github/workflows/pages.yml`** — runs `build.py` on a daily schedule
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

- GitHub Actions cron is **UTC only**. The schedule lives in `pages.yml` (see
  the comment there for how to map it to your local time).
- `site/data.json` is a build artifact (git-ignored); it is regenerated on every
  deploy.

## Scripting / automation

Latest Linux installers in the browser:
<https://flavioamurriocs.github.io/miniconda-releases/?os=Linux&arch=x86_64&latest=1>

`build.py` pre-computes the newest conda release into a `latest` block, so the
version is a single field — no client-side parsing needed:

```bash
URL=https://flavioamurriocs.github.io/miniconda-releases/data.json

# newest conda release, e.g. 26.3.2-2
curl -s "$URL" | jq -r '.latest.conda'

# every installer at that release (filter however you like)
curl -s "$URL" | jq -r '.latest.files[] | select(.os=="Linux" and .arch=="x86_64") | .filename'
```

Construct a download URL from that version. Note: `PYTHON_VERSION` has **no dot**
(`313`, not `3.13`) and the OS is **case-sensitive** (`Linux` / `MacOSX` /
`Windows`):

```bash
URL=https://flavioamurriocs.github.io/miniconda-releases/data.json
CONDA_RELEASE=$(curl -s "$URL" | jq -r '.latest.conda')
PYTHON_VERSION=313
OS=Linux
ARCH=x86_64

FILE="Miniconda3-py${PYTHON_VERSION}_${CONDA_RELEASE}-${OS}-${ARCH}.sh"
echo "https://repo.anaconda.com/miniconda/${FILE}"
```

No `jq`? The same version with the Python stdlib:

```bash
curl -s "$URL" | python3 -c "import sys,json; print(json.load(sys.stdin)['latest']['conda'])"
```
