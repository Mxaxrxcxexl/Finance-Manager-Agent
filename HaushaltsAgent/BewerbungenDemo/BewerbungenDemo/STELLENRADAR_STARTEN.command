#!/bin/zsh

cd "${0:A:h}"

if ! curl --silent --fail http://127.0.0.1:8765/api/state >/dev/null 2>&1; then
  python3 server.py &
  SERVER_PID=$!
  sleep 1
fi

open http://127.0.0.1:8765

if [[ -n "$SERVER_PID" ]]; then
  wait "$SERVER_PID"
fi
