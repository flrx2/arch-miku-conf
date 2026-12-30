#!/usr/bin/env bash
set -u

if command -v nvidia-smi >/dev/null 2>&1; then
    result="$(nvidia-smi --query-gpu=utilization.gpu,temperature.gpu --format=csv,noheader,nounits 2>/dev/null | head -n1)"
    if [[ -n "$result" ]]; then
        IFS=, read -r usage temperature <<<"$result"
        printf 'GPU: %s%% | %s°C\n' "${usage// /}" "${temperature// /}"
        exit 0
    fi
fi
printf 'GPU: —\n'
