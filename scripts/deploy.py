"""Deploy one exact image to one host (week 19, deck 5, "Two homes for one box").

    python scripts/deploy.py ghcr.io/you/friday@sha256:...

The image is named by its digest, never by a tag, so staging and production run the very same box.
This file talks to Render. On another host, deploy_request is the only part to change (the setup guide shows one).
"""
import json
import os
import re
import sys
import urllib.request

DIGEST = re.compile(r"^[a-z0-9./_-]+@sha256:[0-9a-f]{64}$")


def deploy_request(service_id, image):
    """The request that asks Render to run this image on this service: (url, body).

    Render's API: POST https://api.render.com/v1/services/<service_id>/deploys, with the body {"imageUrl": <image>}.
    Refuse (raise ValueError) an image that is not named by its digest: a tag like friday:latest can move.
    """
    if not DIGEST.match(image):
        raise ValueError(f"Image must be named by its full digest (sha256:...): {image!r}")
    return (
        f"https://api.render.com/v1/services/{service_id}/deploys",
        {"imageUrl": image},
    )


def main():
    image = sys.argv[1] if len(sys.argv) > 1 else ""
    url, body = deploy_request(os.environ["RENDER_SERVICE_ID"], image)
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": "Bearer " + os.environ["RENDER_API_KEY"], "Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Deploy started:", json.load(r).get("id", "?"), "for", image)


if __name__ == "__main__":
    main()