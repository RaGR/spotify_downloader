import telebot
from telebot.types import InputFile

TOKEN = "TOKEN"

bot = telebot.TeleBot(TOKEN)


@bot.message_handler(commands=["start"])
def start_func(message):
    bot.send_message(
        message.chat.id,
        "سلام، خوش اومدی. لطفا برای دریافت فایل spotify, یک لینک از صفحه فایلت برام ارسال کن",
    )


@bot.message_handler(
    func=lambda message: message.text.startswith("https://open.spotify.com/track/")
)
def track_download(message):
    # دریافت پیامی که ارسال میشود برای ادیت همان پیام به جای فرستادن پیام های دیگر
    msg = bot.send_message(message.chat.id, "در حال پردازش...")
    # از sp تابع download_and_set_meta_data رو باید بیاریم تا کار دانلود رو توی اون فایل انجام بدیم
    from sp import download_and_set_meta_data

    try:
        downloaded_file = download_and_set_meta_data(bot, msg, message.text)
        if downloaded_file:
            bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=msg.message_id,
                text="در حال ارسال فایل",
            )
            bot.send_audio(message.chat.id, InputFile(downloaded_file))
            bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=msg.message_id,
                text="ارسال با موفقیت انجام شد",
            )
    except Exception as e:
        print(e)
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=msg.message_id,
            text="در هنگام پردازش مشکلی پیش آمد. لطفا مجددا تلاش کنید",
        )


bot.polling()
