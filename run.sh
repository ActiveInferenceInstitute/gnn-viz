#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
"${PYTHON:-python3}" -c 'import sys; assert sys.version_info >= (3, 14), "select Python 3.14+ through PYTHON"'
exec "${PYTHON:-python3}" -m unittest discover -s tests -v
