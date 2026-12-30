#!/bin/sh
set -eu
# The API supplies a two-file archive with fixed names. Never expand source as shell text.
cd /tmp
tar --no-same-owner -xf - || exit 125
exec "$@"
