#!/usr/bin/python3
"""Export the saved analysis twice using an isolated local LibreOffice Writer."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile
import time
import uuid

import uno
from com.sun.star.beans import PropertyValue
from com.sun.star.connection import NoConnectException

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "SB53_analysis_393377_2025-09-11.docx"
SOURCE_HASH = "351115ee0b1dd5e2155fc13642d00cdfebf9b242d7c10d9b0e708608fc40de58"
EXTRA_MM100 = 2540  # Exactly one inch of extra height. All other page properties are inherited.


def setting(name, value):
    result = PropertyValue()
    result.Name, result.Value = name, value
    return result


def render(desktop, output):
    doc = desktop.loadComponentFromURL(
        SOURCE.as_uri(), "_blank", 0,
        (setting("Hidden", True), setting("ReadOnly", True), setting("UpdateDocMode", 0),
         setting("MacroExecutionMode", 0)),
    )
    try:
        props = (setting("FilterName", "writer_pdf_Export"), setting("Overwrite", False))
        doc.storeToURL((output / "standard.pdf").as_uri(), props)
        styles = doc.StyleFamilies.getByName("PageStyles")
        used = [styles.getByName(name) for name in styles.ElementNames if styles.getByName(name).isInUse()]
        if not used:
            raise RuntimeError("No page style in use")
        for style in used:
            width, height = style.Width, style.Height
            if (width, height) != (21590, 27940):
                raise ValueError((style.Name, width, height))
            style.Height = height + EXTRA_MM100
            if (style.Width, style.Height) != (width, height + EXTRA_MM100):
                raise RuntimeError("Page size was not set exactly")
            print(style.Name, width, height, "->", style.Width, style.Height, "(0.01 mm)")
        doc.storeToURL((output / "extended.pdf").as_uri(), props)
    finally:
        doc.setModified(False)
        doc.close(True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for the two PDF renderings")
    out = parser.parse_args().output.resolve()
    if sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("Unexpected DOCX")
    out.mkdir(parents=True, exist_ok=False)
    profile = Path(tempfile.mkdtemp(prefix="writer-", dir=out))
    name = "sb53_" + uuid.uuid4().hex
    address = "pipe,name=" + name + ";urp;"
    proc = subprocess.Popen([
        "soffice", "-env:UserInstallation=" + (profile / "profile").as_uri(),
        "--headless", "--norestore", "--nodefault", "--nofirststartwizard",
        "--accept=" + address + "StarOffice.ComponentContext"
    ], env={**os.environ, "HOME": str(profile), "TMPDIR": str(profile)})
    desktop = None
    try:
        context = uno.getComponentContext()
        resolver = context.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", context)
        limit = time.monotonic() + 20
        while True:
            try:
                remote = resolver.resolve("uno:" + address + "StarOffice.ComponentContext")
                break
            except NoConnectException:
                if time.monotonic() > limit or proc.poll() is not None:
                    raise
                time.sleep(0.1)
        desktop = remote.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", remote)
        render(desktop, out)
    finally:
        if desktop is not None:
            desktop.terminate()
        else:
            proc.terminate()
        proc.wait(timeout=15)
    if proc.returncode:
        raise RuntimeError("Writer exited with status " + str(proc.returncode))
    if sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_HASH:
        raise RuntimeError("Source changed unexpectedly")


if __name__ == "__main__":
    main()
