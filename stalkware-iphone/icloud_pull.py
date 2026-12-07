"""Pull iCloud Photo Library to disk with an Apple ID + password + 2FA.

This is the non-jailbreak photo path. It authenticates to iCloud's web service
(same SRP + HSA2 flow a browser uses), then streams every photo/video asset in
the primary library. Session cookies are cached so subsequent runs skip 2FA
until the trust expires.

What this does NOT give you:
  * iCloud Keychain (passwords). It is end-to-end encrypted; the keys live on
    trusted devices / in the Secure Enclave. No web login, and no backup, can
    recover it without a trusted device approving.
  * Advanced Data Protection accounts: ADP moves almost all categories
    (including photos, iCloud Drive, backups) to end-to-end encryption, so the
    web API simply refuses — authentication succeeds but data services are
    unavailable.

    python -m stalkware.ios.icloud_pull --apple-id me@example.com --dest ./icloud
    python -m stalkware.ios.icloud_pull --apple-id me@x.com --list
"""

import argparse
import getpass
import os
import re
import sys
import time

try:
    from pyicloud import PyiCloudService
except ImportError:  # pragma: no cover
    PyiCloudService = None


def _safe_name(name: str) -> str:
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name or "asset")
    return name[:180] or "asset"


def _asset_bytes(asset) -> bytes:
    data = asset.download()
    if data is None:
        return b""
    if isinstance(data, (bytes, bytearray)):
        return bytes(data)
    # older pyicloud returned a requests Response
    if hasattr(data, "raw"):
        return data.raw.read()
    if hasattr(data, "content"):
        return data.content
    return bytes(data)


def authenticate(apple_id: str, password: str, cookie_dir: str):
    api = PyiCloudService(apple_id, password, cookie_directory=cookie_dir)

    if api.requires_2fa:
        print("[*] two-factor required", file=sys.stderr)
        method = getattr(api, "two_factor_delivery_method", None)
        if method:
            print(f"    delivery: {method}", file=sys.stderr)
        for attempt in range(3):
            code = input("    enter 2FA code: ").strip()
            if api.validate_2fa_code(code):
                if not api.is_trusted_session:
                    api.trust_session()
                print("[*] 2FA verified", file=sys.stderr)
                break
            print("    invalid code", file=sys.stderr)
        else:
            raise SystemExit("2FA failed")
    elif getattr(api, "requires_2sa", False):
        devices = api.trusted_devices
        for i, dev in enumerate(devices):
            print(f"    [{i}] {dev.get('deviceName')}", file=sys.stderr)
        idx = int(input("    choose device: ").strip() or "0")
        device = devices[idx]
        if not api.send_verification_code(device):
            raise SystemExit("could not send code")
        code = input("    verification code: ").strip()
        if not api.validate_verification_code(device, code):
            raise SystemExit("verification failed")

    return api


def cmd_pull(args) -> int:
    cookie_dir = os.path.expanduser(args.cookie_dir)
    api = authenticate(args.apple_id, args.password, cookie_dir)

    try:
        album = api.photos.all
        total = len(album)
    except Exception as exc:  # noqa: BLE001
        print(f"[!] cannot open photo library: {type(exc).__name__}: {exc}", file=sys.stderr)
        print("    (ADP-enabled accounts block web data access)", file=sys.stderr)
        return 1

    print(f"[*] {total} assets in library", file=sys.stderr)

    if args.list:
        for i, asset in enumerate(album):
            print(f"{asset.created}\t{asset.filename}\t{asset.size}")
            if args.limit and i + 1 >= args.limit:
                break
        return 0

    os.makedirs(args.dest, exist_ok=True)
    seen = set()
    written = 0
    skipped = 0

    for i, asset in enumerate(album, 1):
        if args.limit and written >= args.limit:
            break
        filename = asset.filename or f"{asset.id}.jpg"
        # group into YYYY/MM from the asset date
        created = getattr(asset, "created", None)
        sub = time.strftime("%Y/%m", created.timetuple()) if created else "unknown"
        outdir = os.path.join(args.dest, *sub.split("/"))
        os.makedirs(outdir, exist_ok=True)
        outpath = os.path.join(outdir, _safe_name(filename))

        if args.skip_existing and os.path.exists(outpath) and os.path.getsize(outpath) > 0:
            skipped += 1
            continue
        if outpath in seen:
            base, ext = os.path.splitext(outpath)
            outpath = f"{base}_{asset.id}{ext}"
        seen.add(outpath)

        try:
            data = _asset_bytes(asset)
            if not data:
                continue
            with open(outpath, "wb") as f:
                f.write(data)
            written += 1
        except Exception as exc:  # noqa: BLE001
            print(f"  [!] {filename}: {exc}", file=sys.stderr)

        if i % 25 == 0:
            print(f"  {i}/{total}  written={written} skipped={skipped}", file=sys.stderr)

    print(f"[*] done: {written} written, {skipped} skipped -> {args.dest}", file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stalkware.ios.icloud_pull")
    parser.add_argument("--apple-id", required=True)
    parser.add_argument("--password", default=None, help="prompted if omitted")
    parser.add_argument("--cookie-dir", default=os.path.join("~", ".stalkware_icloud"))
    parser.add_argument("--dest", default="icloud_photos")
    parser.add_argument("--list", action="store_true", help="list assets, do not download")
    parser.add_argument("--limit", type=int, default=0, help="max assets")
    parser.add_argument("--skip-existing", action="store_true", default=True)
    return parser


def main(argv=None) -> int:
    if PyiCloudService is None:
        raise SystemExit("pyicloud is required: pip install pyicloud")
    args = build_parser().parse_args(argv)
    if not args.password:
        args.password = getpass.getpass(f"iCloud password for {args.apple_id}: ")
    return cmd_pull(args)


if __name__ == "__main__":
    raise SystemExit(main())
