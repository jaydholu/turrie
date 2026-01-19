import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, CallbackQueryHandler, filters
from app.handlers import handle_text, handle_more_results, handle_movie_click, handle_region_select, choose_region, help_command


logger = logging.getLogger(__name__)


BOT_TOKEN = os.getenv('BOT_TOKEN')

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable is not set")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the /start command."""
    try:
        if "region" not in context.user_data:
            context.user_data["region"] = "IN"
            
        await update.message.reply_text(
            "👋 *Welcome to Turrie!*\n\n"
            "I help you discover movies and find out where to watch them legally.\n\n"
            "🔍 Just send me a movie name\n"
            "🌍 Use /region to change your country\n"
            "ℹ️ Use /help if you’re stuck\n\n"
            "Let’s find something to watch 🎬",
            parse_mode="Markdown"
        )

        logger.info(f"User {update.effective_user.id} started the bot")
    except Exception as e:
        logger.error(f"Error in start command: {e}", exc_info=True)


def build_application():
    """Build and configure the Telegram application."""
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler("region", choose_region))
    app.add_handler(CommandHandler("help", help_command))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    app.add_handler(CallbackQueryHandler(handle_region_select, pattern="^region:"))
    app.add_handler(CallbackQueryHandler(handle_more_results, pattern=r"^more:"))
    app.add_handler(CallbackQueryHandler(handle_movie_click, pattern=r"^movie:"))

    logger.info("Turrie built successfully! He is now alive!!!")
    return app
