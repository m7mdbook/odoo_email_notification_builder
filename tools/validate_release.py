"""Local release validation: no Odoo server/network needed."""
import ast
import csv
import json
from pathlib import Path
import struct
import subprocess
from xml.etree import ElementTree
from lxml import html

root = Path(__file__).resolve().parents[1]
module = root / "email_notification_builder"
manifest = ast.literal_eval((module / "__manifest__.py").read_text(encoding="utf-8"))
assert module.name == "email_notification_builder"
assert manifest["version"] == "20.0.1.0.0"
assert set(manifest["depends"]) == {"mail", "mass_mailing"}
assert manifest["license"] == "LGPL-3"
assert manifest["installable"] is True

counts = {}
for suffix, validator in (
    (".py", lambda p: ast.parse(p.read_text(encoding="utf-8"))),
    (".xml", lambda p: ElementTree.parse(p)),
    (".js", lambda p: subprocess.run(
        ["node", "--input-type=module", "--check"], input=p.read_bytes(), check=True)),
):
    files = list(module.rglob("*" + suffix))
    for path in files:
        validator(path)
    counts[suffix] = len(files)
for path in module.rglob("*.csv"):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    assert all(len(row) == len(rows[0]) for row in rows), path
counts["csv"] = len(list(module.rglob("*.csv")))

for path in manifest["data"]:
    assert (module / path).is_file(), path
for bundle in manifest["assets"].values():
    for path in bundle:
        assert path.startswith(module.name + "/") and (root / path).is_file(), path
for path in manifest["images"]:
    assert (module / path).is_file(), path
assert (module / "doc/index.rst").is_file()
assert (module / "LICENSE").is_file()
assert (module / "COPYING").is_file()

description = module / "static/description"
source = (description / "index.html").read_text(encoding="utf-8")
page = html.fragment_fromstring(source, create_parent="div")
assert not page.xpath(".//script|.//iframe|.//object")
assert "Odoo 20" in source and "Odoo 19 demonstration" in source
assert "pending" in source.lower()
for image in page.xpath(".//img"):
    src = image.get("src")
    assert src and "://" not in src and (description / src).is_file(), src
    assert image.get("alt"), src
for link in page.xpath(".//a"):
    assert link.get("href", "").startswith("mailto:"), link.get("href")

def png_dimensions(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR", path
    return struct.unpack(">II", header[16:24])

assert png_dimensions(description / "cover.png") == (1200, 630)
assert png_dimensions(description / "icon.png") == (256, 256)
for image in description.glob("*.png"):
    assert min(png_dimensions(image)) > 0
print(json.dumps({"status": "PASS", "version": manifest["version"], "syntax": counts,
                  "store_images": len(list(description.glob("*.png")))}, indent=2))
