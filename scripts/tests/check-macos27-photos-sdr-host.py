#!/usr/bin/env python3
"""Check the color format mapping and the scope of the Photos fallback."""
import argparse
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--metal", type=Path, required=True)
args = parser.parse_args()
with tempfile.TemporaryDirectory(prefix="sheng-photos-sdr-") as directory:
    d = Path(directory)
    src = d / "test.cpp"
    src.write_text(r'''
#include "ShengPhotosCompatibility.h"
#include <cassert>
int main() {
    using sheng_photos::viewColorFormat;
    const char *a = "/System/Library/PrivateFrameworks/Tungsten.framework/Versions/A/Tungsten";
    const char *b = "/System/Library/PrivateFrameworks/Tungsten.framework/Tungsten";
    assert(viewColorFormat("Photos", a, 552) == 80);
    assert(viewColorFormat("Photos", a, 553) == 81);
    assert(viewColorFormat("Photos", b, 554) == 80);
    assert(viewColorFormat("Photos", b, 555) == 81);
    assert(viewColorFormat("Photos", a, 80) == 80);
    assert(viewColorFormat("Photos", a, 115) == 115);
    assert(viewColorFormat("Photos", b, 551) == 551);
    assert(viewColorFormat("Photos", b, 556) == 556);
    assert(viewColorFormat("WindowServer", a, 552) == 552);
    assert(viewColorFormat("Safari", a, 552) == 552);
    assert(viewColorFormat("Photos", "/Tungsten.framework/Versions/A/TungstenOther", 552) == 552);
    assert(viewColorFormat("Photos", "/System/Library/Frameworks/MetalKit.framework/MetalKit", 552) == 552);
    assert(viewColorFormat("Photos", nullptr, 555) == 555);
    assert(viewColorFormat(nullptr, a, 555) == 555);
}
''')
    exe = d / "check"
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-I",
                    str(args.metal.resolve()), str(src), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print("PASS: Photos/Tungsten XR10 uses matching linear/sRGB SDR; other callers and formats unchanged")
