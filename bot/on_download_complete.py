import sys
import requests
import os

def main():
    if len(sys.argv) < 5:
        print("Usage: on_download_complete.py <chat_id> <gid> <num_files> <file_path>")
        return
    
    chat_id = sys.argv[1]
    gid = sys.argv[2]
    num_files = sys.argv[3]
    file_path = sys.argv[4]

    log_file = "/app/downloads/aria2c_log.txt"
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    with open(log_file, "a") as f:
        f.write(f"Download complete: gid={gid}, num_files={num_files}, file_path={file_path}, chat_id={chat_id}\n")

    # Notify the main bot application
    try:
        requests.post("http://localhost:8080/download_complete", json={"gid": gid, "file_path": file_path, "chat_id": chat_id})
    except Exception as e:
        with open(log_file, "a") as f:
            f.write(f"Error notifying bot: {e}\n")

if __name__ == "__main__":
    main()