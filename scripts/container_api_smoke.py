"""Run with docker exec inside the CI container; all requests stay on loopback."""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

for _attempt in range(50):
    try:
        with urlopen(
            Request(
                "http://127.0.0.1:8000/health", headers={"Authorization": "Bearer ci-test-token"}
            ),
            timeout=1,
        ) as response:
            assert response.status == 200
        break
    except (URLError, ConnectionError):
        time.sleep(0.1)
else:
    raise AssertionError("container API did not become ready")

boundary = "chunkforge-ci"
body = (
    f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="x.txt"\r\n'
    f"Content-Type: text/plain\r\n\r\nOriginal container text\r\n--{boundary}--\r\n"
).encode()
request = Request(
    "http://127.0.0.1:8000/chunk",
    data=body,
    headers={
        "Authorization": "Bearer ci-test-token",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    },
)
with urlopen(request, timeout=10) as response:
    result = json.load(response)
assert result["coverage"]["ratio"] == 1
assert result["chunks"][0]["content"] == "Original container text"
try:
    urlopen("http://127.0.0.1:8000/health", timeout=1)
except HTTPError as error:
    assert error.code == 401
else:
    raise AssertionError("container API allowed unauthenticated access")
print("Authenticated non-root container API smoke passed")
