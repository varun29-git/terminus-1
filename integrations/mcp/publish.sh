#!/usr/bin/env bash
# Publish indic-mcp to PyPI, then to the official MCP Registry.
#
# Needs:
#   - a PyPI API token in TWINE_PASSWORD (or ~/.pypirc)
#   - the mcp-publisher CLI:  brew install mcp-publisher
#
# The registry verifies ownership by finding `mcp-name: io.github.varun29-git/indic-mcp`
# in the package README, which is already present as an HTML comment.
set -euo pipefail
cd "$(dirname "$0")"

echo "==> tests"
python -m pytest tests/test_core.py -q

echo "==> build"
rm -rf dist build
python -m build

echo "==> upload to PyPI"
python -m twine upload dist/*

echo "==> publish to MCP registry"
mcp-publisher publish server.json

echo "done"
