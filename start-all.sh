#!/bin/bash
# start-all.sh - Script to start all services for the Telegram Movie Bot

echo "Starting Telegram Movie Bot services..."

# Start aria2c in the background
echo "Starting aria2c..."
aria2c --enable-rpc --rpc-listen-all=true --rpc-allow-origin-all --rpc-secret=secret > aria2c.log 2>&1 &
ARIA2C_PID=$!

# Start web application in the background
echo "Starting web application..."
python -m web.app > web.log 2>&1 &
WEB_PID=$!

# Start Telegram bot in the foreground
echo "Starting Telegram bot..."
echo "Bot PID: $!, Web PID: $WEB_PID, Aria2c PID: $ARIA2C_PID"
python -m bot.bot

# Cleanup on exit
trap "kill $ARIA2C_PID $WEB_PID 2>/dev/null; exit" INT TERM