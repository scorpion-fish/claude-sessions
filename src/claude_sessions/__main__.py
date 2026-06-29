"""Enable `python -m claude_sessions` to run the CLI (equivalent to `csm`)."""

import sys

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
