"""Report what this machine can actually run. Exits 1 if a required version is wrong."""
import platform
import shutil
import subprocess
import sys
from importlib import metadata

import jax
import jax.numpy as jnp
import psutil
from graphcast import autoregressive, casting, checkpoint, graphcast, normalization, rollout  # noqa: F401  (import test)

EXPECTED = {"graphcast": "0.1.1", "dm-haiku": "0.0.13", "jax": "0.4.30", "jaxlib": "0.4.30", "xarray": "2024.11.0"}
REPORTED = ["chex", "numpy", "pandas", "scipy", "netCDF4", "zarr", "matplotlib", "cartopy", "fastapi", "pytest"]

ok = sys.version_info[:2] == (3, 11)
print(f"Python     {platform.python_version()}  {'ok' if ok else 'EXPECTED 3.11'}")
for name, want in EXPECTED.items():
    have = metadata.version(name)
    good = have == want
    ok &= good
    print(f"{name:10} {have}  {'ok' if good else 'EXPECTED ' + want}")
for name in REPORTED:
    print(f"{name:10} {metadata.version(name)}")
if int(metadata.version("numpy").split(".")[0]) >= 2:
    ok = False
    print("numpy must be < 2 for jax 0.4.30-era graphcast")

mem = psutil.virtual_memory()
print(f"RAM        {mem.total / 1e9:.1f} GB total, {mem.available / 1e9:.1f} GB available")
print(f"JAX sees   {jax.devices()}  default backend: {jax.default_backend()}")
print(f"JAX works  1+1 = {int(jnp.add(1, 1))}")
if shutil.which("nvidia-smi"):
    print("GPU        " + subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
        capture_output=True, text=True).stdout.strip())
if jax.default_backend() == "cpu":
    print("Inference will run on CPU." + (
        " JAX publishes no CUDA wheels for native Windows; a GPU would need WSL2/Linux." if sys.platform == "win32" else ""))
sys.exit(not ok)
