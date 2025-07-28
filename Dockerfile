# Use an official Python runtime as a parent image
FROM python:3.9-slim

# Set the working directory in the container
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    aria2 \
    && rm -rf /var/lib/apt/lists/*

# Copy the requirements file into the container
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application's code into the container
COPY . .

# Expose the port the web app runs on
EXPOSE 8080

# Start aria2c in the background and then run the bot
CMD ["/bin/bash", "-c", "aria2c --enable-rpc --rpc-listen-all=true --rpc-allow-origin-all --rpc-secret=${ARIA2C_RPC_SECRET} & python -m web.app & python -m bot.bot"]