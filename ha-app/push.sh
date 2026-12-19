#!/usr/bin/env bash
set -euo pipefail

host=homeassistant
target=/local_apps/kitchen
root=$(cd "$(dirname "$0")/.." && pwd)

tar -C "$root" -cf - --exclude=__pycache__ kitchen migrations web -C "$root/ha-app" config.yaml Dockerfile \
  | ssh "$host" "rm -rf $target.new && mkdir -p $target.new && tar -C $target.new -xf - && rm -rf $target && mv $target.new $target"

ssh "$host" "ha store reload >/dev/null && if ha apps info local_kitchen | grep -q '^version: null'; then ha apps install local_kitchen; else ha apps rebuild local_kitchen; fi && ha apps start local_kitchen"
