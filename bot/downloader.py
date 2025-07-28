import aria2p
import os
import logging
import requests
from config import ARIA2C_RPC_URL, ARIA2C_RPC_SECRET, BOT_TOKEN
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

def get_aria2():
    """Initializes and returns the aria2p client."""
    try:
        parsed_url = urlparse(ARIA2C_RPC_URL)
        client = aria2p.Client(
            host=parsed_url.scheme + "://" + parsed_url.hostname,
            port=parsed_url.port,
            secret=ARIA2C_RPC_SECRET
        )
        aria2 = aria2p.API(client)
        return aria2
    except Exception as e:
        logger.error(f"Error initializing aria2p client: {e}")
        return None

def download_file(url: str, chat_id: int):
    """Adds a new download to aria2c."""
    logger.info(f"Starting download for URL: {url}")
    logger.info(f"Chat ID: {chat_id}")
    
    aria2 = get_aria2()
    if not aria2:
        logger.error("Failed to initialize aria2 client")
        return None
        
    download_dir = f"./downloads/{chat_id}"
    os.makedirs(download_dir, exist_ok=True)
    logger.info(f"Download directory: {download_dir}")
    
    try:
        # Check if URL is valid
        if not url or not url.strip():
            logger.error("Empty or invalid URL provided")
            return None
            
        # For magnet links, we need to use add_magnet instead of add_uris
        if url.startswith('magnet:?'):
            logger.info("Detected magnet link, using add_magnet")
            download = aria2.add_magnet(url, options={"dir": download_dir})
        else:
            logger.info("Using add_uris for regular URL")
            download = aria2.add_uris([url], options={"dir": download_dir})
            
        logger.info(f"Download started successfully: {download}")
        return download
    except Exception as e:
        logger.error(f"Error adding download: {e}")
        return None

def download_torrent_file(file_id: str, chat_id: int, context):
    """Downloads a torrent file from Telegram and adds it to aria2c."""
    logger.info(f"Starting torrent file download for file_id: {file_id}")
    logger.info(f"Chat ID: {chat_id}")
    
    aria2 = get_aria2()
    if not aria2:
        logger.error("Failed to initialize aria2 client")
        return None
        
    download_dir = f"./downloads/{chat_id}"
    os.makedirs(download_dir, exist_ok=True)
    logger.info(f"Download directory: {download_dir}")
    
    try:
        # Get file info from Telegram
        file_info_url = f"https://api.telegram.org/bot{BOT_TOKEN}/getFile"
        file_info_response = requests.get(file_info_url, params={"file_id": file_id})
        file_info = file_info_response.json()
        
        if not file_info.get("ok"):
            logger.error(f"Failed to get file info: {file_info}")
            return None
            
        file_path = file_info["result"]["file_path"]
        file_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}"
        
        # Download the torrent file
        torrent_response = requests.get(file_url)
        if torrent_response.status_code != 200:
            logger.error(f"Failed to download torrent file: {torrent_response.status_code}")
            return None
            
        # Save torrent file temporarily
        torrent_file_path = f"./downloads/{chat_id}/temp.torrent"
        with open(torrent_file_path, "wb") as f:
            f.write(torrent_response.content)
            
        logger.info(f"Torrent file saved to: {torrent_file_path}")
        
        # Add torrent file to aria2c
        download = aria2.add_torrent(torrent_file_path, options={"dir": download_dir})
        
        logger.info(f"Torrent download started successfully: {download}")
        return download
        
    except Exception as e:
        logger.error(f"Error adding torrent download: {e}")
        return None