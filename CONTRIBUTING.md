# Contributing to MEDIVULN-X

Thanks for helping improve this intentionally vulnerable training lab.

## Scope and safety

- Keep all testing local and use only the fictional seeded accounts and data.
- Do not commit credentials, real patient data, tokens, database files, or
  personal information in screenshots and logs.
- Preserve intentionally vulnerable behaviors unless a change is explicitly
  meant to alter the training target; document any such change and its effect
  on the exercise.
- Prefer small changes with focused tests and accurate evidence labels.
- Do not run exploit tests against systems outside this local lab.

## Set up and test

From the repository root, prepare the local environment:

```powershell
py -3 tools\setup_lab.py
```

On Linux/macOS:

```bash
python3 tools/setup_lab.py
```

Run the backend tests from the `backend` directory:

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On Linux/macOS, use `../.venv/bin/python` instead of the Windows executable.
The same tests run in GitHub Actions on Python 3.10 through 3.13.

For changes affecting startup or local app availability, also follow the
README's safe readiness check. It requires the API and frontend to be running
and does not test vulnerability impact.

## Pull requests

Include:

1. A concise description of the behavior or documentation changed.
2. The commands run and their results.
3. Any user-visible or lab-learning impact, including changes to intentional
   vulnerabilities.
4. Confirmation that only synthetic data and local services were used.

Report accidental vulnerabilities or unsafe behavior in the project as an
issue with a minimal, non-sensitive description. Do not attach real data,
secrets, or exploit artifacts.
