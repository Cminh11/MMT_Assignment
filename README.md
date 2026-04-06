# MMT_assignment

Assignment 1 (CO3093/CO3094): non-blocking HTTP server + proxy + sample RESTful app.

## Quick Start (copy-paste)

Open terminals in project root.

### Terminal A - Backend

```powershell
$env:ASYNC_MODE="threading"   # threading | callback | coroutine
python start_backend.py --server-ip 0.0.0.0 --server-port 9000
```

### Terminal B - Proxy

```powershell
python start_proxy.py --server-ip 0.0.0.0 --server-port 8080
```

### Terminal C - Test

```powershell
# direct backend
curl.exe -i --max-time 5 http://127.0.0.1:9000/

# via proxy (Host header must match proxy.conf)
curl.exe -i -H "Host: 127.0.0.1:8080" --max-time 5 http://127.0.0.1:8080/
```

Expected result: `HTTP/1.1 200 OK` and HTML content.

## Test All Non-blocking Modes

Run these one by one (stop backend before switching mode):

```powershell
$env:ASYNC_MODE="threading"
python start_backend.py --server-ip 0.0.0.0 --server-port 9000
```

```powershell
$env:ASYNC_MODE="callback"
python start_backend.py --server-ip 0.0.0.0 --server-port 9000
```

```powershell
$env:ASYNC_MODE="coroutine"
python start_backend.py --server-ip 0.0.0.0 --server-port 9000
```

After each mode starts, test:

```powershell
curl.exe -i --max-time 5 http://127.0.0.1:9000/
```

## Run Sample App (optional)

### Terminal D

```powershell
python start_sampleapp.py --server-ip 0.0.0.0 --server-port 2026
```

### Terminal C

```powershell
# routes in apps/sampleapp.py
curl.exe -i -X POST http://127.0.0.1:2026/login
curl.exe -i -X PUT  http://127.0.0.1:2026/hello
curl.exe -i -X POST "http://127.0.0.1:2026/echo" --data '{\"msg\":\"hi\"}'
```

Expected result: `HTTP/1.1 200 OK` with handler payload (JSON/text), not `404`.

## Final Testing Checklist

- Backend returns `200` in `threading` mode.
- Backend returns `200` in `callback` mode.
- Backend returns `200` in `coroutine` mode.
- Proxy forwards request from `8080` to backend `9000` and returns `200`.
- Sample app routes (`POST /login`, `PUT /hello`, `POST /echo`) return `200`.

## Minimal Proxy Config for Local Test

Edit `config/proxy.conf` so one host points to local backend:

```conf
host "127.0.0.1:8080" {
proxy_pass http://127.0.0.1:9000;
}
```

## Troubleshooting

- `Address already in use`: stop old server process, then rerun.
- Proxy timeout (`WinError 10060`): `proxy_pass` target is unreachable; use `127.0.0.1:9000` for local test.
- Proxy 404: `Host` header does not match any `host` block in `proxy.conf`.
- `Ctrl + C` does not stop:
  - `taskkill /F /IM python.exe`
  - or `Stop-Process -Id <PID> -Force`

