# Postbox — public Instagram profile archive

A small Flask app for looking up public Instagram profiles and downloading available posts into a ZIP. It uses Instaloader without an Instagram login.

## Run locally

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000.

## Deploy to Render

This repository includes `render.yaml`. Push it to GitHub, then in Render choose **New + → Blueprint**, connect the repository and apply the blueprint. The free web service may sleep when idle. Instagram can rate-limit or block unauthenticated requests, so availability is controlled by Instagram and cannot be guaranteed by the app.

Use only for content you have permission to archive. Respect Instagram's terms and creators' rights.
