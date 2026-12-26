"""Download the official GraphCast weights, normalization stats and ERA5 sample.

Resumable (HTTP Range), and every file is checked against the md5 and size that
Google Cloud Storage publishes for it. Stdlib only, so it runs before the
environment is built.

    python scripts/download_assets.py [--only model|era5]
"""
import argparse
import base64
import concurrent.futures
import hashlib
import json
import pathlib
import shutil
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
BUCKET = "dm_graphcast"
PIECE = 16 << 20
ASSETS = {
    "model": {
        "graphcast/params/GraphCast_small - ERA5 1979-2015 - resolution 1.0 - pressure levels 13 - mesh 2to5 - precipitation input and output.npz":
            "models/graphcast_small/params.npz",
        "graphcast/stats/mean_by_level.nc": "models/normalization/mean_by_level.nc",
        "graphcast/stats/stddev_by_level.nc": "models/normalization/stddev_by_level.nc",
        "graphcast/stats/diffs_stddev_by_level.nc": "models/normalization/diffs_stddev_by_level.nc",
        "LICENSE": "models/LICENSE",
    },
    "era5": {
        "graphcast/dataset/source-era5_date-2022-01-01_res-1.0_levels-13_steps-40.nc":
            "data/raw/source-era5_date-2022-01-01_res-1.0_levels-13_steps-40.nc",
    },
}


def md5_b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(hashlib.file_digest(f, "md5").digest()).decode()


def fetch(blob, dest, attempts=8):
    quoted = urllib.parse.quote(blob, safe="")
    meta_url = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o/{quoted}"
    for attempt in range(attempts):
        try:
            meta = json.load(urllib.request.urlopen(meta_url, timeout=30))
            break
        except OSError as e:
            print(f"  metadata: {e}; retrying", flush=True)
            time.sleep(2 ** attempt)
    else:
        raise SystemExit(f"FAILED to reach {BUCKET} for {dest.name}")
    size, md5 = int(meta["size"]), meta["md5Hash"]
    record = {"file": dest.relative_to(ROOT).as_posix(), "source": f"gs://{BUCKET}/{blob}",
              "bytes": size, "md5_base64": md5, "gcs_updated": meta["updated"]}
    if dest.exists() and dest.stat().st_size == size and md5_b64(dest) == md5:
        print(f"ok (cached)  {dest.name}")
        return record

    pieces_dir = dest.with_name(dest.name + ".parts")
    pieces_dir.mkdir(parents=True, exist_ok=True)

    def piece(start):
        end = min(start + PIECE, size) - 1
        path = pieces_dir / f"{start:012d}"
        for attempt in range(attempts):
            have = path.stat().st_size if path.exists() else 0
            if start + have > end:
                return path
            try:
                req = urllib.request.Request(
                    meta_url + "?alt=media", headers={"Range": f"bytes={start + have}-{end}"})
                with urllib.request.urlopen(req, timeout=30) as r, open(path, "ab") as f:
                    if r.status != 206:
                        raise OSError(f"server ignored Range (status {r.status})")
                    while chunk := r.read(1 << 18):
                        f.write(chunk)
            except OSError as e:
                print(f"  piece {start // PIECE}: {e}; resuming", flush=True)
                time.sleep(2 ** attempt)
        raise SystemExit(f"FAILED download: {dest.name} (finished pieces kept; re-run to resume)")

    joined = pieces_dir / "joined"
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        paths = list(pool.map(piece, range(0, size, PIECE)))
    with open(joined, "wb") as out:
        for path in paths:
            with open(path, "rb") as f:
                shutil.copyfileobj(f, out)
    intact = joined.stat().st_size == size and md5_b64(joined) == md5
    if intact:
        joined.replace(dest)
    shutil.rmtree(pieces_dir)
    if not intact:
        raise SystemExit(f"FAILED integrity check: {dest.name} (pieces removed; re-run)")
    print(f"ok           {dest.name}  {size / 1e6:.1f} MB, md5 verified")
    return record


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", choices=ASSETS)
    only = ap.parse_args().only
    manifest = ROOT / "data/metadata/manifest.json"
    known = {r["file"]: r for r in json.loads(manifest.read_text())} if manifest.exists() else {}
    for group in [only] if only else ASSETS:
        for blob, dest in ASSETS[group].items():
            record = fetch(blob, ROOT / dest)
            known[record["file"]] = record
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(list(known.values()), indent=2))
