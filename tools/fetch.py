"""Download a generated image to a file.  Usage: python tools/fetch.py <url> <out_path>"""

import pathlib
import sys

import requests

url, out = sys.argv[1], pathlib.Path(sys.argv[2])
out.parent.mkdir(parents=True, exist_ok=True)
r = requests.get(url, timeout=120)
r.raise_for_status()
out.write_bytes(r.content)
print(f"saved {out} ({len(r.content) // 1024} KB)")
