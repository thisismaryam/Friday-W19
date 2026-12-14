"""Deploy one exact image to one Railway service (week 19, deck 5, "Two homes for one box").

    python scripts/deploy.py ghcr.io/you/friday@sha256:...

The image is named by its digest, never by a tag, so staging and production run the very same box.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import railway  # noqa: E402

DIGEST = re.compile(r"^[a-z0-9./_-]+@sha256:[0-9a-f]{64}$")


def deploy_requests(service_id, environment_id, image):
    """The two requests, as (query, variables): point the service at this image, then deploy it."""
    if not DIGEST.match(image):
        raise ValueError(f"Image must be named by its full digest (sha256:...): {image!r}")
    where = {"serviceId": service_id, "environmentId": environment_id}
    return [
        ("mutation ($serviceId: String!, $environmentId: String!, $input: ServiceInstanceUpdateInput!) "
         "{ serviceInstanceUpdate(serviceId: $serviceId, environmentId: $environmentId, input: $input) }",
         {**where, "input": {"source": {"image": image}}}),
        ("mutation ($serviceId: String!, $environmentId: String!) "
         "{ serviceInstanceDeployV2(serviceId: $serviceId, environmentId: $environmentId) }", where),
    ]


def main():
    image = sys.argv[1] if len(sys.argv) > 1 else ""
    token = os.environ["RAILWAY_TOKEN"]
    _, environment_id = railway.where(token)
    for query, variables in deploy_requests(os.environ["RAILWAY_SERVICE_ID"], environment_id, image):
        answer = railway.call(query, variables, token)
    print("Deploy started:", answer.get("serviceInstanceDeployV2"), "for", image)


if __name__ == "__main__":
    main()
