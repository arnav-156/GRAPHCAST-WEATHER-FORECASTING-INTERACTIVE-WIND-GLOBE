#!/usr/bin/env bash
# Builds the Linux GPU environment. It never touches the Windows .venv. From PowerShell:
#   wsl --install Ubuntu-22.04 --name graphcast-gpu --no-launch
#   wsl -d graphcast-gpu -u root -- bash scripts/setup_gpu_wsl.sh
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
export UV_HTTP_TIMEOUT=600 UV_CONCURRENT_DOWNLOADS=3 UV_LINK_MODE=copy
command -v git >/dev/null || { apt-get update -q && apt-get install -yq git; }
[ -x ~/.local/bin/uv ] || curl -LsSf https://astral.sh/uv/install.sh | sh
[ -d ~/venv ] || ~/.local/bin/uv venv --python 3.11 ~/venv
# Same pins as Windows (pyproject.toml), plus JAX's CUDA 12 plugin of the same version.
~/.local/bin/uv pip install --python ~/venv/bin/python -e "$repo[dev]" "jax[cuda12]==0.4.30"
XLA_PYTHON_CLIENT_PREALLOCATE=false ~/venv/bin/python -c "
import jax, jax.numpy as jnp
print(jax.devices()); x = jnp.ones((1000, 1000)); print('sum', float((x @ x).sum()))"
