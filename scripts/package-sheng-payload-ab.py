#!/usr/bin/env python3
"""Build an A/B image with the exact known-good Android v0 transport."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import re
import struct
import tempfile
import zlib

spec = importlib.util.spec_from_file_location(
    "cn_boot", Path(__file__).with_name("package-sheng-cn-boot.py"))
cn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cn)


def verify_digest(path, expected):
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Expected a lowercase SHA-256 pin")
    if not cn.PAGE <= path.stat().st_size <= cn.MAX_INPUT_BYTES:
        raise ValueError(f"{path}: boot image length outside bounds")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"{path}: SHA-256 mismatch")


def package(donor, candidate, output, donor_sha, candidate_sha, max_bytes, *, packed_fat=False):
    if output.exists() or output.is_symlink():
        raise ValueError("Destination already exists; choose a new image")
    if not cn.PAGE <= max_bytes <= cn.MAX_INPUT_BYTES:
        raise ValueError("Image size cap out of bounds")
    verify_digest(donor, donor_sha)
    verify_digest(candidate, candidate_sha)
    header, kernel, old_payload = cn.read_boot(donor)
    new_payload = candidate.read_bytes() if packed_fat else cn.read_boot(candidate)[2]
    _, _, dtbs = cn.transport(kernel, cn.SHIM_BYTES)
    offset = count = 0
    while offset < len(dtbs):
        if len(dtbs) - offset < 40:
            raise ValueError("Donor FDT header is truncated")
        magic, size = struct.unpack_from(">II", dtbs, offset)
        if magic != 0xD00DFEED or not 40 <= size <= len(dtbs) - offset:
            raise ValueError(f"Invalid donor FDT at {offset}")
        count += 1
        offset += size
    if count != 8:
        raise ValueError("Expected eight FDTs in the known-good China transport")
    if not struct.unpack_from("<I", header, 44)[0] or not struct.unpack_from("<I", header, 20)[0]:
        raise ValueError("Known-good China donor requires the OS version and ramdisk address")
    if not all(len(p) >= cn.PAGE and p.startswith(b"UNXNFAT1") for p in (old_payload, new_payload)):
        raise ValueError("Expected two packed sheng payloads")
    if old_payload == new_payload:
        raise ValueError("Candidate payload is identical to the donor; not an A/B test")
    size = cn.PAGE + len(kernel) + (-len(kernel) % cn.PAGE) + len(new_payload) + (-len(new_payload) % cn.PAGE)
    if size > max_bytes:
        raise ValueError(f"Image is {size} bytes, above the {max_bytes}-byte cap")
    new_header = bytearray(header)
    struct.pack_into("<I", new_header, 16, len(new_payload))
    digest = hashlib.sha1()
    for part in (kernel, new_payload, b""):
        digest.update(part)
        digest.update(struct.pack("<I", len(part)))
    new_header[576:608] = digest.digest() + bytes(12)

    with tempfile.TemporaryDirectory(prefix="sheng-ab-", dir=output.parent) as directory:
        pending = Path(directory) / "boot.img"
        with pending.open("wb") as stream:
            stream.write(new_header)
            for part in (kernel, new_payload):
                stream.write(part)
                stream.write(bytes(-len(part) % cn.PAGE))
        pending.chmod(0o600)
        readback_header, readback_kernel, readback_payload = cn.read_boot(pending)
        if (readback_header != new_header or readback_kernel != kernel or
                readback_payload != new_payload or pending.stat().st_size != size):
            raise ValueError("Boot readback differs from the required A/B inputs")
        output.hardlink_to(pending)
    print(f"{output}: {size} bytes; donor BootShim, UEFI, and 8 FDTs byte-identical.")
    with output.open("rb") as stream:
        print("SHA-256:", hashlib.file_digest(stream, "sha256").hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("donor", "candidate", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--donor-sha256", required=True)
    parser.add_argument("--candidate-sha256", required=True)
    parser.add_argument("--max-bytes", required=True, type=int)
    parser.add_argument("--packed-fat", action="store_true",
                        help="candidate is a verified UNXNFAT1 payload, not an Android boot image")
    args = parser.parse_args()
    try:
        package(args.donor, args.candidate, args.output,
                args.donor_sha256, args.candidate_sha256, args.max_bytes, packed_fat=args.packed_fat)
    except (OSError, ValueError, zlib.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
