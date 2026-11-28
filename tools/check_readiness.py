"""Run safe local regression and service-availability checks."""

import json
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
API_HEALTH_URL = "http://127.0.0.1:8000/api/v2/health"
API_DOCS_URL = "http://127.0.0.1:8000/docs"
FRONTEND_URL = "http://127.0.0.1:3000/"
TIMEOUT_SECONDS = 3


def report(name: str, passed: bool, detail: str) -> bool:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}: {detail}")
    return passed


def check_api_health() -> bool:
    try:
        with urlopen(API_HEALTH_URL, timeout=TIMEOUT_SECONDS) as response:
            body = json.loads(response.read().decode("utf-8"))
            if not isinstance(body, dict):
                return report(
                    "API health",
                    False,
                    f"HTTP {response.status}; expected a JSON object",
                )
            valid = (
                response.status == 200
                and body.get("status") == "ok"
                and body.get("service") == "medivuln-x-api"
            )
            detail = (
                f"HTTP {response.status}, service={body.get('service')!r}, "
                f"status={body.get('status')!r}"
            )
            return report("API health", valid, detail)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        return report("API health", False, f"{API_HEALTH_URL} unavailable or invalid: {exc}")


def check_api_docs() -> bool:
    try:
        with urlopen(API_DOCS_URL, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(64 * 1024).lower()
            valid = response.status == 200 and b"swagger" in body
            return report(
                "API docs",
                valid,
                f"HTTP {response.status}; Swagger UI marker "
                f"{'found' if b'swagger' in body else 'not found'}",
            )
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        return report("API docs", False, f"{API_DOCS_URL} unavailable: {exc}")


def check_frontend() -> bool:
    try:
        with urlopen(FRONTEND_URL, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(64 * 1024).upper()
            branded = b"MEDIVULN-X" in body
            valid = response.status == 200 and branded
            return report(
                "Frontend",
                valid,
                f"HTTP {response.status}; MEDIVULN-X marker "
                f"{'found' if branded else 'not found'}",
            )
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        return report("Frontend", False, f"{FRONTEND_URL} unavailable: {exc}")


def run_regression_tests() -> bool:
    command = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "tests",
        "-v",
    ]
    try:
        result = subprocess.run(
            command,
            cwd=str(BACKEND),
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        return report("Backend regression tests", False, f"could not start tests: {exc}")

    output = "\n".join(part for part in (result.stdout, result.stderr) if part)
    if output:
        print(output, end="" if output.endswith("\n") else "\n")
    return report(
        "Backend regression tests",
        result.returncode == 0,
        f"exit code {result.returncode}",
    )


def main() -> int:
    print("MEDIVULN-X safe readiness checks")
    print("These checks do not reproduce or validate vulnerability impact.")
    checks = [
        run_regression_tests(),
        check_api_health(),
        check_api_docs(),
        check_frontend(),
    ]
    passed = sum(checks)
    print(f"\nResult: {passed}/{len(checks)} checks passed.")
    if passed != len(checks):
        print(
            "Start the documented local services and confirm their ports, "
            "then rerun this command. No service was started or stopped."
        )
        return 1
    print("The listed regression tests and local availability checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
