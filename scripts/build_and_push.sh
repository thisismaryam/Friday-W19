#!/usr/bin/env bash
# Build FRIDAY's image ONCE, push it to GitHub's container registry, and hand its digest to the next steps
# (week 19, deck 5: "Proof it's the same box"). Runs inside the staging job of deploy.yml.
set -euo pipefail
name="ghcr.io/${GITHUB_REPOSITORY,,}"            # ghcr.io wants lower case
echo "$REGISTRY_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
docker build --build-arg GIT_SHA="$GITHUB_SHA" -t "$name:$GITHUB_SHA" .
docker push "$name:$GITHUB_SHA"
image=$(docker inspect --format '{{index .RepoDigests 0}}' "$name:$GITHUB_SHA")   # ghcr.io/you/friday@sha256:...
echo "image=$image" >> "$GITHUB_OUTPUT"
echo "Built and pushed $name:$GITHUB_SHA, digest $image"
