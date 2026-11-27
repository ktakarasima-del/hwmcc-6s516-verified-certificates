#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Verify the archived UNSAT certificates for one original DIMACS benchmark."""

import argparse
import gzip
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
from urllib.request import Request, urlopen
import zipfile
import zlib


PROOFS = {
    "VeriPB": "hwmcc_6s516_veripb.pbp.gz",
    "CakePB": "hwmcc_6s516_cakepb.pbp.gz",
}
HASHED_FILES = frozenset({
    "LICENSE", "README.md", "README.ja.md", "THIRD_PARTY_NOTICES.md", "MANIFEST.json",
    "verify_certificates.py", *PROOFS.values(),
})
SOURCE = {
    "record": "https://zenodo.org/records/11428010",
    "zip_url": "https://zenodo.org/records/11428010/files/sat-competition-2022-main-benchmarks.zip?download=1",
    "zip_bytes": 5137867378,
    "zip_range_first": 3177858730,
    "zip_range_last": 3178571885,
    "zip_range_sha256": "65e2f92f046692a3d170317ebe12ff3e8a9c5b46ac4f321ec2bddea772817fa7",
    "zip_member_deflate_bytes": 712834,
    "member": "hwmcc15deep-6s516r-k18-sc2017.cnf.xz",
    "member_bytes": 712724,
    "member_sha256": "66cc6d7ccd9b329be3ba985bf320a15ab86f7461ea71350326d931a88d83087c",
    "cnf_bytes": 2472727,
    "cnf_sha256": "110b5e9bf45a82281da8f0bed38145790c330a5e11c309e4cda9e734adc25bf5",
    "variables": 51996,
    "clauses": 147556,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_checksums(bundle):
    entries = {}
    for line in (bundle / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9_.-]+)", line)
        require(match is not None, "Malformed checksum entry")
        digest, name = match.groups()
        require(name in HASHED_FILES and name not in entries, f"Unexpected checksum entry: {name}")
        require(sha_file(bundle / name) == digest, f"SHA-256 mismatch: {name}")
        entries[name] = digest
    require(set(entries) == HASHED_FILES, "Checksum list does not cover the expected archive files")
    manifest = json.loads((bundle / "MANIFEST.json").read_text(encoding="utf-8"))
    require(manifest["source"] == SOURCE, "Unexpected original benchmark identity")
    records = manifest["certificates"]
    require(len(records) == 2, "Expected two certificate archives")
    by_tool = {}
    for row in records:
        tool = row["checker"]
        require(tool in PROOFS and tool not in by_tool, "Unexpected or duplicate checker")
        name = PROOFS[tool]
        require(row["filename"] == name and row["sha256"] == entries[name], f"Certificate entry mismatch: {name}")
        require((bundle / name).stat().st_size == row["bytes"], f"File size mismatch: {name}")
        require(row["result"] == "VERIFIED_UNSAT", f"Unexpected proof result: {name}")
        by_tool[tool] = row
    return by_tool


def check_cnf(contents):
    require(len(contents) == SOURCE["cnf_bytes"], "Unexpected original CNF size")
    require(hashlib.sha256(contents).hexdigest() == SOURCE["cnf_sha256"], "Original CNF SHA-256 mismatch")
    return contents


def expand_member(blob):
    require(len(blob) == SOURCE["member_bytes"], "Unexpected original archive member size")
    require(hashlib.sha256(blob).hexdigest() == SOURCE["member_sha256"], "Original archive member SHA-256 mismatch")
    decoder = lzma.LZMADecompressor(memlimit=256 * 1024**2)
    cnf = decoder.decompress(blob, max_length=SOURCE["cnf_bytes"] + 1)
    require(decoder.eof and not decoder.unused_data, "Invalid original XZ member")
    return check_cnf(cnf)


def original_from_file(path):
    if path.suffix.casefold() == ".zip":
        with zipfile.ZipFile(path) as archive:
            entries = [info for info in archive.infolist() if info.filename == SOURCE["member"]]
            require(len(entries) == 1 and entries[0].file_size == SOURCE["member_bytes"],
                    "Unexpected benchmark ZIP member")
            with archive.open(entries[0]) as stream:
                return expand_member(stream.read(SOURCE["member_bytes"] + 1))
    if path.suffix.casefold() == ".xz":
        with path.open("rb") as stream:
            return expand_member(stream.read(SOURCE["member_bytes"] + 1))
    with path.open("rb") as stream:
        return check_cnf(stream.read(SOURCE["cnf_bytes"] + 1))


def original_from_zenodo():
    first, last = SOURCE["zip_range_first"], SOURCE["zip_range_last"]
    request = Request(SOURCE["zip_url"], headers={"Range": f"bytes={first}-{last}", "Accept-Encoding": "identity"})
    length = last - first + 1
    with urlopen(request, timeout=40) as response:
        expected = f"bytes {first}-{last}/{SOURCE['zip_bytes']}"
        require(response.status == 206 and response.headers.get("Content-Range") == expected,
                "Zenodo did not return the pinned byte range. Use --original with the official ZIP, XZ or CNF.")
        part = response.read(length + 1)
    require(len(part) == length and hashlib.sha256(part).hexdigest() == SOURCE["zip_range_sha256"],
            "Original archive byte-range SHA-256 mismatch")
    header = struct.unpack_from("<4s5H3I2H", part)
    require(header[0] == b"PK\x03\x04" and header[3] == 8, "Unexpected ZIP member header")
    name_end = 30 + header[-2]
    begin = name_end + header[-1]
    require(part[30:name_end] == SOURCE["member"].encode("ascii"), "Unexpected ZIP member name")
    end = begin + SOURCE["zip_member_deflate_bytes"]
    require(end <= len(part), "Incomplete ZIP member bytes")
    dec = zlib.decompressobj(-zlib.MAX_WBITS)
    member = dec.decompress(part[begin:end], SOURCE["member_bytes"] + 1)
    require(dec.eof and not dec.unused_data, "Invalid original ZIP member")
    return expand_member(member)


def expand_proof(path, output, info):
    digest = hashlib.sha256()
    count = 0
    with gzip.open(path, "rb") as stream:
        while block := stream.read(8 * 1024**2):
            count += len(block)
            require(count <= info["uncompressed_bytes"], "Proof exceeds the expected size")
            digest.update(block)
            output.write(block)
    require(count == info["uncompressed_bytes"] and digest.hexdigest() == info["uncompressed_sha256"],
            "Uncompressed proof SHA-256 or size mismatch")


def require_attestation(result, marker, name):
    accepted = result.returncode == 0 and marker in result.stdout.splitlines()
    if not accepted:
        raise ValueError(f"{name} did not verify UNSAT (exit {result.returncode})\n"
                         f"{result.stdout[-500:]}\n{result.stderr[-500:]}")


def check_veripb(binary, original, archive, record, scratch_root, timeout):
    if hasattr(os, "memfd_create") and scratch_root is None:
        import fcntl

        descriptor = os.memfd_create("veripb-proof", os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
        try:
            with os.fdopen(os.dup(descriptor), "wb") as output:
                expand_proof(archive, output, record)
            seals = fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL
            fcntl.fcntl(descriptor, fcntl.F_ADD_SEALS, seals)
            result = subprocess.run([binary, "--cnf", str(original), f"/proc/self/fd/{descriptor}"],
                                    pass_fds=(descriptor,), capture_output=True, text=True, timeout=timeout)
        finally:
            os.close(descriptor)
    else:
        with tempfile.TemporaryDirectory(prefix="full-proof-", dir=scratch_root) as directory:
            require(shutil.disk_usage(directory).free > record["uncompressed_bytes"],
                    "The scratch location needs enough space for the uncompressed VeriPB proof")
            path = Path(directory) / "certificate.pbp"
            with path.open("xb") as output:
                expand_proof(archive, output, record)
            result = subprocess.run([binary, "--cnf", str(original), str(path)], capture_output=True,
                                    text=True, timeout=timeout)
    require_attestation(result, "s VERIFIED UNSATISFIABLE", "VeriPB")


def check_cakepb(binary, original, archive, timeout):
    settings = os.environ.copy()
    settings.setdefault("CML_HEAP_SIZE", "20480")
    settings.setdefault("CML_STACK_SIZE", "1024")
    with subprocess.Popen(["gzip", "-dc", "--", str(archive)], stdout=subprocess.PIPE) as decoder:
        try:
            result = subprocess.run([binary, str(original), "/dev/stdin"], stdin=decoder.stdout,
                                    capture_output=True, text=True, env=settings, timeout=timeout)
        finally:
            decoder.stdout.close()
            if decoder.poll() is None:
                try:
                    decoder.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    decoder.kill()
                    decoder.wait()
        require(decoder.returncode == 0, "Gzip could not be read in full by CakePB")
    require_attestation(result, "s VERIFIED UNSAT", "CakePB")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--bundle", type=Path, default=Path(__file__).resolve().parent)
    cli.add_argument("--checksums-only", action="store_true")
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--original", type=Path, help="Exact CNF, official XZ member or official ZIP")
    source.add_argument("--fetch-original", action="store_true", help="Fetch the pinned range from Zenodo")
    cli.add_argument("--veripb", help="Path to VeriPB 3.0.2")
    cli.add_argument("--cakepb", help="Path to CakePB CP2026 cake_pb_cnf")
    cli.add_argument("--scratch-dir", type=Path, help="Use a disk-backed VeriPB input in this directory")
    cli.add_argument("--timeout", type=int, default=3600, help="Wall-clock seconds per checker")
    opt = cli.parse_args()
    if not opt.checksums_only and (not opt.veripb or not opt.cakepb or not (opt.original or opt.fetch_original)):
        cli.error("full verification needs the benchmark source and both checker executables")
    if opt.timeout <= 0:
        cli.error("--timeout must be positive")
    records = verify_checksums(opt.bundle)
    data = original_from_zenodo() if opt.fetch_original else original_from_file(opt.original) if opt.original else None
    results = {"checksums_passed": len(HASHED_FILES), "certificates": len(records), "original_cnf_checked": data is not None}
    if not opt.checksums_only:
        with tempfile.TemporaryDirectory(prefix="cnf-proof-check-") as directory:
            original = Path(directory) / "original.cnf"
            original.write_bytes(data)
            check_veripb(opt.veripb, original, opt.bundle / PROOFS["VeriPB"], records["VeriPB"], opt.scratch_dir, opt.timeout)
            print("VeriPB: VERIFIED UNSAT", flush=True)
            check_cakepb(opt.cakepb, original, opt.bundle / PROOFS["CakePB"], opt.timeout)
        results["VeriPB"] = results["CakePB"] = "VERIFIED_UNSAT"
    print(json.dumps(results), flush=True)


if __name__ == "__main__":
    main()
