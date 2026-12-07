#!/bin/zsh
# Start the upload helper server (localhost only) and open it. Re-run to restart.
# Run from the project root (the folder that contains upload-helper/).
HERE="$(cd "$(dirname "$0")" && pwd)"; PORT=8765
OLD=$(lsof -ti :$PORT 2>/dev/null); [ -n "$OLD" ] && kill $OLD && sleep 1
nohup python3 "$HERE/helper_server.py" $PORT >/dev/null 2>&1 &
sleep 1; open "http://localhost:$PORT/"; echo "Upload helper: http://localhost:$PORT/"
