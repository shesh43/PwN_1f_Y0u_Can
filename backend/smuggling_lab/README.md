# Request Smuggling Lab

This optional, standalone demonstration is separate from the main
MEDIVULN-X API. The main FastAPI/Uvicorn application is not the target of
this lab.

The lab has two loopback-only components:

- `backend_stub.py` listens on `127.0.0.1:9400`.
- `front_proxy.py` listens on `127.0.0.1:9300` and forwards to the backend.

The scripts use only Python's standard library. Run each process in a
separate terminal from this directory, starting the backend first and proxy
second. Start the optional demonstration only after both are listening.

## Windows PowerShell

From the repository root, open three terminals. In each, change to the lab
directory:

```powershell
cd backend\smuggling_lab
```

Then run one command per terminal:

```powershell
python backend_stub.py
```

```powershell
python front_proxy.py
```

```powershell
python smuggle_poc.py
```

## Linux and macOS

From the repository root, open three terminals. In each, change to the lab
directory:

```bash
cd backend/smuggling_lab
```

Then run one command per terminal:

```bash
python3 backend_stub.py
```

```bash
python3 front_proxy.py
```

```bash
python3 smuggle_poc.py
```

The demonstration prints whether its expected lab response was received.
Watch the backend and proxy logs to see how each component processed the
test. Stop the long-running processes with `Ctrl+C` when finished.

The lab does not use or require ports `3000` or `8000`; it is not needed to
run the main app. If either lab port is already in use, do not stop an
unrelated process: close the other lab instance or arrange a separate lab
configuration before retrying.

See the root [`VULNS.md`](../../VULNS.md) (NET-01) for scope and evidence
limitations. A successful demonstration applies only to this standalone
topology, not to the main API's HTTP parser.
