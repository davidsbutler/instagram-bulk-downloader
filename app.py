import io
import re
import shutil
import tempfile
import threading
import time
import zipfile
from pathlib import Path

import instaloader
from flask import Flask, jsonify, render_template, request, send_file

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
loader_lock = threading.Lock()
USERNAME_RE = re.compile(r"^[A-Za-z0-9._]{1,30}$")


def clean_username(value):
    username = (value or "").strip().removeprefix("@").strip()
    if not USERNAME_RE.fullmatch(username):
        raise ValueError("Enter a valid Instagram username (letters, numbers, dots or underscores).")
    return username


def make_loader():
    return instaloader.Instaloader(
        quiet=True, download_comments=False, save_metadata=False,
        download_geotags=False, post_metadata_txt_pattern="",
        dirname_pattern="{target}", max_connection_attempts=1,
    )


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/profile")
def profile():
    try:
        username = clean_username(request.json.get("username"))
        with loader_lock:
            profile = instaloader.Profile.from_username(make_loader().context, username)
            if profile.is_private:
                return jsonify(error="This profile is private. Only public profiles are supported."), 403
            info = {"username": profile.username, "name": profile.full_name or profile.username,
                    "biography": profile.biography or "", "posts": profile.mediacount,
                    "followers": profile.followers, "avatar": profile.profile_pic_url}
        return jsonify(info)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except instaloader.exceptions.ProfileNotExistsException:
        return jsonify(error="That Instagram profile could not be found."), 404
    except Exception:
        return jsonify(error="Instagram did not allow this profile to be read right now. Try again later, or check the username and profile visibility."), 502


@app.post("/api/download")
def download():
    temp = tempfile.mkdtemp(prefix="profile-archive-")
    try:
        username = clean_username(request.json.get("username"))
        with loader_lock:
            loader = make_loader()
            profile = instaloader.Profile.from_username(loader.context, username)
            if profile.is_private:
                shutil.rmtree(temp, ignore_errors=True)
                return jsonify(error="This profile is private. Only public profiles are supported."), 403
            folder = Path(temp) / username
            folder.mkdir()
            # Download every available post, including carousel sidecars, video and Reels.
            for post in profile.get_posts():
                loader.download_post(post, target=str(folder))
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
            for file in Path(temp).rglob("*"):
                if file.is_file():
                    zf.write(file, file.relative_to(temp))
        archive.seek(0)
        response = send_file(archive, mimetype="application/zip", as_attachment=True,
                             download_name=f"{username}-instagram-posts.zip")
        response.call_on_close(lambda: shutil.rmtree(temp, ignore_errors=True))
        return response
    except ValueError as exc:
        shutil.rmtree(temp, ignore_errors=True)
        return jsonify(error=str(exc)), 400
    except instaloader.exceptions.ProfileNotExistsException:
        shutil.rmtree(temp, ignore_errors=True)
        return jsonify(error="That Instagram profile could not be found."), 404
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        return jsonify(error="Instagram blocked or interrupted the download. Public profile access can be rate limited; please try again later."), 502


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(__import__("os").environ.get("PORT", "5000")))
