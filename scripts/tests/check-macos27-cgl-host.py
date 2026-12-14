#!/usr/bin/env python3
"""Check the scoped CGL-family policy using the patched AdrenoMetal sources."""
import argparse
from pathlib import Path
import subprocess
import tempfile

SOURCE = r'''
#include "ShengCglCompatibility.h"
#include <cassert>
#include <cstdio>

int main() {
    using sheng_cgl::useApple5Profile;
    const char *stock =
        "/System/Library/Extensions/AppleMetalOpenGLRenderer.bundle/Contents/MacOS/AppleMetalOpenGLRenderer";
    const char *volume =
        "/Volumes/VOLUME/AppleMetalOpenGLRenderer.bundle/Contents/MacOS/AppleMetalOpenGLRenderer";
    assert(useApple5Profile(stock, 1005));
    assert(useApple5Profile(volume, 1005));
    for (auto family : {1003ul, 1004ul, 1006ul, 1007ul, 2002ul}) {
        assert(!useApple5Profile(stock, family));
    }
    for (auto image : {"/System/Library/Frameworks/WebKit.framework/WebKit",
                       "/System/Library/Frameworks/Metal.framework/Metal",
                       "/Applications/Safari.app/Contents/MacOS/Safari",
                       "/AppleMetalOpenGLRenderer.bundle/Contents/MacOS/AppleMetalOpenGLRenderer.debug",
                       "AppleMetalOpenGLRenderer"}) {
        assert(!useApple5Profile(image, 1005));
    }
    assert(!useApple5Profile(nullptr, 1005));
    assert(!useApple5Profile("", 1005));
    puts("PASS: only Apple5 queried by the OpenGL renderer receives the compatibility answer");
}
'''

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--metal", type=Path, required=True)
args = parser.parse_args()
with tempfile.TemporaryDirectory(prefix="sheng-cgl-host-") as directory:
    d = Path(directory)
    source = d / "main.cpp"
    source.write_text("#include <initializer_list>\n" + SOURCE)
    exe = d / "check"
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-I", str(args.metal.resolve()), str(source), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
