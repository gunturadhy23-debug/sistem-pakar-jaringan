import argparse
import sys

from app.cli import run_cli
from app.server import make_server
from engine.inference_engine import InferenceEngine
from knowledge_base.loader import KnowledgeBaseError, load_knowledge_base


def main(argv=None):
    parser = argparse.ArgumentParser(description="Sistem pakar diagnosis jaringan lokal (LAN/WiFi)")
    sub = parser.add_subparsers(dest="mode")
    web = sub.add_parser("web", help="jalankan antarmuka web (default)")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=8000)
    sub.add_parser("cli", help="jalankan antarmuka terminal")
    args = parser.parse_args(argv)

    try:
        engine = InferenceEngine(load_knowledge_base())
    except KnowledgeBaseError as exc:
        print(exc, file=sys.stderr)
        return 1

    if args.mode == "cli":
        run_cli(engine)
        return 0

    host, port = getattr(args, "host", "127.0.0.1"), getattr(args, "port", 8000)
    try:
        server = make_server(engine, host, port)
    except OSError as exc:
        print(f"Tidak bisa membuka port {port}: {exc}. Coba --port lain.", file=sys.stderr)
        return 1
    print(f"Sistem pakar berjalan di http://{host}:{port}  (Ctrl+C untuk berhenti)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
