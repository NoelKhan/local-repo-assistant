#!/usr/bin/env python3
"""Write a small text-only PDF (standard library only) for the sample corpus and tests.

Usage: make_sample_pdf.py OUT.pdf [PAGES.txt]
PAGES.txt holds the page texts separated by lines of "---". Without it, the
bundled greenhouse hardware manual is written.
"""

import sys
from pathlib import Path

MANUAL = """greenhouse-controller hardware manual
Synthetic sample document for local-repo-assistant.

Wiring
The temperature and humidity probe (DHT22) connects to GPIO 4.
The roof vent relay connects to GPIO 17.
The misting pump relay connects to GPIO 27.
The circulation fan relay connects to GPIO 22.
Power the relay board from a 12 V 2 A supply; never from the Pi's 5 V pin.
---
Maintenance schedule
Clean the misting nozzles every 30 days with a vinegar soak.
Check the vent actuator hinge and grease it every 90 days.
Recalibrate the humidity probe against a reference hygrometer every 6 months.
Replace the soil moisture probes once a year; they corrode.
---
Troubleshooting
If the vent relay clicks but the vent does not move, check the 12 V fuse (F2).
If every sensor reads stale at once, the DHT22 pull-up resistor (10 kOhm) is likely loose.
"""


def escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build(pages):
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for page in pages:
        lines = page.strip("\n").splitlines()
        ops = ["BT", "/F1 11 Tf", "14 TL", "56 780 Td"]
        for line in lines:
            ops.append("(%s) Tj T*" % escape(line))
        ops.append("ET")
        stream = "\n".join(ops)
        objects.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(stream.encode("latin-1")), stream))
        content_id = len(objects)
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            "/Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>" % content_id
        )
        kids.append(len(objects))
    objects[1] = "<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join("%d 0 R" % k for k in kids), len(kids))
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += ("%d 0 obj\n%s\nendobj\n" % (n, body)).encode("latin-1")
    xref = len(out)
    out += ("xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)).encode()
    for off in offsets:
        out += ("%010d 00000 n \n" % off).encode()
    out += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)).encode()
    return bytes(out)


def main(argv):
    if not argv:
        print(__doc__.strip())
        return 64
    text = Path(argv[1]).read_text() if len(argv) > 1 else MANUAL
    pages = [p for p in text.split("\n---\n")]
    Path(argv[0]).parent.mkdir(parents=True, exist_ok=True)
    Path(argv[0]).write_bytes(build(pages))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
