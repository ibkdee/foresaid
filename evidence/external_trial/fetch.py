"""Download the published forms used in the trials and check each file against its recorded hash."""

import csv
import hashlib
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent


def main():
    folder = HERE / "forms"
    folder.mkdir(exist_ok=True)
    with (HERE / "sources.csv").open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        path = folder / row["name"]
        if not path.exists():
            url = urllib.parse.quote(row["url"], safe=":/")
            with urllib.request.urlopen(url, timeout=60) as response:
                path.write_bytes(response.read())
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise SystemExit(f"{path.name} does not match its recorded hash")
    print(f"{len(rows)} files ready")


if __name__ == "__main__":
    main()
