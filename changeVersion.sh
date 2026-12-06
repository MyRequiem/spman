#!/bin/sh

VERSION=$(sed -n 's/.*self\.prog_version[^=]*=[[:space:]]*["'\'']\([^"'\'']*\)["'\''].*/\1/p' src/maindata.py)

if [ -z "${VERSION}" ]; then
    echo "Error: could not extract prog_version from src/maindata.py" >&2
    exit 1
fi

INFILE="
INSTALL \
README.md \
slackbuild/spman.SlackBuild \
slackbuild/spman.SlackBuild_SBo \
slackbuild/spman.info \
"

for FILE in ${INFILE}; do
    if [ -f "${FILE}" ]; then
        sed -i "s/[0-9]\+\.[0-9]\+\.[0-9]\+/${VERSION}/g" "${FILE}"
    fi
done

echo "Updated version to ${VERSION}"
