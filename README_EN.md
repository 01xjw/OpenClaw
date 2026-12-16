# OpenClaw on Radeon Cloud

[Architecture and Chinese guide](README.md) · [English notebook](notebooks/Strata_EN.ipynb)

Use an isolated machine or disposable container. The workshop executes Python written by the model. Keep personal files and administration credentials outside the environment.

1. Open [Radeon Cloud Agents](https://developer.amd.com.cn/radeon/agents). Under **Local AI → Change the model**, select **Qwen4-35B-A3B**. Reuse an existing Strata instance when possible. For a fresh lab select **Temporary workspace → 2 h → Start OpenCode**. If the site reports an active instance, preserve it and check resource usage. Confirm Strata in the deployment details or startup log. Check the actual API model ID and context length. Run inside the workspace if the endpoint is local to it.
2. Copy `.env.example` to `.env`. Enter the HTTPS service URL ending in /v1, inference key, exact model ID and context size. Keep this file private.
3. Build the image and open the Jupyter link printed by the container.

```bash
docker build -t rc-openclaw .
docker run --rm --env-file .env -p 127.0.0.1:8888:8888 rc-openclaw
```

For a command-line lab use Python 3.12 and Node 24 in a clean environment.

```bash
npm install -g openclaw@2026.7.1
python -m pip install -r requirements.txt
python strata.py
python workshop.py all
```

The preflight checks the model list, chat, a tool round trip and two concurrent streams. Each role uses the same Strata model. The local OpenClaw runtime handles agent turns and Python schedules reviews, runs tests and feeds failures back to the fixer. Main and Fixer can write files. Both reviewers have read access only.

Run a single exercise with `python workshop.py typing`, replacing typing with ocr, sales, challenge or bonus. Inspect both review files and summary.md in the printed run directory. Check the actual findings before accepting a repair. Export the reports before discarding the container. Stop unused cloud resources after the lab.

Use `python workshop.py offline` for reference solutions and `python tests/replay.py all` for deterministic HTTP fixtures with the real CLI. Neither verifies a live Qwen4 deployment. A live China-region endpoint is still required to establish compatibility.
