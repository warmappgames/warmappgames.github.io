"""Run production probes for a Pages deployment."""

import json
import os
import subprocess
import sys


QUERY = """
query($owner: String!, $repo: String!, $sha: GitObjectID!, $endCursor: String) {
  repository(owner: $owner, name: $repo) {
    object(oid: $sha) {
      ... on Commit {
        deployments(environments: ["github-pages"], first: 100, after: $endCursor,
                    orderBy: {field: CREATED_AT, direction: DESC}) {
          nodes { state latestStatus { logUrl } }
          pageInfo { hasNextPage endCursor }
        }
      }
    }
  }
}
"""


def deployment_state():
    owner, repo = os.environ["GITHUB_REPOSITORY"].split("/")
    sha = os.environ["DEPLOYED_SHA"]
    run_url = os.environ["PAGES_RUN_URL"]
    response = subprocess.check_output([
        "gh", "api", "graphql", "--paginate", "--slurp", "-f", f"query={QUERY}",
        "-f", f"owner={owner}", "-f", f"repo={repo}", "-f", f"sha={sha}",
    ])
    # Reruns and rollbacks can deploy the same commit more than once.
    for page in json.loads(response):
        for deployment in page["data"]["repository"]["object"]["deployments"]["nodes"]:
            status = deployment["latestStatus"] or {}
            log_url = status.get("logUrl") or ""
            if log_url == run_url or log_url.startswith(run_url + "/"):
                return deployment["state"]
    raise RuntimeError(f"Cannot identify the github-pages deployment for {run_url} ({sha}).")


def check_deployment(command):
    if deployment_state() == "INACTIVE":
        print("Skipping superseded Pages deployment.")
        return 0
    # Hold Actions annotations until we know the failed probe still applies.
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode:
        try:
            state = deployment_state()
        except Exception:
            print(result.stdout, end="", flush=True)
            raise
        if state == "INACTIVE":
            print("Pages deployment was superseded during the production check.")
            return 0
    print(result.stdout, end="")
    return result.returncode


if __name__ == "__main__":
    sys.exit(check_deployment(sys.argv[1:]))
