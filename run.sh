#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
"${PYTHON:-python3}" -c 'import sys
if not (3, 14) <= sys.version_info < (3, 16):
    sys.exit("select Python 3.14 or 3.15 through PYTHON")'
exec "${PYTHON:-python3}" -m unittest discover -s tests -v
