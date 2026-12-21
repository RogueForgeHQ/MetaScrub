"""MetaScrub — local photo metadata viewer & remover.

Scan an image to see what it reveals (GPS location, camera, date/time),
then scrub the EXIF metadata — everything stays on your machine, nothing
is uploaded anywhere.

Usage:
    python metascrub.py scan    image.jpg
    python metascrub.py scrub   image.jpg [--output clean.jpg]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS


# ---------------------------------------------------------------------------
# GPS helpers
# ---------------------------------------------------------------------------

def _to_degrees(value: tuple) -> float:
    """Convert EXIF GPS (degrees, minutes, seconds) tuple to decimal degrees."""
    d, m, s = value
    return float(d) + (float(m) / 60.0) + (float(s) / 3600.0)


def get_gps_coords(gps_info: dict) -> dict[str, float] | None:
    """Return {lat, lon} in decimal degrees from EXIF GPSInfo, or None."""
    if not gps_info:
        return None

    lat = gps_info.get("GPSLatitude")
    lat_ref = gps_info.get("GPSLatitudeRef")
    lon = gps_info.get("GPSLongitude")
    lon_ref = gps_info.get("GPSLongitudeRef")

    if not all([lat, lat_ref, lon, lon_ref]):
        return None

    try:
        latitude = _to_degrees(lat)
        if lat_ref in ("S", "s"):
            latitude = -latitude

        longitude = _to_degrees(lon)
        if lon_ref in ("W", "w"):
            longitude = -longitude

        return {"lat": latitude, "lon": longitude}
    except (TypeError, ValueError):
        return None


def gps_maps_url(lat: float, lon: float) -> str:
    """Build a Google Maps link for the coordinates."""
    return f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"


# ---------------------------------------------------------------------------
# Scanning
# ---------------------------------------------------------------------------

def scan_image(path: Path) -> dict[str, Any]:
    """Read and decode all EXIF metadata from an image."""
    with Image.open(path) as img:
        exif = img.getexif()
        if not exif:
            return {"path": str(path), "exif": {}, "gps": None}

        decoded: dict[str, Any] = {}
        gps_info: dict[str, Any] = {}

        for tag_id, value in exif.items():
            tag_name = TAGS.get(tag_id, tag_id)

            if tag_name == "GPSInfo":
                # GPSInfo is nested; decode its sub-tags too.
                for gps_tag_id, gps_value in value.items():
                    gps_tag_name = GPSTAGS.get(gps_tag_id, gps_tag_id)
                    gps_info[gps_tag_name] = gps_value
                decoded[tag_name] = gps_info
            else:
                decoded[tag_name] = value

        coords = get_gps_coords(gps_info) if gps_info else None

    return {
        "path": str(path),
        "exif": decoded,
        "gps": coords,
    }


def format_scan(result: dict[str, Any]) -> str:
    """Render a human-friendly scan report."""
    lines: list[str] = []
    lines.append(f"File: {result['path']}")
    lines.append("=" * 60)

    gps = result["gps"]
    if gps:
        lines.append("\n📍 GPS LOCATION FOUND")
        lines.append(f"   Latitude : {gps['lat']}")
        lines.append(f"   Longitude: {gps['lon']}")
        lines.append(f"   Google Maps: {gps_maps_url(gps['lat'], gps['lon'])}")
    else:
        lines.append("\n📍 GPS LOCATION: None found")

    exif = result["exif"]
    interesting = ["Make", "Model", "DateTime", "DateTimeOriginal",
                   "DateTimeDigitized", "Software", "Artist",
                   "ImageDescription", "Copyright"]

    found_any = False
    for key in interesting:
        if key in exif:
            found_any = True
            lines.append(f"\n📷 {key}: {exif[key]}")

    if not found_any:
        lines.append("\n📷 Camera info: None found")

    # Show remaining tags that weren't covered above.
    skipped = set(interesting) | {"GPSInfo"}
    other = {k: v for k, v in exif.items() if k not in skipped}
    if other:
        lines.append(f"\n📋 Other EXIF tags ({len(other)}):")
        for k, v in other.items():
            lines.append(f"   {k}: {v}")

    lines.append("\n" + "=" * 60)
    if gps or exif:
        lines.append("⚠️  This image contains metadata. Run 'scrub' to remove it.")
    else:
        lines.append("✅ No EXIF metadata detected.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Scrubbing
# ---------------------------------------------------------------------------

def scrub_image(input_path: Path, output_path: Path | None = None) -> Path:
    """Save a copy of the image with all EXIF metadata removed."""
    if output_path is None:
        stem = input_path.stem
        suffix = input_path.suffix
        output_path = input_path.with_name(f"{stem}_scrubbed{suffix}")

    with Image.open(input_path) as img:
        # Re-save without EXIF. exif=b"" tells Pillow to write no EXIF block.
        img.save(output_path, exif=b"")

    return output_path


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="metascrub",
        description="View and remove photo metadata locally (no uploads).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    scan_p = sub.add_parser("scan", help="Show EXIF metadata in an image")
    scan_p.add_argument("image", type=Path, help="Image file to inspect")

    scrub_p = sub.add_parser("scrub", help="Remove EXIF metadata from an image")
    scrub_p.add_argument("image", type=Path, help="Image file to clean")
    scrub_p.add_argument(
        "--output", "-o", type=Path, default=None,
        help="Output path (default: <name>_scrubbed<ext>)",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.image.exists():
        print(f"Error: file not found: {args.image}", file=sys.stderr)
        return 1

    if args.command == "scan":
        result = scan_image(args.image)
        print(format_scan(result))
        return 0

    if args.command == "scrub":
        out = scrub_image(args.image, args.output)
        print(f"✅ Scrubbed: {args.image}")
        print(f"   Saved to: {out}")
        print("   (All EXIF metadata removed. Nothing was uploaded.)")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
