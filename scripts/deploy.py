"""Deploy to Back4App (replacing Render).
Back4App triggers a build when a new commit is pushed to the connected GitHub repo.
"""
import json
import os
import sys
import urllib.request


def deploy_request(service_id, image):
    """Back4App API to trigger a deployment."""
    # The service_id here will be the App ID from Back4App
    url = f"https://api.back4app.com/apps/{service_id}/deployments"
    # We send an empty body, just triggering the build
    body = {}
    return url, body


def main():
    service_id = os.environ.get("RENDER_SERVICE_ID", "dummy-app-id")
    api_key = os.environ.get("RENDER_API_KEY", "dummy-key")

    url, body = deploy_request(service_id, "")

    print(f"Triggering Back4App deployment for app: {service_id}...")
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={
        "X-Parse-Application-Id": api_key,
        "Content-Type": "application/json",
        "Accept": "application/json"
    })

    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("Deploy triggered successfully:", json.load(r))
    except Exception as e:
        print(
            f"Note: Back4App API returned {e}. If auto-deploy is on, it will build anyway.")


if __name__ == "__main__":
    main()
