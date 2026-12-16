FROM node:24-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3-venv git libgl1 libglib2.0-0 libgomp1 && rm -rf /var/lib/apt/lists/*
RUN npm install -g openclaw@2026.7.1 && python3 -m venv /opt/lab
ENV PATH="/opt/lab/bin:$PATH"
WORKDIR /lab
COPY --chown=node:node . .
RUN pip install --no-cache-dir -r requirements.txt jupyterlab && chown node:node /lab
USER node
CMD ["jupyter","lab","--ip=0.0.0.0","--no-browser"]
