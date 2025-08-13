#!/bin/bash

echo "財務データ可視化アプリを起動しています..."
echo "Pythonサーバーを開始します..."

cd "$(dirname "$0")"

python3 server.py &
SERVER_PID=$!

sleep 2

if command -v xdg-open > /dev/null; then
    xdg-open http://localhost:8000/main.html
elif command -v firefox > /dev/null; then
    firefox http://localhost:8000/main.html
elif command -v google-chrome > /dev/null; then
    google-chrome http://localhost:8000/main.html
else
    echo "ブラウザで http://localhost:8000/main.html を開いてください"
fi

echo "アプリを終了するには Ctrl+C を押してください"
wait $SERVER_PID