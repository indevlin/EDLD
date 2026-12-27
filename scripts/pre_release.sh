#!/usr/bin/env bash
# Run by grel on dev after it writes version and rolls CHANGELOG.md: steps that must land in
# the release commit, and checks that must pass. $1 is the release version.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# requirements.txt pins edcmdr-core to its newest release tag on GitHub (YYYYMMDD, or with a letter
# after it), which must already be there: the release builds install it from there.
# EDCMDR_CORE_PIN=YYYYMMDD holds a given tag instead.
pin="$(sed -n 's/^edcmdr-core @ \(.*\)@\([0-9]\{8\}[a-z]\?\)$/\1 \2/p' requirements.txt)"
if [ -z "$pin" ]; then
    echo "pre_release: no edcmdr-core @ …@YYYYMMDD line in requirements.txt" >&2
    exit 1
fi
url="${pin% *}"; url="${url#git+}"; tag="${pin##* }"
want="${EDCMDR_CORE_PIN:-$(git ls-remote --tags --refs "$url" | sed -n 's|.*refs/tags/\([0-9]\{8\}[a-z]\?\)$|\1|p' | sort | tail -n1)}"
if [ -z "$want" ]; then
    echo "pre_release: no edcmdr-core release tags on $url" >&2
    exit 1
fi
if ! git ls-remote --exit-code --tags "$url" "refs/tags/$want" >/dev/null; then
    echo "pre_release: edcmdr-core tag $want is not on $url; release EDCMDR-core first" >&2
    exit 1
fi
if [ "$want" != "$tag" ]; then
    sed -i "s|^\(edcmdr-core @ .*@\)$tag\$|\1$want|" requirements.txt
    echo "pre_release: edcmdr-core pinned to $want (was $tag)"
else
    echo "pre_release: edcmdr-core $tag is on $url"
fi

# Rebuild data/shipdata.sqlite. SHIPDATA_SOURCE=path-or-URL reads another copy; SHIPDATA_SKIP=1 keeps the file.
if [ "${SHIPDATA_SKIP:-0}" != 1 ]; then
    command -v node >/dev/null || { echo "pre_release: node not found (SHIPDATA_SKIP=1 keeps data/shipdata.sqlite)" >&2; exit 1; }
    python3 scripts/build_shipdata.py ${SHIPDATA_SOURCE:+"$SHIPDATA_SOURCE"} data/shipdata.sqlite
fi

# The sheet files carry the version, which grel has already written.
python3 sheets/build_dashboard.py
python3 sheets/build_bundle.py --check
