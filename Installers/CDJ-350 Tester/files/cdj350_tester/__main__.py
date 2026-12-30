"""python -m cdj350_tester; the code is in cli.py so that worker processes can import it."""
import sys

from .cli import main

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit('\nStopped.')
