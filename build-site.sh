#!/bin/bash
# Run from the root of a fresh checkout. Publish only the verified site files.
set -euo pipefail
export LC_ALL=C
mkdir _site
film='films/full-historical/films/full-historical.mp4'
while read -r digest path; do
    [[ "$digest" =~ ^[a-f0-9]{64}$ && "$path" =~ ^[A-Za-z0-9_.+/-]+$ ]]
    [[ "$path" != /* && "$path" != *..* ]]
    mkdir -p "_site/$(dirname "$path")"
    if [[ "$path" == "$film" ]]; then
        cat media/historical.01 media/historical.02 > "_site/$path"
    else
        [[ -f "docs/$path" && ! -L "docs/$path" ]]
        cp "docs/$path" "_site/$path"
    fi
done < site.sha256
cd _site
if command -v sha256sum >/dev/null; then
    sha256sum -c ../site.sha256
else
    shasum -a 256 -c ../site.sha256
fi

