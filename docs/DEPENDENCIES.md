# Dependency and attribution notes

The public application uses Python 3.14. [requirements.in](../requirements.in) names the three direct dependencies. [requirements.txt](../requirements.txt) pins the full resolution and acceptable package hashes. Regenerate deliberately with `uv pip compile --no-header --python-version 3.14 --universal --only-binary=:all: --generate-hashes requirements.in -o requirements.txt`. Review changes before rebuilding the environment.

## Runtime inventory

The following declarations are from installed Python distribution metadata. Packages are installed separately. Source and binary wheels are not vendored. Keep applicable copyright, license and notice files with any future redistributed packages. This summary does not replace those files.

| Distribution | Version | Declared license |
|---|---|---|
| altair | 6.4.0 | BSD-3-Clause |
| anyio | 4.17.0 | MIT |
| attrs | 26.1.0 | MIT |
| certifi | 2026.11.20 | MPL-2.0 |
| charset-normalizer | 3.5.3 | MIT |
| click | 8.5.1 | BSD-3-Clause |
| h11 | 0.16.0 | MIT |
| idna | 3.22 | BSD-3-Clause |
| itsdangerous | 2.2.0 | BSD License |
| Jinja2 | 3.1.6 | BSD License |
| jsonschema | 4.26.0 | MIT |
| jsonschema-specifications | 2025.9.1 | MIT |
| MarkupSafe | 3.0.4 | BSD-3-Clause |
| narwhals | 2.31.0 | MIT |
| numpy | 2.6.0 | BSD-3-Clause AND 0BSD AND MIT AND CC0-1.0 |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pandas | 3.1.2 | BSD-3-Clause |
| pillow | 13.0.0 | MIT-CMU |
| plotly | 6.7.0 | MIT |
| protobuf | 7.37.1 | BSD-3-Clause |
| pyarrow | 26.0.1 | Apache-2.0 |
| pydeck | 0.9.4 | Apache License 2.0 |
| python-dateutil | 4.0.0 | BSD-3-Clause |
| python-multipart | 0.0.37 | Apache-2.0 |
| referencing | 0.37.0 | MIT |
| requests | 2.34.2 | Apache-2.0 |
| rpds-py | 2026.12.2 | MIT |
| starlette | 1.11.2 | BSD-3-Clause |
| streamlit | 1.69.0 | Apache-2.0 |
| typing_extensions | 4.16.0 | PSF-2.0 |
| tzdata | 2026.6 | Apache-2.0 |
| urllib3 | 2.8.1 | MIT |
| uvicorn | 0.58.0 | BSD-3-Clause |
| watchdog | 7.1.1 | Apache-2.0 |
| websockets | 17.4 | BSD-3-Clause |

## Scope

Streamlit uses Apache-2.0, pandas BSD-3-Clause and Plotly MIT. Their licenses apply independently of any project license. Recheck bundled notices before distributing a container, browser assets or third-party source. The UI uses Streamlit’s Material icons. Screenshots show this project's synthetic outputs. No third-party clinical records, logos or EHR screens are included.

The local workspace also references FastAPI, Uvicorn and Psycopg. Research tools include dbt, PostgreSQL, Playwright, Chrome, Matplotlib, Mermaid and an optional spreadsheet builder requiring independently obtained Node and @oai/artifact-tool. None of those tool distributions or generated workbooks are supplied as repository content. The workbook example is optional. Verify separate rights and terms before redistributing any of those tools or assets.

The public dependency scan flagged [Pillow ImageMath advisory GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9). The application does not accept image uploads or invoke ImageMath. The upstream advisory lists 13.1.0 as patched. At deployment the latest Pillow available on PyPI was 13.0.0. The dependency audit still flagged this version. The affected operation requires integer image division or modulo. Keep the demo restricted to its three verified CSV files and recheck this advisory before hosting or adding image processing. Update the lock and repeat the tests when a fix is available.
