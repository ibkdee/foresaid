"""Fetch exact upstream files and verify Git blob IDs. No study participant data."""

import hashlib, json, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for sub, repo, ref, manifest, folder in [
    ("quix", "jkoppel/QuixBugs", "4257f44b0ff1181dedaedee6a447e133219fcebf", "sources.json", "upstream"),
    (
        "cdc",
        "CDCgov/Malaria_Branch",
        "10bc5486fccea1347edd621499930fff1310e208",
        "source_manifest.json",
        "forms",
    ),
]:
    for item in json.loads((ROOT / sub / manifest).read_text()):
        name = item["path"]
        dest = ROOT / sub / folder / (Path(name).name if sub == "cdc" else name)
        data = urllib.request.urlopen(f"https://raw.githubusercontent.com/{repo}/{ref}/{name}").read()
        assert (
            hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == item["sha"]
        ), name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
