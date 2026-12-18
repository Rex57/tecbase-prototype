#!/usr/bin/env bash
# Release TecBase: build the amd64 image of this commit and push it as <x.y.z> and latest (run 10: D10, D16).
# Usage: deploy/release.sh [--dry-run] <x.y.z>
#   --dry-run: build and check the image and give it both names, with no push.
# A push needs the tag v<x.y.z> on the commit, a passed run of test.yml for it, and a package that nobody can read without a
# login (D6). latest goes only to the highest version tag of the repo.
# .github/workflows/release.yml runs it when a version tag such as v1.2.3 is pushed. It also runs on the Mac, after
# `container registry login ghcr.io`. Test: bash deploy/release.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE=ghcr.io/rex57/tecbase
die() { echo "$*" >&2; exit 1; }
private() { # stops when anyone can read the package; ghcr.io answers no login alike for a private package and for none
    local answer code
    answer="$(curl -s --max-time 30 -w '\n%{http_code}' "https://ghcr.io/token?service=ghcr.io&scope=repository:${IMAGE#*/}:pull" || true)"
    code="${answer##*$'\n'}"
    if [ "$code" = 200 ]; then
        code="$(curl -s --max-time 30 -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $(sed -n 's/.*"token":"\([^"]*\)".*/\1/p' <<< "$answer")" \
            "https://ghcr.io/v2/${IMAGE#*/}/tags/list" || true)"
    fi
    case "$code" in
        401|403|404) ;;
        200) die "Anyone can read $IMAGE: nothing of TecBase pushed. The owner must delete the package on GitHub, then run deploy/release.sh $version on the Mac: a package that starts with the owner's own token is private." ;;
        *) die "ghcr.io does not say whether anyone can read $IMAGE (answer $code): nothing of TecBase pushed. Try again later." ;;
    esac
}
dry=""
[ "${1-}" != --dry-run ] || { dry=1; shift; }
[ $# = 1 ] && [[ "$1" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Usage: deploy/release.sh [--dry-run] <version>, a version such as 1.2.3" >&2; exit 2; }
version="$1"
if [ -z "$dry" ]; then # the image is the code of the tag, and nothing else
    git -C "$ROOT" tag --points-at HEAD | grep -xF "v$version" > /dev/null || die "This commit has not the tag v$version: nothing built."
    [ -z "$(git -C "$ROOT" status --porcelain)" ] || die "This checkout has changes that are not in v$version: nothing built."
    sha="$(git -C "$ROOT" rev-parse HEAD)"
    passed="$(cd "$ROOT" && gh run list --workflow test.yml --commit "$sha" --status success --json databaseId --jq length || true)"
    [[ "$passed" =~ ^[1-9][0-9]*$ ]] || die "This commit has no passed run of test.yml: nothing built. Run dev/github-test.sh $sha first."
    tags="$(git -C "$ROOT" ls-remote --tags origin)"
    highest="$({ echo "$version"; sed -nE 's|.*refs/tags/v([0-9]+\.[0-9]+\.[0-9]+)$|\1|p' <<< "$tags"; } | sort -V | tail -1)"
    private
fi
echo "==> build $IMAGE:$version for amd64"
container build --platform linux/amd64 --build-arg "TECBASE_VERSION=$version" -t "$IMAGE:$version" "$ROOT"
echo "==> check it"
got="$(container run --rm --platform linux/amd64 --entrypoint sh "$IMAGE:$version" -c 'echo "$(dpkg --print-architecture) $TECBASE_VERSION"' < /dev/null)"
[ "$got" = "amd64 $version" ] || die "The image is [$got], not [amd64 $version]: not pushed."
if [ -n "$dry" ]; then
    container image tag "$IMAGE:$version" "$IMAGE:latest"
    echo "Dry run: $IMAGE:$version and $IMAGE:latest are built, not pushed."; exit 0
fi
echo "==> push a tiny image with nothing of TecBase, and ask whether anyone can read it"
# A package that a workflow of this public repo creates can start public, and a public one cannot become private again
tiny="$(mktemp -d)"; trap 'rm -rf "$tiny"' EXIT
echo "This image only shows who can read the package." > "$tiny/README"
printf 'FROM scratch\nCOPY README /\n' > "$tiny/Dockerfile"
container build --platform linux/amd64 -t "$IMAGE:visibility-check" "$tiny"
container image push "$IMAGE:visibility-check"
sleep 10 # a new package shows a moment after its push
private
echo "==> push"
container image push "$IMAGE:$version"
if [ "$highest" = "$version" ]; then
    container image tag "$IMAGE:$version" "$IMAGE:latest"
    container image push "$IMAGE:latest"
    echo "Released $IMAGE:$version, also as latest."
else
    echo "Released $IMAGE:$version. latest stays: $highest is a higher version."
fi
