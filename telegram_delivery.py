import asyncio
from aiogram import Bot
from telegram.constants import ParseMode
from aiogram.types import InputMediaPhoto, InputMediaVideo

class TelegramDelivery:

    def __init__(self, bot_token, default_chat_id=None):
        self.bot_token = bot_token
        self.default_chat_id = default_chat_id
        self.bot = Bot(token=bot_token)

    async def send_notification(self, text, chat_id=None):

        target_chat = chat_id or self.default_chat_id

        if not target_chat:
            print("Не указан chat_id для отправки")
            return False

        try:
            await self.bot.send_message(
                chat_id=target_chat,
                text=text,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True
            )
            return True

        except Exception as e:
            print(f"Ошибка отправки в Telegram: {e}")
            return False

    async def send_to_many(self, text, chat_ids):

        if not chat_ids:
            return 0
            
        try:
            tasks = [self.send_notification(text, chat_id) for chat_id in chat_ids]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            successful = sum(1 for r in results if isinstance(r, bool) and r)
            failed = len(results) - successful

            print(f"Telegram: успешно - {successful}, неудачно - {failed}")
            return successful

        except Exception as ex:
            print(f"Ошибка в send_to_many: {ex}")
            return 0

    async def send_media_group(self, chat_id, media_items, caption=""):

        if not media_items:
            return False
        
        media = []
        
        for i, item in enumerate(media_items):
            if item['type'] == 'photo':
                if i == 0 and caption:
                    media.append(InputMediaPhoto(
                        media=item['file_id'],
                        caption=caption,
                        parse_mode='HTML'
                    ))
                else:
                    media.append(InputMediaPhoto(media=item['file_id']))
            
            elif item['type'] == 'video':
                if i == 0 and caption:
                    media.append(InputMediaVideo(
                        media=item['file_id'],
                        caption=caption,
                        parse_mode='HTML'
                    ))
                else:
                    media.append(InputMediaVideo(media=item['file_id']))
        
        try:
            await self.bot.send_media_group(chat_id=chat_id, media=media)
            return True
        except Exception as e:
            print(f"Ошибка отправки медиа: {e}")
            return False
    
    async def send_media_to_many(self, media_items, caption, chat_ids):
        if not chat_ids:
            return 0
        
        try:
            tasks = [self.send_media_group(chat_id, media_items, caption) for chat_id in chat_ids]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            successful = sum(1 for r in results if isinstance(r, bool) and r)
            print(f"Telegram медиа: успешно - {successful}")
            for i, r in enumerate(results):
                if isinstance(r, Exception):
                    print(f"Ошибка для получателя {i}: {r}")
                else:
                    successful += 1
            return successful
        except Exception as ex:
            print(f"Ошибка в send_media_to_many: {ex}")
            return 0
    
        
