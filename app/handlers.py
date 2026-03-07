import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from app.movies import search_movies, get_movie_details, get_movie_providers, get_movie_trailer


logger = logging.getLogger(__name__)


REGION_NAMES = {
    "IN": "🇮🇳 India",
    "US": "🇺🇸 USA",
    "GB": "🇬🇧 UK",
    "CA": "🇨🇦 Canada",
    "AU": "🇦🇺 Australia"
}


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle text messages and search for movies."""
    query = update.message.text.strip()

    if not query:
        return

    try:
        movies = search_movies(query)

        if not movies:
            await update.message.reply_text("❌ No movies found.")
            return

        keyboard = [
            [InlineKeyboardButton(
                text=f"{movie['title']} ({movie['year']})" if movie["year"] else movie["title"],
                callback_data=f"movie:{movie['id']}"
            )]
            for movie in movies
        ]

        keyboard.append([
            InlineKeyboardButton(text="➡️ Next", callback_data=f"more:{query}:2")
        ])

        await update.message.reply_text("🎬 Search results:", reply_markup=InlineKeyboardMarkup(keyboard))
        logger.info(f"User {update.effective_user.id} searched: {query} - Found {len(movies)} results")

    except Exception as e:
        logger.error(f"Error in handle_text: {e}", exc_info=True)
        await update.message.reply_text("❌ An error occurred while searching. Please try again.")


async def handle_more_results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle 'More results' button clicks to show next page of search results."""
    query = update.callback_query

    try:
        await query.answer()

        parts = query.data.split(":", 2)
        search_query = parts[1]
        page = int(parts[2])

        movies = search_movies(search_query, page=page, limit=10)

        if not movies:
            await query.answer("❌ No more results found.", show_alert=True)
            return

        keyboard = [
            [InlineKeyboardButton(
                text=f"{m['title']} ({m['year']})" if m["year"] else m["title"],
                callback_data=f"movie:{m['id']}"
            )]
            for m in movies
        ]

        nav_buttons = []
        if page > 1:
            nav_buttons.append(
                InlineKeyboardButton(text="⬅️ Previous", callback_data=f"more:{search_query}:{page - 1}")
            )

        nav_buttons.append(
            InlineKeyboardButton(text="➡️ Next", callback_data=f"more:{search_query}:{page + 1}")
        )

        keyboard.append(nav_buttons)

        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
        logger.info(f"User {update.effective_user.id} viewed page {page} for '{search_query}'")

    except Exception as e:
        logger.error(f"Error in handle_more_results: {e}", exc_info=True)
        try:
            await query.answer("❌ Error loading more results.", show_alert=True)
        except Exception as e:
            logger.error(f"Error in handle_more_results: {e}", exc_info=True)


async def handle_movie_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle movie button clicks and display movie details with streaming providers."""
    query = update.callback_query

    try:
        await query.answer()

        movie_id = int(query.data.split(":", 1)[1])

        details = get_movie_details(movie_id)
        region = context.user_data.get("region", "IN")
        providers = get_movie_providers(movie_id, region=region)
        trailer_url = get_movie_trailer(movie_id)
        streaming_url = f"https://www.vidking.net/embed/movie/{movie_id}"

        text = (
            f"🎬 *{details['title']}* ({details['year']})\n"
            f"⭐ Rating: {details['rating']}/10\n\n"
        )

        if details.get("overview"):
            overview = details['overview']
            if len(overview) > 300:     # Telegram message limit is 4096 chars, caption limit is 1024
                overview = overview[:297] + "..."
            text += f"📝 *Overview:*\n{overview}\n\n"

        if not providers:
            text += "😔 This movie isn’t available on major platforms in your region right now. Try changing your region with /region."
        else:
            flatrate = [p['name'] for p in providers if p['type'] == 'flatrate']
            rent = [p['name'] for p in providers if p['type'] == 'rent']
            buy = [p['name'] for p in providers if p['type'] == 'buy']

            text += "🎬 *Available on:*\n\n"

            if flatrate:
                text += "📺 *Stream:*\n" + "\n".join(f"  • {p}" for p in flatrate) + "\n\n"
            if rent:
                text += "💰 *Rent:*\n" + "\n".join(f"  • {p}" for p in rent) + "\n\n"
            if buy:
                text += "🛒 *Buy:*\n" + "\n".join(f"  • {p}" for p in buy)

        text += "\n\n───────────────────────\n🎬 Powered by TMDB\n🤖 Bot: Turrie"

        buttons = []
        if trailer_url:
            buttons.append([InlineKeyboardButton("🎞 Watch Trailer", url=trailer_url)])

        if streaming_url:
            buttons.append([InlineKeyboardButton("🎬 Stream Free Online", url=streaming_url)])

        reply_markup = InlineKeyboardMarkup(buttons) if buttons else None

        if details.get('poster_url'):
            bot = query.get_bot()
            chat_id = query.message.chat.id

            await bot.delete_message(chat_id=chat_id, message_id=query.message.message_id)

            await bot.send_photo(
                chat_id=chat_id,
                photo=details['poster_url'],
                caption=text,
                parse_mode="Markdown",
                reply_markup=reply_markup
            )
        else:
            await query.edit_message_text(
                text=text,
                parse_mode="Markdown",
                reply_markup=reply_markup
            )

        logger.info(f"User {update.effective_user.id} viewed details for movie {movie_id}")

    except Exception as e:
        logger.error(f"Error in handle_movie_click: {e}", exc_info=True)
        try:
            await query.edit_message_text("❌ Failed to load movie details. Please try again.")
        except Exception as e:
            logger.error(f"Error in handle_movie_click: {e}", exc_info=True)


async def choose_region(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /region command to show region selection."""
    current_region = context.user_data.get("region", "IN")
    current_region_name = REGION_NAMES.get(current_region, current_region)

    keyboard = [
        [
            InlineKeyboardButton("🇮🇳 India", callback_data="region:IN"),
            InlineKeyboardButton("🇺🇸 USA", callback_data="region:US"),
        ],
        [
            InlineKeyboardButton("🇬🇧 UK", callback_data="region:GB"),
            InlineKeyboardButton("🇨🇦 Canada", callback_data="region:CA"),
        ],
        [
            InlineKeyboardButton("🇦🇺 Australia", callback_data="region:AU"),
        ]
    ]

    await update.message.reply_text(
        f"🌍 *Current region:* {current_region_name}\n\n"
        "Select a new region:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_region_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle region selection from inline keyboard."""
    query = update.callback_query

    try:
        await query.answer()

        region = query.data.split(':', 1)[1]
        region_name = REGION_NAMES.get(region, region)

        context.user_data['region'] = region

        await query.edit_message_text(
            f"✅ Region set to *{region_name}*\n\n"
            "Now search for a movie to see streaming providers! 🎬",
            parse_mode="Markdown"
        )
        logger.info(f"User {update.effective_user.id} set region to {region}")

    except Exception as e:
        logger.error(f"Error in handle_region_select: {e}", exc_info=True)
        try:
            await query.answer("❌ Error setting region.", show_alert=True)
        except Exception as e:
            logger.error(f"Error in handle_select_region: {e}", exc_info=True)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command to show usage instructions."""
    await update.message.reply_text(
        "🤖 *Turrie — Movie Discovery Bot*\n\n"
        "Here's what I can do:\n"
        "• Send a movie name to search\n"
        "• Show where you can stream, rent, or buy it\n"
        "• Show trailers and posters\n\n"
        "*Commands:*\n"
        "/start — Start the bot\n"
        "/region — Choose your country\n"
        "/help — Show this help message\n\n"
        "🎬 Try searching for a movie now!",
        parse_mode="Markdown"
    )
    