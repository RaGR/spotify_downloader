from requests import get, post, session
from bs4 import BeautifulSoup
import tempfile
import os
import music_tag
import time


# دریافت access token. باید برای کار با spotify دریافت بشه.
def get_access_token():
    return get(
        "https://open.spotify.com/get_access_token?reason=transport&productType=web_player"
    ).json()["accessToken"]


# اطلاعات یک track رو از spotify دریافت میکنه.
# ورودی: id track
# خروجی: متادیتای track. میتونیم برای گرفتن اسم خواننده، آلبومش، و بقیه چیز ها از این تابع استفاده کنیم.
def get_track_info(t_id):
    return get(
        f"https://api.spotify.com/v1/tracks/{t_id}",
        headers={
            "user-agent": "Other",
            "authorization": "Bearer " + get_access_token(),
        },
    ).json()


# دریافت یک آیدی ویدیویی یوتیوب، مرتبط به track در spotify
# ورودی: track id
# خروجی: یک json, هاوی status و id
# هشدار: ممکنه خیلی درست جواب نده
def get_youtube_id(t_id):
    return get(
        f"https://api.spotifydown.com/getId/{t_id}",
        headers={
            "referer": "https://spotifydown.com/",
            "origin": "https://spotifydown.com",
            "user-agent": "Other",
        },
    ).json()


# دریافت لینک دانلود از یک track spotify, از سایت spotifymate.com
# توضیحات: این سایت از یوتیوب موزیک آهنگ رو دانلود میکنه و به ما لینک میده و ما میتونیم دانلودش کنیم.
# ورودی: track id
# خروجی: لینک دانلود
def get_spotifymate_url(track_id):
    s = session()
    s.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Origin": "https://spotifymate.com",
            "Referer": "https://spotifymate.com/en",
        }
    )
    r = s.get("https://spotifymate.com/en")
    soup = BeautifulSoup(r.text, "html.parser")
    form = soup.find("form", {"id": "get_video"})
    hidden_input = form.find("input", {"type": "hidden"}) if form else None
    hname = hidden_input.get("name") if hidden_input else None
    hvalue = hidden_input.get("value") if hidden_input else None
    h = {
        "User-Agent": "Other",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    }
    s.headers.update(h)
    form_data = {"url": f"https://open.spotify.com/track/{track_id}", hname: hvalue}
    response = s.post("https://spotifymate.com/action", data=form_data)
    soup = BeautifulSoup(response.text, "html.parser")
    return soup.find(id="download-block").find("a")["href"]


# ی لینک رو دانلود میکنه.
# ورودی:
# bot: object بات برای ویرایش پیام
# msg: پیام برای ویرایش
# fname: اسم فایل برای اینکه قبل از درصد دانلود به کاربر نمایش بده
# url: لینک برای دانلود
# pf: object file برای ذخیره
def download_file(bot, msg, fname, url, tf):
    response = get(url, stream=True, headers={"user-agent": "Other"})
    response.raise_for_status()
    total_length = response.headers.get("content-length")
    if total_length is None:  # اگر طول محتوا مشخص نبود
        tf.write(response.content)
    else:
        total_length = int(total_length)
        downloaded = 0
        done = 0
        # نباید تند تند بات پیام ویرایش بشه، ما میذاریم هر 0.2 ثانیه وضعیت رو آپدیت کنه
        lt = time.time()
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:  # فیلتر کردن chunk های خالی
                tf.write(chunk)
                downloaded += len(chunk)
                c_done = int(100 * downloaded / total_length)
                if time.time() - lt > 0.2 and done != c_done:
                    lt = time.time()
                    bot.edit_message_text(
                        chat_id=msg.chat.id,
                        message_id=msg.message_id,
                        text=f"{fname}\n\nدر حال دانلود، {done}%",
                    )
                    done = c_done
        tf.flush()


# یک لینک spotify که به این تابع داده بشه، اطلاعاتش رو دریافت میکنه، اونو دانلود میکنه، و با توجه به اطلاعاتی که دریافت کرده، متا دیتای فایل رو ست میکنه. در نهایت، مسیر فایل دانلود شده رو بر میگردونه. فایل توی پوشه SMusic میره که در جایی که همین اسکریپت اجرا میشه ساخته میشه.
# bot object بات های تلگرام هست که برای edit یا send message لازمه وجود داشته باشه
# msg پارامتری هست که از طریق ربات های تلگرامی باید بهش داده بشه. مثلا میشه برای edit message ازش استفاده کرد.
def download_and_set_meta_data(bot, msg, link):
    if "spotify.com/track/" in link:
        id = link.split("/")[-1]
        bot.edit_message_text(
            chat_id=msg.chat.id, message_id=msg.message_id, text="در حال دریافت اطلاعات"
        )
        info = get_track_info(id)
        bot.edit_message_text(
            chat_id=msg.chat.id,
            message_id=msg.message_id,
            text=" and ".join([x["name"] for x in info["artists"]])
            + " - "
            + info["name"]
            + "\n\nدر حال دانلود",
        )
        download_link = get_spotifymate_url(id)
        fp = tempfile.TemporaryFile()
        download_file(
            bot,
            msg,
            " and ".join([x["name"] for x in info["artists"]]) + " - " + info["name"],
            download_link,
            fp,
        )
        os.makedirs("SMusic", exist_ok=True)
        fname = (
            " and ".join([x["name"] for x in info["artists"]])
            + " - "
            + info["name"]
            + ".mp3"
        )
        target_file_path = os.path.join("SMusic", fname)
        f2 = open(target_file_path, "wb")
        fp.seek(0)
        f2.write(fp.read())
        f2.close()
        fp.close()
        fl = music_tag.load_file(target_file_path)
        fl.set("tracktitle", info.get("name"))
        fl.set("artist", " and ".join([x["name"] for x in info["artists"]]))
        fl.set(
            "album", info["album"]["name"] + " (" + info["album"]["album_type"] + ")"
        )
        fl.set(
            "albumartist", " and ".join([x["name"] for x in info["album"]["artists"]])
        )
        fl.set("tracknumber", info.get("track_number"))
        fl.set("totaltracks", info["album"]["total_tracks"])
        fl.set("discnumber", info.get("discnumber"))
        fl.save()
        return target_file_path
    else:
        print("this kind of url is not supported: ", link)
    return None
