#!/bin/bash
# Script to start the Telegram Movie Bot

# Initialize the database
python init_db.py

# Start aria2c in the background
aria2c --enable-rpc --rpc-listen-all=true --rpc-allow-origin-all --rpc-secret=${ARIA2C_RPC_SECRET} &

# Start the web application
python -m web.app &

# Start the Telegram bot
python -m bot.bot