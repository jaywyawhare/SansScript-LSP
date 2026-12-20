import argparse
import sys

from .frontend import Frontend, HomeNotFound, find_home
from .server import create_server


def main():
    """Run the SansScript language server on stdio."""
    parser = argparse.ArgumentParser(prog="SansScript-LSP", description="SansScript language server (stdio).")
    parser.add_argument("--sansscript-home", help="SansScript checkout (default: $SANSSCRIPT_HOME, then the one `sans` is in)")
    args = parser.parse_args()
    try:
        home = find_home(args.sansscript_home)
    except HomeNotFound as e:
        sys.exit(f"SansScript-LSP: {e}")
    create_server(Frontend(home)).start_io()


if __name__ == "__main__":
    main()
