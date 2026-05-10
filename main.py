# =====================================================================
#  DESERT BOX  -  @desertwebstore_bot
#  Single-file Telegram Movie Streaming & Search Bot
#  Author : Soumya  |  Stack : Python + pyTelegramBotAPI + Firebase RTDB
# ---------------------------------------------------------------------
#  HIGH-LEVEL FLOW
#   1. User sends a movie name  ->  bot queries OMDb  ->  sends poster
#      with two inline buttons (Play Online / Download MP4).
#   2. Admin (after /login) can:
#        - /setserver <url>      change the streaming source for EVERYONE
#                                instantly (stored in Firebase).
#        - /broadcast <message>  send a message to every saved user.
#   3. Every chat_id that talks to the bot is silently saved into the
#      `users` node of Firebase so broadcasts can reach the whole base.
# =====================================================================

import telebot                                     # pyTelegramBotAPI
import requests                                    # OMDb HTTP calls
import firebase_admin                              # Firebase SDK
from firebase_admin import credentials, db         # Auth + Realtime DB
from telebot import types                          # Inline keyboards


# ---------------------------------------------------------------------
# 1. HARDCODED CONFIGURATION
# ---------------------------------------------------------------------
# These values are intentionally embedded as the project brief required
# a fully self-contained single-file deliverable.  In production you
# would move these into environment variables / a .env file.
# ---------------------------------------------------------------------
BOT_TOKEN       = "8672729591:AAEQ_UnFGz6rI9R1K6wUBrdjic9pm-2GMIY"
OMDB_API_KEY    = "c00e2393"
FIREBASE_DB_URL = "https://camel-cinema-default-rtdb.firebaseio.com"
ADMIN_PASSWORD  = "SOUMYA16210"
EMBED_ENGINE    = "https://desert-stream.vercel.app/embed.html"


# ---------------------------------------------------------------------
# 2. FIREBASE INITIALISATION  (Secure Handshake with Google Cloud)
# ---------------------------------------------------------------------
# `serviceAccountKey.json` is a private key file generated from the
# Firebase console (Project Settings -> Service Accounts).  When we
# pass it to credentials.Certificate(...), the SDK signs every outgoing
# request with that private key.  Google verifies the signature and
# grants us full read/write access to the Realtime Database, so we
# never have to send the password / token over the wire ourselves.
# This is the "secure handshake" - a one-time mutual trust setup.
# ---------------------------------------------------------------------
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred, {
    "databaseURL": FIREBASE_DB_URL
})


# ---------------------------------------------------------------------
# 3. TELEGRAM BOT INSTANCE
# ---------------------------------------------------------------------
# parse_mode="HTML" lets us send <b>bold</b>, <i>italic</i>, etc.
# ---------------------------------------------------------------------
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")


# =====================================================================
#  HELPER LAYER
# =====================================================================

def save_user(chat_id: int) -> None:
    """
    Add the chat_id to the `users` node if it isn't there already.

    WHY THIS MATTERS:
      The /broadcast command iterates over EVERY child of `users/`.
      So every conversation we ever have must be persisted here, exactly
      once.  We use the chat_id as the KEY (not as a value in a list)
      because Firebase keys are unique by definition - this gives us
      O(1) "is this user known?" checks and prevents duplicates without
      having to download the entire user list first.
    """
    ref = db.reference(f"users/{chat_id}")
    if ref.get() is None:                # User unseen before -> insert.
        ref.set({"joined": True})


def is_admin(chat_id: int) -> bool:
    """
    True if this chat_id exists under the `admins/` node.
    Admin status is granted by /login and persisted in Firebase, so a
    user stays admin across bot restarts.
    """
    return db.reference(f"admins/{chat_id}").get() is not None


def get_active_server() -> str:
    """
    Read `config/active_server` from Firebase.  This is the prefix used
    to build the 9xbuddy download URL.  Because we read it on EVERY
    request, the moment an admin runs /setserver the change propagates
    to every user instantly - no redeploy, no restart.
    """
    server = db.reference("config/active_server").get()
    # Fallback so the bot keeps working even before the admin sets one.
    return server or "https://vidsrc.to/embed/movie/"


def fetch_movie(query: str) -> dict | None:
    """
    Hit the OMDb REST API and return the JSON for the first match.
    Returns None when the movie isn't found or the network fails.
    """
    try:
        url = "https://www.omdbapi.com/"
        params = {"t": query, "apikey": OMDB_API_KEY, "plot": "short"}
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        if data.get("Response") == "True":
            return data
    except Exception as e:
        print(f"[OMDb] error: {e}")
    return None


# =====================================================================
#  COMMAND HANDLERS
# =====================================================================

@bot.message_handler(commands=["start"])
def cmd_start(message):
    """Greets the user and registers them for future broadcasts."""
    save_user(message.chat.id)
    bot.send_message(
        message.chat.id,
        "🎬 <b>Welcome to DESERT BOX</b>\n\n"
        "Send me any movie name and I'll fetch its info, a streaming "
        "link and a download link.\n\n"
        "<i>Example:</i> <code>Inception</code>"
    )


# ---------------------------------------------------------------------
# /login <password>   ->   become admin
# ---------------------------------------------------------------------
@bot.message_handler(commands=["login"])
def cmd_login(message):
    """
    Usage: /login SOUMYA16210
    On success we write the chat_id into `admins/<id>` so the bot
    remembers this user as an admin even after a restart.
    """
    save_user(message.chat.id)
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return bot.reply_to(message, "Usage: <code>/login &lt;password&gt;</code>")

    if parts[1].strip() == ADMIN_PASSWORD:
        db.reference(f"admins/{message.chat.id}").set({"granted": True})
        bot.reply_to(message, "✅ <b>Admin access granted.</b>")
    else:
        bot.reply_to(message, "❌ Wrong password.")


# ---------------------------------------------------------------------
# /setserver <url>    ->   change streaming source for everyone
# ---------------------------------------------------------------------
@bot.message_handler(commands=["setserver"])
def cmd_setserver(message):
    """
    Updates `config/active_server`.  Because get_active_server() reads
    this value on every search, the new URL takes effect immediately
    for every user worldwide - this is the "Instant Control" feature.
    """
    if not is_admin(message.chat.id):
        return bot.reply_to(message, "⛔ Admins only.")

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return bot.reply_to(message, "Usage: <code>/setserver &lt;url&gt;</code>")

    new_url = parts[1].strip()
    db.reference("config/active_server").set(new_url)
    bot.reply_to(message, f"✅ Active server updated to:\n<code>{new_url}</code>")


# ---------------------------------------------------------------------
# /broadcast <message>   ->   send to every saved user
# ---------------------------------------------------------------------
@bot.message_handler(commands=["broadcast"])
def cmd_broadcast(message):
    """
    Iterates over every chat_id in `users/` and forwards the text.
    The try/except is critical: if a user has blocked the bot,
    Telegram raises ApiException - we swallow it and keep going so
    one bad user can never crash the broadcast loop.
    """
    if not is_admin(message.chat.id):
        return bot.reply_to(message, "⛔ Admins only.")

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return bot.reply_to(message, "Usage: <code>/broadcast &lt;message&gt;</code>")

    payload = parts[1]
    users   = db.reference("users").get() or {}
    sent, failed = 0, 0

    for uid in users.keys():
        try:
            bot.send_message(int(uid), f"📢 <b>Broadcast</b>\n\n{payload}")
            sent += 1
        except Exception:
            # User blocked the bot, deleted account, etc.  Skip silently.
            failed += 1

    bot.reply_to(
        message,
        f"📨 Broadcast finished.\n✅ Sent: {sent}\n❌ Failed: {failed}"
    )


# =====================================================================
#  SEARCH HANDLER  (catch-all for plain text)
# =====================================================================

@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_search(message):
    """
    Any non-command text is treated as a movie title.  We:
      1. Save the user (broadcast list).
      2. Look the movie up on OMDb.
      3. Reply with the poster + two inline buttons.
    """
    save_user(message.chat.id)
    query = message.text.strip()

    movie = fetch_movie(query)
    if movie is None:
        return bot.reply_to(message, "🔍 Movie not found. Try another title.")

    imdb_id = movie.get("imdbID", "")
    title   = movie.get("Title", "Unknown")
    rating  = movie.get("imdbRating", "N/A")
    plot    = movie.get("Plot", "No description available.")
    poster  = movie.get("Poster", "")

    # -----------------------------------------------------------------
    # Build the two buttons.
    #
    # 🚀 PLAY ONLINE
    #   We append the IMDb ID as a query parameter to our embed engine.
    #   The web side reads `?id=tt1375666` (and may also use #hash
    #   routing) to load the correct stream WITHOUT a full reload.
    #
    # 📥 DOWNLOAD MP4
    #   9xbuddy is a third-party converter that takes ANY video URL,
    #   scrapes its underlying media stream and offers MP4 downloads.
    #   We dynamically read the active streaming server from Firebase,
    #   concatenate the IMDb ID, then URL-encode the whole thing as
    #   the `?url=` parameter for 9xbuddy.  Result:
    #     https://9xbuddy.com/process?url=<server><imdb_id>
    # -----------------------------------------------------------------
    play_url     = f"{EMBED_ENGINE}?id={imdb_id}"
    active_srv   = get_active_server()
    download_url = f"https://9xbuddy.com/process?url={active_srv}{imdb_id}"

    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("🚀 Play Online",  url=play_url),
        types.InlineKeyboardButton("📥 Download MP4", url=download_url),
    )

    caption = (
        f"<b>🎬 {title}</b>\n"
        f"⭐ <b>IMDb:</b> {rating}\n\n"
        f"📝 {plot}"
    )

    # If OMDb returned a poster, send it as a photo; otherwise text only.
    if poster and poster != "N/A":
        bot.send_photo(message.chat.id, poster, caption=caption, reply_markup=kb)
    else:
        bot.send_message(message.chat.id, caption, reply_markup=kb)


# =====================================================================
#  ENTRY POINT
# =====================================================================
if __name__ == "__main__":
    print("🌵 DESERT BOX is online ...")
    # infinity_polling auto-reconnects on network errors.
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)


# =====================================================================
#  ============= VIVA / DOCUMENTATION SECTION =========================
# =====================================================================
#
# 1) HASH ROUTING ↔ IMDb ID
#    The web player at https://desert-stream.vercel.app/embed.html is a
#    Single-Page Application.  It never reloads; instead it inspects
#    the URL fragment (everything after `#` or `?`) and swaps the
#    iframe source on the fly.  Our bot constructs:
#        embed.html?id=tt1375666
#    The client-side JS does:
#        const id = new URLSearchParams(location.search).get("id");
#        // OR for hash routing:
#        const id = location.hash.replace("#/movie/", "");
#        iframe.src = ACTIVE_SERVER + id;
#    Because the IMDb ID is a globally-unique key, the bot and the web
#    player share a single language: pass an ID, get the right movie.
#    No database lookup, no extra API call - the ID itself IS the route.
#
# 2) FIREBASE REALTIME DB = "INSTANT CONTROL"
#    Firebase RTDB is a JSON tree that streams changes to every
#    connected client over a websocket.  Two consequences:
#      a) When the admin runs /setserver, we write to
#         `config/active_server`.  The next OMDb search by ANY user
#         calls get_active_server() which fetches the fresh value -
#         so the new streaming source is live for the whole world
#         within milliseconds, with zero redeploys.
#      b) Admin status (`admins/<id>`) and the user list (`users/<id>`)
#         survive bot restarts because they live in the cloud, not
#         in local memory.  This is what turns a stateless polling
#         script into a stateful, scalable service.
#
# 3) 9xbuddy DOWNLOAD CONVERSION
#    9xbuddy is a public web service that accepts a video page URL
#    via the `?url=` query parameter, then scrapes the actual media
#    file (often an .mp4 hosted on a CDN) and presents direct download
#    links to the visitor.  Our pipeline:
#         active_server  =  e.g.  "https://vidsrc.to/embed/movie/"
#         imdb_id        =  e.g.  "tt1375666"
#         playable_url   =  active_server + imdb_id
#         download_url   =  "https://9xbuddy.com/process?url=" + playable_url
#    The user taps "📥 Download MP4", 9xbuddy resolves the stream and
#    serves the file - all without us ever hosting a single byte of
#    copyrighted content on our own infrastructure.
#
# =====================================================================
