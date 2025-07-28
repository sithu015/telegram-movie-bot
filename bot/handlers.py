from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, filters, CommandHandler
from web.models import Movie, SessionLocal
from config import CHANNEL_ID
from bot.downloader import download_file, download_torrent_file
import os
import logging
import glob

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# States for conversation
TITLE, DESCRIPTION = range(2)

def find_downloaded_video(download_dir):
    """Finds the largest video file in the download directory."""
    try:
        if not os.path.exists(download_dir):
            return None
            
        # Look for video files
        video_extensions = ['*.mp4', '*.mkv', '*.avi', '*.mov', '*.wmv', '*.flv', '*.webm']
        video_files = []
        
        for ext in video_extensions:
            video_files.extend(glob.glob(os.path.join(download_dir, ext)))
            video_files.extend(glob.glob(os.path.join(download_dir, '**', ext), recursive=True))
        
        if not video_files:
            return None
            
        # Return the largest video file
        largest_file = max(video_files, key=os.path.getsize)
        return largest_file
        
    except Exception as e:
        logger.error(f"Error finding downloaded video: {e}")
        return None

def format_caption(title, description):
    """Formats the caption for the movie."""
    return f"**{title}**\n\n{description}"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a message when the command /start is issued."""
    await update.message.reply_text("Welcome to the Movie Bot! Send me a movie file, .torrent file, or magnet link to upload.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles text messages including magnet links."""
    try:
        message_text = update.message.text
        
        # Check if it's a magnet link
        if message_text.startswith('magnet:?'):
            await update.message.reply_text("Magnet link detected! I'll start downloading this torrent. Please wait...")
            
            # Store magnet link in user data for processing
            context.user_data['magnet_link'] = message_text
            context.user_data['uploader_id'] = update.message.from_user.id
            
            # Start download
            try:
                download = download_file(message_text, update.message.chat_id)
                if download:
                    context.user_data['download_gid'] = download.gid
                    await update.message.reply_text("Download started! Please send me the title of the movie.")
                    return TITLE
                else:
                    await update.message.reply_text("Failed to start download. Please check if aria2c is running.")
                    return ConversationHandler.END
            except Exception as e:
                logger.error(f"Error starting download: {e}")
                await update.message.reply_text("Error starting download. Please try again.")
                return ConversationHandler.END
        else:
            await update.message.reply_text("Please send me a video file, .torrent file, or magnet link to upload.")
    except Exception as e:
        logger.error(f"Error handling message: {e}")
        await update.message.reply_text("Sorry, there was an error processing your message. Please try again.")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles video uploads and starts a conversation to get movie details."""
    try:
        video_file = update.message.video
        context.user_data['file_id'] = video_file.file_id
        context.user_data['file_size'] = video_file.file_size
        context.user_data['uploader_id'] = update.message.from_user.id

        await update.message.reply_text("Video received. Please send me the title of the movie.")
        return TITLE
    except Exception as e:
        logger.error(f"Error handling video: {e}")
        await update.message.reply_text("Sorry, there was an error processing your video. Please try again.")
        return ConversationHandler.END

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles document uploads, specifically .torrent files."""
    try:
        document = update.message.document
        file_name = document.file_name
        
        # Check if it's a .torrent file
        if file_name and file_name.lower().endswith('.torrent'):
            await update.message.reply_text("Torrent file detected! I'll start downloading this torrent. Please wait for the download to complete...")
            
            # Store torrent file info in user data
            context.user_data['torrent_file_id'] = document.file_id
            context.user_data['torrent_file_name'] = file_name
            context.user_data['uploader_id'] = update.message.from_user.id
            
            # Start download
            try:
                download = download_torrent_file(document.file_id, update.message.chat_id, context)
                if download:
                    context.user_data['download_gid'] = download.gid
                    # Store the user's chat_id for later notification
                    context.user_data['user_chat_id'] = update.message.chat_id
                    
                    # Start monitoring the download
                    await monitor_torrent_download(context, download.gid)
                    
                    return ConversationHandler.END
                else:
                    await update.message.reply_text("Failed to start download. Please check if aria2c is running.")
                    return ConversationHandler.END
            except Exception as e:
                logger.error(f"Error starting torrent download: {e}")
                await update.message.reply_text("Error starting download. Please try again.")
                return ConversationHandler.END
        else:
            await update.message.reply_text("Please send me a video file, .torrent file, or magnet link to upload.")
            return ConversationHandler.END
    except Exception as e:
        logger.error(f"Error handling document: {e}")
        await update.message.reply_text("Sorry, there was an error processing your file. Please try again.")
        return ConversationHandler.END

async def monitor_torrent_download(context: ContextTypes.DEFAULT_TYPE, gid: str):
    """Monitors torrent download progress and notifies user when complete."""
    import asyncio
    from bot.downloader import get_aria2
    
    aria2 = get_aria2()
    if not aria2:
        await context.bot.send_message(
            chat_id=context.user_data['user_chat_id'],
            text="Error: Cannot connect to aria2c. Please try again."
        )
        return
    
    try:
        while True:
            # Check download status
            download = aria2.get_download(gid)
            
            # Log the current status for debugging
            logger.info(f"Download status for {gid}: {download.status}")
            
            # Check if download is complete
            if download.is_complete:
                logger.info(f"Download {gid} is complete")
                await context.bot.send_message(
                    chat_id=context.user_data['user_chat_id'],
                    text="✅ Torrent download completed! Please send me the title of the movie."
                )
                return TITLE
            elif download.status == "error":
                logger.error(f"Download {gid} failed with error status")
                await context.bot.send_message(
                    chat_id=context.user_data['user_chat_id'],
                    text="❌ Torrent download failed. Please try again."
                )
                return ConversationHandler.END
            elif download.status == "removed":
                logger.error(f"Download {gid} was removed")
                await context.bot.send_message(
                    chat_id=context.user_data['user_chat_id'],
                    text="❌ Torrent download was removed. Please try again."
                )
                return ConversationHandler.END
            elif download.status == "active" or download.status == "waiting" or download.status == "paused":
                # Still downloading, wait and check again
                logger.info(f"Download {gid} is still active (status: {download.status}), waiting...")
                await asyncio.sleep(10)  # Check every 10 seconds
            else:
                # Unknown status, wait and check again
                logger.info(f"Download {gid} has unknown status: {download.status}, waiting...")
                await asyncio.sleep(10)
                
    except Exception as e:
        logger.error(f"Error monitoring torrent download: {e}")
        await context.bot.send_message(
            chat_id=context.user_data['user_chat_id'],
            text="Error monitoring download. Please try again."
        )
        return ConversationHandler.END

async def get_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Gets the movie title and asks for the description."""
    context.user_data['title'] = update.message.text
    await update.message.reply_text("Title received. Now, please send me the description.")
    return DESCRIPTION

async def get_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Gets the movie description, saves to DB, forwards to channel, and ends the conversation."""
    try:
        context.user_data['description'] = update.message.text

        # Save to database
        db = SessionLocal()
        try:
            # Determine the file_id based on the type of upload
            file_id = context.user_data.get('file_id') or context.user_data.get('torrent_file_id')
            file_size = context.user_data.get('file_size', 0)
            
            # Check if movie already exists
            existing_movie = db.query(Movie).filter(Movie.telegram_file_id == file_id).first()
            if existing_movie:
                await update.message.reply_text("This movie has already been uploaded before.")
                db.close()
                return ConversationHandler.END
            
            new_movie = Movie(
                title=context.user_data['title'],
                description=context.user_data['description'],
                telegram_file_id=file_id,
                file_size=file_size,
                uploader_id=context.user_data['uploader_id']
            )
            db.add(new_movie)
            db.commit()
            db.refresh(new_movie)
        except Exception as e:
            logger.error(f"Error saving to database: {e}")
            db.rollback()
            await update.message.reply_text("Error saving to database. Please try again.")
            return ConversationHandler.END
        finally:
            db.close()

        await update.message.reply_text("Movie details saved. Uploading to the channel...")
        
        # Forward to channel if CHANNEL_ID is set
        if CHANNEL_ID:
            caption = format_caption(context.user_data['title'], context.user_data['description'])
            try:
                # Check if this is a torrent download
                if context.user_data.get('torrent_file_id'):
                    # For torrent downloads, find the downloaded video file
                    download_dir = f"./downloads/{update.message.chat_id}"
                    video_file = find_downloaded_video(download_dir)
                    
                    if video_file:
                        # Send the downloaded video file
                        with open(video_file, 'rb') as video:
                            await context.bot.send_video(
                                chat_id=CHANNEL_ID,
                                video=video,
                                caption=caption,
                                parse_mode="Markdown"
                            )
                        await update.message.reply_text("Downloaded video successfully uploaded to the channel.")
                    else:
                        # Fallback to original torrent file if video not found
                        file_id = context.user_data.get('torrent_file_id')
                        await context.bot.send_document(
                            chat_id=CHANNEL_ID,
                            document=file_id,
                            caption=caption,
                            parse_mode="Markdown"
                        )
                        await update.message.reply_text("Video file not found. Torrent file shared to the channel.")
                else:
                    # For direct video files, send as video
                    file_id = context.user_data.get('file_id')
                    await context.bot.send_video(
                        chat_id=CHANNEL_ID,
                        video=file_id,
                        caption=caption,
                        parse_mode="Markdown"
                    )
                    await update.message.reply_text("Movie successfully uploaded to the channel.")
            except Exception as e:
                logger.error(f"Error uploading to channel: {e}")
                await update.message.reply_text("Failed to upload to channel. Please check if the bot is an admin in the channel.")
        else:
            await update.message.reply_text("Movie saved to database. CHANNEL_ID not set, so not uploading to channel.")
    except Exception as e:
        logger.error(f"Error processing movie: {e}")
        await update.message.reply_text("Sorry, there was an error processing your movie. Please try again.")
    finally:
        return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancels and ends the conversation."""
    await update.message.reply_text("Operation cancelled.")
    return ConversationHandler.END

async def search_movie(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Searches for a movie in the database."""
    try:
        query = " ".join(context.args)
        if not query:
            await update.message.reply_text("Please provide a movie title to search for.")
            return

        db = SessionLocal()
        movies = Movie.search_by_title(db, query)
        db.close()

        if not movies:
            await update.message.reply_text("No movies found with that title.")
            return

        for movie in movies:
            keyboard = [[InlineKeyboardButton("Get Movie", callback_data=f"get_movie_{movie.id}")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            try:
                await update.message.reply_text(f"**{movie.title}**\n\n{movie.description}", reply_markup=reply_markup, parse_mode="Markdown")
            except Exception as e:
                logger.error(f"Error sending movie info: {e}")
                await update.message.reply_text(f"{movie.title}\n\n{movie.description}", reply_markup=reply_markup)
    except Exception as e:
        logger.error(f"Error searching movies: {e}")
        await update.message.reply_text("Sorry, there was an error searching for movies. Please try again.")

async def get_movie_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the 'Get Movie' button callback."""
    try:
        query = update.callback_query
        await query.answer()
        
        movie_id = int(query.data.split("_")[2])

        db = SessionLocal()
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        db.close()

        if movie:
            await context.bot.send_video(
                chat_id=query.message.chat_id,
                video=movie.telegram_file_id,
                caption=format_caption(movie.title, movie.description),
                parse_mode="Markdown"
            )
        else:
            await query.edit_message_text("Movie not found.")
    except Exception as e:
        logger.error(f"Error getting movie: {e}")
        try:
            await query.edit_message_text("Error retrieving movie.")
        except:
            pass

def get_movie_details_conv_handler():
    """Returns a ConversationHandler for getting movie details from a video."""
    return ConversationHandler(
        entry_points=[
            MessageHandler(filters.VIDEO, handle_video),
            MessageHandler(filters.Document.ALL, handle_document),
            MessageHandler(filters.TEXT & ~filters.COMMAND, handle_torrent_complete)
        ],
        states={
            TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_title)],
            DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_description)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

async def handle_torrent_complete(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles when user responds after torrent download is complete."""
    # Check if this is a response to torrent completion
    if context.user_data.get('download_gid') and context.user_data.get('torrent_file_id'):
        # This is a response to torrent completion, treat as title
        return await get_title(update, context)
    else:
        # This is a regular text message, handle normally
        return await handle_message(update, context)