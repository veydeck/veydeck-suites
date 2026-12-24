#!/usr/bin/env bash
set -euo pipefail

# 从任意工作目录调用时都使用当前版本库的交付文件。
cd "$(dirname "${BASH_SOURCE[0]}")"
exec python3 scripts/suite-version.py "$@"
