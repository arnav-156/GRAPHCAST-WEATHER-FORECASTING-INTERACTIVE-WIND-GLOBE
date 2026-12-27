#!/usr/bin/env bash
# Runs run_multi_case.py on the GPU, with the same options. From PowerShell, in the repo root:
#   wsl -d graphcast-gpu -u root --cd "$PWD" -- bash scripts/run_gpu.sh --limit 4
# CUDA graphs off: driver 610.91 crashes in cuGraphExecMemcpyNodeSetParams at the second step.
# Do not add --xla_gpu_deterministic_ops=true: it crashed here too, and a GPU fault resets the card for every program.
export XLA_FLAGS=--xla_gpu_enable_command_buffer=
export XLA_PYTHON_CLIENT_PREALLOCATE=false PYTHONUNBUFFERED=1
exec ~/venv/bin/python -W ignore scripts/run_multi_case.py "$@"
