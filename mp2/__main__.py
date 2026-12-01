"""Run the MP2 scaffold without starting the earlier recovery services."""

import argparse
import json
from pathlib import Path

from . import config, create_app


def valid_port(value):
    port = int(value)
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("Port must be between 1 and 65535.")
    return port


def main(argv=None):
    parser = argparse.ArgumentParser(description="Mini Project 2 Private Notes")
    parser.add_argument("--port", type=valid_port, default=config.PORT)
    parser.add_argument("--database", type=Path, default=config.DATABASE_PATH)
    parser.add_argument("--check", action="store_true", help="Check scaffold without starting a server")
    args = parser.parse_args(argv)
    app = create_app({"DATABASE": str(args.database.resolve())})
    if args.check:
        with app.test_client() as client:
            response = client.get("/health")
            if response.status_code != 200 or response.get_json() != {
                "status": "ok", "project": "mp2", "stage": "foundation"
            }:
                raise SystemExit("MP2 scaffold check failed.")
            print(json.dumps(response.get_json(), sort_keys=True))
        return 0

    print("MP2 foundation only: security workflows are pending implementation.", flush=True)
    app.run(host=config.HOST, port=args.port, debug=False, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
