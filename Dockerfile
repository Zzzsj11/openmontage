##############################################################################
# OpenMontage — full render image
#   Python 3.10 + FFmpeg + Node.js 18 + Remotion/HyperFrames runtime.
#   Serves the Backlot board + Studio agent on 0.0.0.0:${BACKLOT_PORT:-4750}
#   so intranet peers can reach it. Secrets come from .env at runtime
#   (env_file in docker-compose), never baked into the image.
##############################################################################
FROM python:3.10-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    BACKLOT_PORT=4750

# --- CN mirrors (override with --build-arg ...="" to use upstream defaults) --
# deb.debian.org / pypi.org / registry.npmjs.org are painfully slow from CN;
# these cut the build from hours to minutes and change nothing in the output.
ARG APT_MIRROR=mirrors.tuna.tsinghua.edu.cn
ARG PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ARG NPM_REGISTRY=https://registry.npmmirror.com

# --- System dependencies --------------------------------------------------
# ffmpeg          : the video compose/concat/subtitle backend every pipeline shells out to.
# fonts-noto-cjk  : Chinese glyphs for Pillow/Remotion text overlays (this repo makes CN videos).
# libnss3..libasound2 : the shared libs a headless Chromium needs — Remotion's
#                   @remotion/renderer and HyperFrames both render HTML in Chrome.
# tini            : a real PID 1 that reaps the subprocesses the Studio agent's bash tool spawns.
RUN if [ -n "$APT_MIRROR" ]; then \
      sed -i "s/deb.debian.org/$APT_MIRROR/g" /etc/apt/sources.list.d/debian.sources; \
    fi \
 && apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg tini ca-certificates \
      fonts-dejavu-core fonts-liberation fonts-noto-cjk \
      libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
      libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 \
      libgbm1 libpango-1.0-0 libcairo2 libasound2 libatspi2.0-0 \
      libx11-6 libxcb1 libxext6 libxi6 libexpat1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# --- Node.js 18 -----------------------------------------------------------
# Copied from the official image instead of apt/NodeSource: both bases are
# Debian bookworm (same glibc), so the binary is ABI-compatible and the layer
# is fully reproducible.
COPY --from=node:18-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:18-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -sf /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -sf /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && node --version && npm --version

WORKDIR /app

# --- Python deps (isolated layer so code edits don't re-run pip) ----------
COPY requirements.txt ./
RUN pip install ${PIP_INDEX_URL:+-i $PIP_INDEX_URL} -r requirements.txt \
 && (pip install ${PIP_INDEX_URL:+-i $PIP_INDEX_URL} piper-tts || echo "[skip] piper-tts optional install failed — cloud TTS still works")

# --- Remotion composer deps (isolated layer, keyed on the lockfile) -------
COPY remotion-composer/package.json remotion-composer/package-lock.json ./remotion-composer/
RUN cd remotion-composer && npm install --no-audit --no-fund ${NPM_REGISTRY:+--registry=$NPM_REGISTRY}

# --- Warm the HyperFrames npx cache (best-effort; needs network) ----------
RUN ${NPM_REGISTRY:+npm_config_registry=$NPM_REGISTRY} npx --yes hyperframes --version >/dev/null 2>&1 \
      && echo "HyperFrames CLI cached (npx)" \
      || echo "[skip] HyperFrames cache-warm failed (offline) — first render fetches on demand"

# --- Application source ----------------------------------------------------
# node_modules / .venv / projects / .studio / .backlot / .env are excluded via
# .dockerignore, so this never clobbers the deps installed above.
COPY . .

EXPOSE 4750

# Liveness via the board's own health route (no curl/wget in the slim base).
HEALTHCHECK --interval=30s --timeout=5s --start-period=25s --retries=3 \
  CMD python -c "import os,sys,urllib.request; p=os.environ.get('BACKLOT_PORT','4750'); sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:%s/api/health'%p,timeout=3).status==200 else 1)"

# tini as PID 1; bind 0.0.0.0 (the module CLI hardcodes 127.0.0.1, which would
# be unreachable through a published port) and honor BACKLOT_PORT.
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["sh", "-c", "uvicorn backlot.server:app --host 0.0.0.0 --port ${BACKLOT_PORT:-4750}"]
