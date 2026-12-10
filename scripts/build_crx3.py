#!/usr/bin/env python3
"""
CRX3 Packager for Ubuntu-For-Study (Pure Python + OpenSSL)
Packages study-browser-extension/ into a valid signed CRX3 archive and
generates updates.xml + deterministic 32-char Chrome Extension ID.
"""
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import zipfile


def _encode_varint(value: int) -> bytes:
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    return bytes(out)


def _pb_bytes(field_number: int, data: bytes) -> bytes:
    tag = (field_number << 3) | 2  # wire type 2 = length-delimited
    return _encode_varint(tag) + _encode_varint(len(data)) + data


def compute_extension_id(pubkey_der: bytes) -> str:
    """Chrome Extension ID: first 16 bytes of SHA-256(SPKI DER), nibble-mapped to 'a'-'p'."""
    digest = hashlib.sha256(pubkey_der).digest()[:16]
    chars = []
    for b in digest:
        chars.append(chr(ord("a") + ((b >> 4) & 0x0F)))
        chars.append(chr(ord("a") + (b & 0x0F)))
    return "".join(chars)


def ensure_rsa_key(key_path: str) -> None:
    """Generate a root-only 2048-bit RSA private key if it does not already exist."""
    if os.path.exists(key_path):
        return
    os.makedirs(os.path.dirname(os.path.abspath(key_path)), exist_ok=True)
    subprocess.run(
        ["openssl", "genrsa", "-out", key_path, "2048"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    os.chmod(key_path, 0o600)


def extract_pubkey_der(key_path: str) -> bytes:
    res = subprocess.run(
        ["openssl", "rsa", "-in", key_path, "-pubout", "-outform", "DER"],
        check=True,
        capture_output=True,
    )
    return res.stdout


def zip_extension_dir(ext_dir: str) -> bytes:
    """Create a deterministic ZIP archive of the unpacked extension directory."""
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tf:
        tmp_zip = tf.name
    try:
        with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(ext_dir):
                dirs.sort()
                for fname in sorted(files):
                    if fname.startswith(".") or fname.endswith(".pem") or fname.endswith(".crx"):
                        continue
                    full_path = os.path.join(root, fname)
                    rel_path = os.path.relpath(full_path, ext_dir)
                    info = zipfile.ZipInfo(rel_path, date_time=(2026, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    with open(full_path, "rb") as fh:
                        zf.writestr(info, fh.read())
        with open(tmp_zip, "rb") as fh:
            return fh.read()
    finally:
        if os.path.exists(tmp_zip):
            os.remove(tmp_zip)


def sign_crx3(key_path: str, signed_header_data: bytes, zip_bytes: bytes) -> bytes:
    """Sign CRX3 payload: 'CRX3 SignedData\\x00' + uint32le(len(header_data)) + header_data + zip."""
    prefix = b"CRX3 SignedData\x00" + struct.pack("<I", len(signed_header_data))
    payload = prefix + signed_header_data + zip_bytes
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(payload)
        payload_path = tf.name
    try:
        res = subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", key_path, payload_path],
            check=True,
            capture_output=True,
        )
        return res.stdout
    finally:
        if os.path.exists(payload_path):
            os.remove(payload_path)


def build_crx3(ext_dir: str, out_dir: str, key_path: str, server_url: str = "http://127.0.0.1:49152") -> dict:
    """Build study-guardian.crx and updates.xml, returning metadata dict."""
    manifest_path = os.path.join(ext_dir, "manifest.json")
    if not os.path.isfile(manifest_path):
        raise FileNotFoundError(f"manifest.json not found in {ext_dir}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    version = str(manifest.get("version", "2.0.0"))

    ensure_rsa_key(key_path)
    pubkey_der = extract_pubkey_der(key_path)
    crx_id_bytes = hashlib.sha256(pubkey_der).digest()[:16]
    ext_id = compute_extension_id(pubkey_der)
    zip_bytes = zip_extension_dir(ext_dir)

    # SignedData { bytes crx_id = 1; }
    signed_header_data = _pb_bytes(1, crx_id_bytes)
    signature = sign_crx3(key_path, signed_header_data, zip_bytes)

    # AsymmetricKeyProof { bytes public_key = 1; bytes signature = 2; }
    rsa_proof = _pb_bytes(1, pubkey_der) + _pb_bytes(2, signature)

    # CrxFileHeader { repeated AsymmetricKeyProof sha256_with_rsa = 2; bytes signed_header_data = 10000; }
    header_bytes = _pb_bytes(2, rsa_proof) + _pb_bytes(10000, signed_header_data)

    crx_bytes = b"Cr24" + struct.pack("<II", 3, len(header_bytes)) + header_bytes + zip_bytes

    os.makedirs(out_dir, exist_ok=True)
    crx_path = os.path.join(out_dir, "study-guardian.crx")
    with open(crx_path, "wb") as f:
        f.write(crx_bytes)
    os.chmod(crx_path, 0o644)

    updates_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gupdate xmlns="http://www.google.com/update2/response" protocol="2.0">\n'
        f'  <app appid="{ext_id}">\n'
        f'    <updatecheck codebase="{server_url.rstrip("/")}/study-guardian.crx" version="{version}" />\n'
        "  </app>\n"
        "</gupdate>\n"
    )
    updates_path = os.path.join(out_dir, "updates.xml")
    with open(updates_path, "w", encoding="utf-8") as f:
        f.write(updates_xml)
    os.chmod(updates_path, 0o644)

    ext_id_path = os.path.join(out_dir, "extension-id.txt")
    with open(ext_id_path, "w", encoding="utf-8") as f:
        f.write(ext_id + "\n")
    os.chmod(ext_id_path, 0o644)

    return {
        "extension_id": ext_id,
        "version": version,
        "crx_path": crx_path,
        "updates_path": updates_path,
        "crx_size": len(crx_bytes),
    }


def main():
    if len(sys.argv) < 4:
        print("Usage: build_crx3.py <extension_dir> <out_dir> <key_pem_path> [server_url]")
        sys.exit(1)
    ext_dir, out_dir, key_path = sys.argv[1], sys.argv[2], sys.argv[3]
    server_url = sys.argv[4] if len(sys.argv) >= 5 else "http://127.0.0.1:49152"
    info = build_crx3(ext_dir, out_dir, key_path, server_url)
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
