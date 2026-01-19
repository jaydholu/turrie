import os
import logging
from contextlib import asynccontextmanager
from telegram import Update
from fastapi import FastAPI, Request
from app.bot import build_application


logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)


BOT_TOKEN = os.getenv('BOT_TOKEN')
WEBHOOK_URL = os.getenv('WEBHOOK_URL')

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable is not set")
if not WEBHOOK_URL:
    raise ValueError("WEBHOOK_URL environment variable is not set")


logger = logging.getLogger(__name__)
telegram_app = build_application()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle: startup and shutdown."""
    logger.info("Starting Telegram bot...")

    try:
        await telegram_app.initialize()
        await telegram_app.bot.set_webhook(WEBHOOK_URL)

        webhook_info = await telegram_app.bot.get_webhook_info()
        logger.info(f"Webhook set to: {webhook_info.url}")

        yield

    finally:
        logger.info("Shutting down Telegram bot...")
        await telegram_app.shutdown()


app = FastAPI(lifespan=lifespan)


@app.get('/')
def root():
    """Root endpoint with bot status."""
    return {
        'status': 'running',
        'bot': 'Telegram Movies Bot',
        'webhook': WEBHOOK_URL
    }


@app.get('/health')
def health():
    """Health check endpoint."""
    return {'status': 'healthy'}


@app.post('/webhook')
async def telegram_webhook(request: Request):
    """Handle incoming webhook requests from Telegram."""
    try:
        data = await request.json()
        update = Update.de_json(data, telegram_app.bot)
        await telegram_app.process_update(update)
        return {'ok': True}

    except Exception as e:
        logger.error(f"Error processing webhook: {e}", exc_info=True)
        return {'ok': False, 'error': str(e)}
