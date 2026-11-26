#!/usr/bin/env bash
if pgrep -f "/bin/cam-circle.py" > /dev/null; then
    pkill -f "/bin/cam-circle.py"
else
    exec "$HOME/bin/cam-circle.py"
fi
