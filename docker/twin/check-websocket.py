import http.client


from contextlib import closing


with closing(http.client.HTTPConnection("127.0.0.1", 9090, timeout=5)) as conn:
    conn.request("GET", "/", headers={
        "Connection": "Upgrade",
        "Upgrade": "websocket",
        "Sec-WebSocket-Version": "13",
        "Sec-WebSocket-Key": "dGhlIHNhbXBsZSBub25jZQ==",
    })
    response = conn.getresponse()
    if response.status != 101:
        raise SystemExit(f"Expected rosbridge WebSocket upgrade, got {response.status}")
    print("Rosbridge WebSocket upgrade PASS")
