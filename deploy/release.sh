#!/usr/bin/env bash
# Release TecBase: build the amd64 image of this commit and push it as <x.y.z> and latest (run 10: D10, D16).
# Usage: deploy/release.sh [--dry-run] <x.y.z>
#   --dry-run: build and check the image and give it both names, with no push.
# .github/workflows/release.yml runs it when a version tag such as v1.2.3 is pushed. It also runs on the Mac, with that tag
# on the commit and after `container registry login ghcr.io`. Test: bash deploy/release.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE=ghcr.io/rex57/tecbase
die() { echo "$*" >&2; exit 1; }
dry=""
[ "${1-}" != --dry-run ] || { dry=1; shift; }
[ $# = 1 ] && [[ "$1" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Usage: deploy/release.sh [--dry-run] <version>, a version such as 1.2.3" >&2; exit 2; }
version="$1"
if [ -z "$dry" ]; then # the image is the code of the tag, and nothing else
    git -C "$ROOT" tag --points-at HEAD | grep -xF "v$version" > /dev/null || die "This commit has not the tag v$version: nothing built."
    [ -z "$(git -C "$ROOT" status --porcelain)" ] || die "This checkout has changes that are not in v$version: nothing built."
fi
echo "==> build $IMAGE:$version for amd64"
container build --platform linux/amd64 --build-arg "TECBASE_VERSION=$version" -t "$IMAGE:$version" "$ROOT"
echo "==> check it"
got="$(container run --rm --platform linux/amd64 --entrypoint sh "$IMAGE:$version" -c 'echo "$(dpkg --print-architecture) $TECBASE_VERSION"' < /dev/null)"
[ "$got" = "amd64 $version" ] || die "The image is [$got], not [amd64 $version]: not pushed."
container image tag "$IMAGE:$version" "$IMAGE:latest"
[ -z "$dry" ] || { echo "Dry run: $IMAGE:$version and $IMAGE:latest are built, not pushed."; exit 0; }
echo "==> push"
container image push "$IMAGE:$version"
container image push "$IMAGE:latest"
echo "Released $IMAGE:$version, also as latest."
