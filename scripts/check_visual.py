#!/usr/bin/env python3
"""Compare review-approved screenshot thumbnails against new CI captures.

The original screenshot dimensions and normalized RGB samples are checked.
A modest per-image tolerance allows rasterization differences but catches
large movement, missing artwork, broken styling and other layout changes.
"""
import argparse
import base64
import json
from pathlib import Path
import sys
import zlib

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_SIZE = (64, 48)
CHANNEL_DELTA = 32
MAX_MEAN = 6.0
MAX_CHANGED_FRACTION = 0.10


def sample(path):
    with Image.open(path) as im:
        return im.size, im.convert("RGB").resize(SAMPLE_SIZE, Image.Resampling.LANCZOS).tobytes()


def metrics(expected, actual):
    if len(expected) != len(actual) or not expected or len(expected) % 3:
        raise ValueError("invalid RGB sample size")
    deltas = [abs(a-b) for a,b in zip(expected, actual)]
    mean = sum(deltas) / len(deltas)
    changed = sum(max(deltas[i:i+3]) > CHANNEL_DELTA for i in range(0,len(deltas),3))
    return mean, changed / (len(deltas)//3)


def compare(screenshot_dir, baseline):
    if baseline["sample_size"] != list(SAMPLE_SIZE):
        raise ValueError("unsupported baseline sample size")
    if not baseline["screenshots"]:
        raise ValueError("empty visual baseline")
    results = []
    for name, record in sorted(baseline["screenshots"].items()):
        result = {"screenshot": name}
        try:
            size, actual = sample(screenshot_dir / name)
            expected = zlib.decompress(base64.b64decode(record["rgb_zlib_base64"], validate=True))
            if len(expected) != SAMPLE_SIZE[0]*SAMPLE_SIZE[1]*3:
                raise ValueError("invalid stored RGB sample")
            mean, changed = metrics(expected, actual)
            result.update(mean_channel_delta=round(mean, 4), changed_pixel_fraction=round(changed, 4))
            if tuple(record["size"]) != size:
                result["error"] = f"dimensions changed: {record['size']} -> {list(size)}"
            elif mean > MAX_MEAN or changed > MAX_CHANGED_FRACTION:
                result["error"] = "visual difference exceeds threshold"
        except (OSError, ValueError, zlib.error) as exc:
            result["error"] = str(exc)
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("screenshots", type=Path, help="browser screenshot output directory")
    args = parser.parse_args()
    baseline = json.loads((ROOT/"docs/visual-baseline.json").read_text(encoding="utf-8"))
    results = compare(args.screenshots, baseline)
    failures = [r for r in results if "error" in r]
    (args.screenshots/"visual-regression.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    print(f"Visual regression: {len(results)} screenshots, {len(failures)} failures")
    for failure in failures:
        print("ERROR", json.dumps(failure))
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
