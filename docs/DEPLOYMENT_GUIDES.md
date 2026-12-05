# Deployment guides

Three ways to put the model in front of people, from quickest to most serious. Pick the one that matches your goal. Read [USING_THE_MODEL.md](USING_THE_MODEL.md) first for the inputs, the limits and the licence, which apply to all three.

| Goal | Stack | Where | How far it was tested here |
|---|---|---|---|
| [A. Course or portfolio project](#a-course-or-portfolio-project) | Flask or FastAPI | Render (free tier) or similar | Run locally, with tests in CI. **Not deployed to Render.** |
| [B. Closer to a real product](#b-closer-to-a-real-product) | FastAPI in Docker, with logging and a monitor script | Any container host | The image was built and run with Docker 29 on Linux (amd64), and a CI job repeats the checks on every push. **Not deployed to a cloud host.** |
| [C. Quick sharing](#c-quick-sharing-with-streamlit) | Streamlit | Streamlit Community Cloud | UI tests in CI, and a headless start-up check. The project's own live demo is deployed this way. |

None of these is a finished production service. Section B lists what is still missing.

---

## A. Course or portfolio project

You need a small API that receives data, runs the model and returns a prediction, deployed somewhere public for free. There are two tested examples with the same inputs and the same prices.

| | Flask | FastAPI |
|---|---|---|
| Folder | [`examples/flask-api/`](../examples/flask-api/) | [`examples/fastapi-api/`](../examples/fastapi-api/) |
| Run locally | `flask --app app run` | `uvicorn app:create_app --factory --reload` |
| Wrong input | HTTP 400 | HTTP 422 |
| Extras | none | interactive docs at `/docs`, request logging, optional API key, request size limit |

Run either from its own folder after `pip install -r requirements.txt` (Python 3.12). Flask listens on port 5000 by default and uvicorn on port 8000. Example call (use the port of the one you started):

```
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d '{"neighbourhood": "Embajadores"}'
```

Both return the same price and range, for example:

```json
{"price_eur": 150, "range_eur": {"low": 101, "high": 212}, "note": "A reference range for a first-time host, not an exact price. Prices are at the September 2026 level."}
```

The values depend on the committed model, and Flask lists `high` before `low`.

### Deploy on Render

1. Put the code on GitHub. If you copy an example into your own repository, copy the four model files too (see [USING_THE_MODEL.md](USING_THE_MODEL.md#1-files-you-need)) and set the environment variable `MODELS_DIR` to their folder.
2. In Render, create a **Web Service** from the repository, language **Python**, instance type **Free**.
3. Set the commands, from the repository root of this project:

   | | Flask | FastAPI |
   |---|---|---|
   | Build command | `pip install -r examples/flask-api/requirements.txt` | `pip install -r examples/fastapi-api/requirements.txt` |
   | Start command | `gunicorn --chdir examples/flask-api "app:create_app()"` | `uvicorn --app-dir examples/fastapi-api app:create_app --factory --host 0.0.0.0 --port $PORT` |

4. Add the environment variable `PYTHON_VERSION` set to a 3.12 release, so the pinned packages install.
5. Deploy, then call `/health` and `/predict` on the URL Render gives you.

Notes:

- **Memory:** one Flask worker used about 160 MB and the FastAPI service about 174 MB when measured locally. Check your plan's current limit.
- **Free tiers usually sleep when idle**, so the first request after a pause can be slow. Check your provider's current free-tier rules.
- **PythonAnywhere** or an AWS EC2 machine also work: install the same requirements and point the WSGI file (Flask) or an ASGI server such as uvicorn (FastAPI) at `create_app`. These two were not tried here.
- **Working in a group:** keep `main` deployable, work on branches, and open pull requests, as in [CONTRIBUTING.md](../CONTRIBUTING.md).

---

## B. Closer to a real product

[`examples/fastapi-api/`](../examples/fastapi-api/) adds a `Dockerfile` and request logging, so the service can run the same way on a laptop, in CI and on a container host.

### Build and run the container

From the **repository root** (the model files must be in the build context):

```
docker build -f examples/fastapi-api/Dockerfile -t madrid-price .
docker run --rm -p 8000:8000 --name price-api madrid-price
```

```
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d '{"neighbourhood": "Sol", "studio": true}'
```

What the image does:

- Starts from `python:3.12-slim`, **pinned by digest**, so every build uses the same base. Dependabot proposes new 3.12 digests weekly and is set to skip newer Python versions.
- Installs the packages from a **lock file with hashes** (`requirements.txt`, generated from `requirements.in`). pip refuses any package that is not listed or whose hash does not match.
- Installs `libgomp1`, which LightGBM needs and the slim image lacks.
- Copies only `app.py`, `monitor.py` and the four model files. `.dockerignore` is an allow-list, so nothing else (a local `.env`, `data/`, `.git`) reaches the build.
- Runs as a non-root user that cannot change the code, has a `HEALTHCHECK` that calls `/health`, turns off `/docs` and does not send a `server` header.
- Reads the model file once and unpickles those same bytes only if their hash matches `SHA256SUMS`, so the file cannot be swapped between the check and the load.

Settings, as environment variables (`docker run -e NAME=value`):

| Variable | Default | Effect |
|---|---|---|
| `API_KEY` | not set | When set, `/options` and `/predict` need the header `X-API-Key: <value>`, otherwise HTTP 401. `/health` stays open for health checks. Keep the key in your platform's secret store. |
| `API_DOCS` | `0` in the image, `1` otherwise | `1` turns on `/docs`, `/redoc` and `/openapi.json`. |
| `MAX_BODY_BYTES` | `16384` | Larger request bodies get HTTP 413, with or without a `Content-Length` header. |
| `MODELS_DIR` | `/srv/models` in the image | Folder with the four model files. |

To change a dependency, edit `requirements.in` and regenerate the lock file with [pip-tools](https://pip-tools.readthedocs.io/):

```
cd examples/fastapi-api
pip-compile --generate-hashes --strip-extras --output-file=requirements.txt requirements.in
```

Keep lightgbm, scikit-learn, pandas, numpy and joblib at the versions the model was built with: a test checks this, and Dependabot is set to skip them. Upgrading any of them means retraining the model and shipping the new model files.

The CI job `docker` in [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) builds this image on every push and pull request. It starts the container with an API key, then checks that a prediction works, that requests without the key and invalid input are refused, that `/docs` is off, that the app runs as the non-root user and cannot change its code, that the Docker `HEALTHCHECK` reports healthy, and that the monitor reads the logs.

### Deploy to a container host

The same image runs on Google Cloud Run, AWS (ECS, App Runner), Azure Container Apps, Fly.io, Render (Docker) and similar. The steps are generic, and were not tried here:

1. Build the image in CI and push it to a registry (GitHub Container Registry, Docker Hub or your cloud's registry). **Tag it with the commit hash**, not only `latest`, so you can roll back.
2. Create a service from the image. Container port **8000**, health check path **`/health`**.
3. Give it at least 512 MB of memory and one CPU, and run one or two instances to start with.
4. Put it behind HTTPS (the platform usually does this) and set up the access rules in the hardening list below.

### Monitoring

There are three different questions. The example answers the first two. **The third is not solved.**

1. **Is the service up?** `/health` returns the status and the first 12 characters of the model file's hash. The container healthcheck calls it. Point an uptime checker at it, and alert when it fails.
2. **How is it behaving?** Every prediction and every rejected request is written to stdout as one JSON line. Bodies over the size limit are refused before the app runs, so they do not appear in this log. [`monitor.py`](../examples/fastapi-api/monitor.py) summarises them:

   ```
   docker logs price-api | python examples/fastapi-api/monitor.py --alert-rejected 0.2 --alert-p95-ms 500
   ```

   It prints the counts, the share of rejected requests, latency (p50, p95, max), the mean, minimum and maximum price, the mix of neighbourhoods and studios, and which model versions answered. With an `--alert-...` option it exits with code 1 when a limit is crossed, so a scheduled job can fail on it. The limits are yours to choose: there are no defaults. A rising rejection rate usually means callers are sending areas the model does not cover.
3. **Are the predictions still right?** Nothing here measures that, and the [model card](../MODEL_CARD.md) says so ("No monitoring"). Logged predictions alone cannot show drift: you need real prices to compare them with. A workable process:
   - Every few months, download a fresh [Inside Airbnb](https://insideairbnb.com/get-the-data/) snapshot for Madrid.
   - Score the model on listings it did not train on (`python -m src.temporal` does this for the June 2026 snapshot) and compare the error with the 33 EUR from the model card and with the neighbourhood-median baseline.
   - If the error rises, or the average price level has moved, retrain with `python -m src.data_processing` and `python -m src.training`, then ship the new model files and image. The model card measured a price-level move of about 30 EUR in three months.

### Not covered by the example

This is a starting point. Before real users depend on it, you would still need:

- **Rate limiting.** The optional API key controls who can call the service, not how often. Use your platform's API gateway or load balancer for limits.
- **CORS settings,** if a browser app on another domain will call the API. Without them, browsers block cross-origin calls, which is the safe default.
- **Image vulnerability scanning,** for example with your registry's scanner or Trivy in CI.
- **A log platform** with retention, search and alert rules, instead of reading `docker logs` by hand. Decide whether logging the request fields is acceptable for your users before you add any personal data.
- **Deployment automation** (push the image on merge, roll out, roll back).
- **Price-level adjustment.** The API returns prices at the September 2026 level. The model card describes a rescaling by a market index that the demo and these examples do not use.

---

## C. Quick sharing with Streamlit

The project already has a Streamlit app, in English, Spanish and German: [`app-streamlit/app.py`](../app-streamlit/app.py). It is a user interface, not an API: other programs cannot call it.

Run it locally from the repository root:

```
pip install -r app-streamlit/requirements.txt
streamlit run app-streamlit/app.py
```

(or `make app`). It opens at `http://localhost:8501`.

### Share it on Streamlit Community Cloud

1. Put the repository on GitHub (it must include the `models/` folder, which the app reads and verifies).
2. In Streamlit Community Cloud, choose **Create app**, pick the repository and branch, and set the main file path to `app-streamlit/app.py`.
3. Under advanced settings choose a Python 3.12 version. The pinned dependencies are in [`app-streamlit/requirements.txt`](../app-streamlit/requirements.txt).
4. Deploy. You get a public URL to share.

This project's live demo is deployed this way (the link is in the [README](../README.md)). Apps on free hosting usually go to sleep when nobody uses them, so the first visit can be slow. Check Streamlit's current documentation for limits and for the exact menus, which change.

Other free hosts for Streamlit apps, such as Hugging Face Spaces, exist but were not tried here.

### How it is tested

`tests/test_app.py` runs the app headlessly in all three languages and checks that a price and an ordered range appear, and that areas outside the centre are blocked. The app was also started as a server and answered on its health endpoint.
