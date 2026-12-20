import argparse
import sys

from .frontend import Frontend, find_home
from .server import create_server


def main():
    """Run the SansScript language server on stdio."""
    parser = argparse.ArgumentParser(prog="SansScript-LSP", description="SansScript language server (stdio).")
    parser.add_argument("--sansscript-home", help="SansScript checkout (default: $SANSSCRIPT_HOME, then the one `sans` is in)")
    args = parser.parse_args()
    home = find_home(args.sansscript_home)
    if home is None:
        sys.exit("SansScript-LSP: cannot find SansScript: set sansscript.home in the editor, or SANSSCRIPT_HOME, "
                 "to a checkout of https://github.com/jaywyawhare/SansScript")
    create_server(Frontend(home)).start_io()


if __name__ == "__main__":
    main()
