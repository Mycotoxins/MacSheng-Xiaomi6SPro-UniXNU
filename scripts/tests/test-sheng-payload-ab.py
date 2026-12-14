#!/usr/bin/env python3
"""Synthetic tests for the sheng donor-transport A/B packer."""
import contextlib
import gzip
import hashlib
import importlib.util
import io
from pathlib import Path
import struct
import tempfile
import unittest

source = Path(__file__).resolve().parents[1] / "package-sheng-payload-ab.py"
spec = importlib.util.spec_from_file_location("ab_package", source)
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture(path, payload_byte, dtbs=8, shim_byte=0):
    p = ab.cn.PAGE
    shim = bytearray(192)
    shim[0] = shim_byte
    shim[56:60] = b"ARMd"
    fd = bytearray(ab.cn.FD_BYTES)
    fd[40:44] = b"_FVH"
    dtb = struct.pack(">II", 0xD00DFEED, 40) + bytes(32)
    kernel = gzip.compress(shim + fd, mtime=0) + dtb * dtbs
    payload = b"UNXNFAT1" + bytes([payload_byte]) * p
    header = bytearray(p)
    header[:8] = b"ANDROID!"
    struct.pack_into("<10I", header, 8, len(kernel), 0, len(payload), 0x8C000000,
                     0, 0, 0, p, 0, 1)
    path.write_bytes(header + kernel + bytes(-len(kernel) % p) + payload + bytes(-len(payload) % p))


class TestPackage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.donor, self.candidate, self.output = [base / n for n in ("donor", "candidate", "output")]
        fixture(self.donor, 1, shim_byte=1)
        fixture(self.candidate, 2, shim_byte=2)

    def package(self, donor_sha=None, candidate_sha=None, cap=65536):
        with contextlib.redirect_stdout(io.StringIO()):
            ab.package(self.donor, self.candidate, self.output, donor_sha or sha(self.donor),
                       candidate_sha or sha(self.candidate), cap)

    def test_exact_donor_transport_and_candidate_payload(self):
        self.package()
        donor_header, donor_kernel, _ = ab.cn.read_boot(self.donor)
        _, _, candidate_payload = ab.cn.read_boot(self.candidate)
        header, kernel, payload = ab.cn.read_boot(self.output)
        self.assertEqual(kernel, donor_kernel)
        self.assertEqual(payload, candidate_payload)
        for a, b in [(0, 16), (20, 576), (608, ab.cn.PAGE)]:
            self.assertEqual(header[a:b], donor_header[a:b])
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)

    def test_packed_fat_candidate(self):
        _, _, raw = ab.cn.read_boot(self.candidate)
        self.candidate.write_bytes(raw)
        self.package_packed()
        self.assertEqual(ab.cn.read_boot(self.output)[2], raw)

    def test_wrong_packed_fat_magic_rejected(self):
        self.candidate.write_bytes(bytes(ab.cn.PAGE))
        with self.assertRaisesRegex(ValueError, "Expected two packed"):
            self.package_packed()

    def package_packed(self):
        with contextlib.redirect_stdout(io.StringIO()):
            ab.package(self.donor, self.candidate, self.output, sha(self.donor),
                       sha(self.candidate), 65536, packed_fat=True)

    def test_inputs_must_match_pins(self):
        for key in ("donor_sha", "candidate_sha"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                self.package(**{key: "0" * 64})
        self.assertFalse(self.output.exists())

    def test_unqualified_transport_rejected(self):
        fixture(self.donor, 1, dtbs=1)
        with self.assertRaisesRegex(ValueError, "eight FDT"):
            self.package()

    def test_rejects_over_limit_and_existing_output(self):
        with self.assertRaisesRegex(ValueError, "above the"):
            self.package(cap=ab.cn.PAGE)
        self.output.write_bytes(b"existing")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.package()
        self.assertEqual(self.output.read_bytes(), b"existing")

    def test_rejects_identical_payload(self):
        fixture(self.candidate, 1, shim_byte=2)
        with self.assertRaisesRegex(ValueError, "identical"):
            self.package()


if __name__ == "__main__":
    unittest.main()
