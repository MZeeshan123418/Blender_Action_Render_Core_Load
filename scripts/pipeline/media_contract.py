"""Small deterministic media-encoding rules shared by CI and tests."""
from __future__ import annotations

import argparse
from fractions import Fraction


def gop_size_from_fps(fps: str | int | float) -> int:
    """Return a positive integer GOP size close to one second of output.

    FFmpeg's -g/-keyint_min options take integer frame counts, not rational
    rate strings such as 24000/1001. Keep the media frame rate rational in all
    other places; only this codec interval is rounded to the nearest frame.
    """
    try:
        rate = Fraction(str(fps))
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"invalid frame rate: {fps!r}") from exc
    if rate <= 0:
        raise ValueError("frame rate must be positive")
    return max(1, round(float(rate)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fps", required=True)
    args = parser.parse_args()
    print(gop_size_from_fps(args.fps))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
