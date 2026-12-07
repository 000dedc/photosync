#!/usr/bin/env python3
"""Recepteur d'uploads pour l'app PhotoSync (iPhone).

Lance-le sur ton PC, sur le meme Wi-Fi que l'iPhone, puis configure
Config.swift avec l'IP du PC + le meme token.

    python receiver.py --port 8080 --token change-me --outdir received

Chaque fichier recu est detecte (jpg/png/heic/mp4/mov) et sauvegarde dans
le dossier --outdir. Les doublons sont evites par hash du contenu.
"""

import argparse
import hashlib
import http.server
import os
import socketserver
import time


def sniff_ext(data: bytes) -> str:
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[4:8] == b"ftyp":
        brand = data[8:12]
        if brand in (b"heic", b"heix", b"hevc", b"mif1", b"msf1"):
            return ".heic"
        if brand == b"qt  ":
            return ".mov"
        return ".mp4"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ".bin"


class Handler(http.server.BaseHTTPRequestHandler):
    token = "change-me"
    outdir = "received"

    def do_POST(self):
        if self.path != "/upload":
            self.send_error(404, "not found")
            return

        if self.headers.get("X-Token") != self.token:
            self.send_error(403, "bad token")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0

        data = self.rfile.read(length) if length > 0 else b""
        if not data:
            self.send_error(400, "empty body")
            return

        ext = sniff_ext(data)
        digest = hashlib.sha1(data).hexdigest()[:16]
        name = time.strftime("%Y%m%d_%H%M%S_") + digest + ext

        os.makedirs(self.outdir, exist_ok=True)
        path = os.path.join(self.outdir, name)
        if not os.path.exists(path):  # dedupe by content hash in name
            with open(path, "wb") as f:
                f.write(data)

        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, fmt, *args):
        print("[+]", self.address_string(), fmt % args)


def main():
    parser = argparse.ArgumentParser(description="Recepteur PhotoSync")
    parser.add_argument("--host", "-H", default="0.0.0.0")
    parser.add_argument("--port", "-p", type=int, default=8080)
    parser.add_argument("--token", default="change-me")
    parser.add_argument("--outdir", default="received")
    args = parser.parse_args()

    Handler.token = args.token
    Handler.outdir = args.outdir
    os.makedirs(args.outdir, exist_ok=True)

    with socketserver.ThreadingTCPServer((args.host, args.port), Handler) as httpd:
        print(f"[*] recepteur  http://{args.host}:{args.port}/upload")
        print(f"[*] dossier    {os.path.abspath(args.outdir)}")
        print(f"[*] token      {args.token}")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
