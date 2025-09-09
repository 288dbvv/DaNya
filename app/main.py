import asyncio
import logging
import sys

from os import getenv
from os import remove as rmFile

from aiogram import Bot, Dispatcher, html
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.filters.callback_data import CallbackData, CallbackQuery
from aiogram.types import Message, FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder

import yt_dlp
from time import time_ns as time

# Bot token can be obtained via https://t.me/BotFather
TOKEN = getenv("BOT_TOKEN")

# All handlers should be attached to the Router (or Dispatcher)

dp = Dispatcher()

class GetCallback(CallbackData, prefix="Get", sep="|"):
    u: str # uploader
    v: str # video id
    s: str # social
    def get_url(self):
        return f'https://www.{self.s}/@{self.u}/video/{self.v}'

class DownloadCallback(GetCallback, prefix="Download"):
    h: int # height

@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    """
    This handler receives messages with `/start` command
    """
    await message.answer(f"Введите ссылку на видео...")


@dp.message()
async def echo_handler(message: Message) -> None:
    """
    Handler will forward receive a message back to the sender

    By default, message handler will handle all message types (like a text, photo, sticker etc.)
    """
    try:
        URL = message.text
        builder = InlineKeyboardBuilder()
        ydl_opts = {}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(URL, download=False)
        params = {
            "s" : info["webpage_url_domain"],
            "v" : info["id"], 
            "u" : info["uploader"]
        }
        builder.button(text=f"Скачать✅", callback_data=GetCallback(**params).pack())
        await message.answer_photo(info["thumbnail"], caption=info["title"],
        reply_markup=builder.as_markup());
    except Exception:
        await message.answer("Возникла ошибка, возможно неверно указан адрес ссылки!")

@dp.callback_query(GetCallback.filter())
async def send_resolutions(query: CallbackQuery, callback_data: GetCallback):
    URL = callback_data.get_url()
    builder = InlineKeyboardBuilder()
    ydl_opts = {}
    heights = {*{}}

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(URL, download=False)

    for i in ydl.sanitize_info(info)["formats"]:
        if "height" in i: heights.add(i["height"])

    for index in heights:
        params = {
            "s" : info["webpage_url_domain"],
            "v" : info["id"], 
            "u" : info["uploader"],
            "h" : index
        }
        builder.button(text=f"{index} ⬇", callback_data=DownloadCallback(**params).pack())
    builder.adjust(3)
    await query.message.edit_reply_markup(reply_markup=builder.as_markup())

@dp.callback_query(DownloadCallback.filter())
async def send_video(query: CallbackQuery, callback_data: DownloadCallback):
    fmt = None
    chat_id = str(query.message.chat.id)
    t = str(time())
    URL = callback_data.get_url()
    change_height = callback_data.h
    ydl_opts = {}

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(URL, download=False)
    for i in ydl.sanitize_info(info)["formats"]:
        if "height" in i:
            if i["height"] == change_height: fmt = i; break
    
    filepath = "temp/" + callback_data.v + "_" + chat_id + "_" + t + "." + fmt['ext']
    
    ydl_opts = {
        'format' : f'{fmt["format_id"]}',
        'outtmpl': f'{"./"+filepath}',
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        error_code = ydl.download([URL])

    document = FSInputFile("./"+filepath, filename=f"download.{fmt['ext']}")
    await query.message.edit_reply_markup()
    await query.message.answer_document(document=document)
    rmFile(filepath)

async def main() -> None:
    # Initialize Bot instance with default bot properties which will be passed to all API calls
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    # And the run events dispatching
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())