"""
Higgsfield developer-API client for Brightbyte.

Uses the REST API at api.higgsfield.ai with YOUR API KEY (not the OAuth MCP), so it runs
completely headless in the autonomous pipeline. Flow: submit -> poll -> download.

Auth (run.ps1 loads these from .env):
    HIGGSFIELD_KEY_ID      = your key id
    HIGGSFIELD_KEY_SECRET  = your key secret
  (or a single  HIGGSFIELD_KEY = "id:secret")

Create a key at https://console.higgsfield.ai  (the full key is shown once — save it).
Docs: https://docs.higgsfield.ai
"""

import os
import time
import uuid
import random
import pathlib
import requests

BASE_URL = "https://api.higgsfield.ai"
DEFAULT_MODEL = "higgsfield-ai/soul/v2/standard"   # swap for the best illustration model on Day 3
TERMINAL = {"completed", "failed", "nsfw", "canceled"}


class HiggsfieldError(RuntimeError):
    pass


def _auth_header():
    kid = os.environ.get("HIGGSFIELD_KEY_ID")
    secret = os.environ.get("HIGGSFIELD_KEY_SECRET")
    if not (kid and secret):
        combo = os.environ.get("HIGGSFIELD_KEY", "")
        if ":" in combo:
            kid, secret = combo.split(":", 1)
    if not (kid and secret):
        raise HiggsfieldError(
            "Missing Higgsfield credentials. Set HIGGSFIELD_KEY_ID and HIGGSFIELD_KEY_SECRET "
            "(or HIGGSFIELD_KEY='id:secret') in your .env."
        )
    return f"Key {kid}:{secret}"


def generate_image(prompt, model=DEFAULT_MODEL, out_path=None, timeout=300, **params):
    """
    Generate one image from a text prompt.
    Returns a list of image URLs, OR, if out_path is given, downloads the first image there
    and returns its local path. Extra keyword args are passed through in the request body
    (e.g. future size/seed params once we confirm them against the Soul model reference).
    """
    auth = _auth_header()
    headers = {
        "Authorization": auth,
        "Content-Type": "application/json",
        "Idempotency-Key": str(uuid.uuid4()),   # safe to resubmit the same request on timeout
    }
    body = {"prompt": prompt, **params}
    submit_url = f"{BASE_URL}/{model.strip('/')}"
    deadline = time.time() + timeout

    # --- submit (handle queue-full / admission-control backpressure) ---
    while True:
        r = requests.post(submit_url, headers=headers, json=body, timeout=60)
        if r.status_code in (429, 503):
            wait = float(r.headers.get("Retry-After", 5))
            if time.time() + wait > deadline:
                raise HiggsfieldError(f"Higgsfield busy ({r.status_code}); gave up after {timeout}s.")
            time.sleep(wait)
            continue
        if r.status_code == 401:
            raise HiggsfieldError("Higgsfield rejected your credentials (401). Check HIGGSFIELD_KEY_ID/SECRET.")
        r.raise_for_status()
        break

    data = r.json()
    status_url = data.get("status_url") or f"{BASE_URL}/requests/{data['request_id']}/status"

    # --- poll (2s, x1.5 backoff, cap 10s, jitter) ---
    delay = 2.0
    result = {}
    while True:
        if time.time() > deadline:
            raise HiggsfieldError("Timed out waiting for Higgsfield to finish.")
        s = requests.get(status_url, headers={"Authorization": auth}, timeout=30)
        if s.status_code >= 500:
            time.sleep(delay + random.uniform(0, 0.5)); delay = min(delay * 1.5, 10.0); continue
        if s.status_code == 404:
            raise HiggsfieldError("Status 404 — the request id was not found.")
        s.raise_for_status()
        result = s.json()
        if result.get("status") in TERMINAL:
            break
        time.sleep(delay + random.uniform(0, 0.5))
        delay = min(delay * 1.5, 10.0)

    status = result.get("status")
    if status != "completed":
        raise HiggsfieldError(f"Generation ended as '{status}' (no image returned). Prompt: {prompt[:80]}")

    urls = [img["url"] for img in result.get("images", []) if img.get("url")]
    if not urls:
        raise HiggsfieldError("Completed but no image URL was returned.")

    if out_path:
        out = pathlib.Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        img = requests.get(urls[0], timeout=120)
        img.raise_for_status()
        out.write_bytes(img.content)
        return str(out)
    return urls


if __name__ == "__main__":
    print(generate_image(
        "A friendly rounded retro-futurist toy robot waving hello, children's book illustration, "
        "mint and peach pastel, soft clean background",
        out_path="books/_test/smoke.png",
    ))
