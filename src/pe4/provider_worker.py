"""Isolated inference worker: standard library only, fixed HTTPS destination."""
import json
import os
import sys
import urllib.request
import urllib.error

ENDPOINT = "https://api.openai.com/v1/responses"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise PermissionError("Provider redirects are forbidden")

def main():
    payload = json.load(sys.stdin)
    if set(payload) != {"model", "store", "instructions", "input", "text"} or payload["store"] is not False:
        raise ValueError("Unexpected provider payload")
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(ENDPOINT, data=body, method="POST",
        headers={"Authorization": "Bearer "+os.environ["OPENAI_API_KEY"],
                 "Content-Type":"application/json"})
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(request, timeout=30) as response:
            result = json.load(response)
    except urllib.error.HTTPError as exc:
        print(json.dumps({"error":"provider_http_error","status":exc.code}))
        raise SystemExit(1)
    print(json.dumps(result, ensure_ascii=False))
if __name__ == "__main__":
    main()
