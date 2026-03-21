from aiogram import Bot
from base_adapter import BaseNewsAdapter
from datetime import datetime

from storage import NewsStorage
from config_loader import Config
import asyncio

class TelegramChannelAdapter(BaseNewsAdapter):  
    
    def __init__(self, bot_token, channel_username):

        super().__init__(
            name="Telegram канал",
            source_code="tg_channel"
        )
        self.bot = Bot(token=bot_token)
        self.channel = channel_username
        self._offset = 0
    
    async def fetch_new_news(self, last_id=None):

        if last_id:
            self._offset = int(last_id.split('_')[1]) + 1 if '_' in last_id else 0
        
        updates = []
        try:
            updates = await self.bot.get_updates(
                offset=self._offset,
                timeout=5
            )
        except Exception as ex:
            print(f"Не удалось получить новости: {ex}")

        grouped = {}
        singles = []
        
        for update in updates:
            if not (update.message or update.channel_post):
                continue
                
            msg = update.message or update.channel_post

            if not msg.sender_chat or msg.sender_chat.type != "channel":
                continue

            if msg.media_group_id:
                group_id = msg.media_group_id
                if group_id not in grouped:
                    grouped[group_id] = []
                grouped[group_id].append((update, msg))
            else:
                singles.append((update, msg))
        
        news_items = []

        for group_id, messages in grouped.items():

            messages.sort(key = lambda x: x[1].message_id)

            main_msg = next((m for _, m in messages if m.caption), messages[0][1])

            max_update_id = max(upd.update_id for upd, _ in messages)
            news_id = f"tg_{max_update_id}"

            link = f"https://t.me/{self.channel.replace('@', '')}/{main_msg.message_id}"
            print(f"link - {link}")

            with open('updates.log', 'a', encoding='utf-8') as f:
                f.write(f"{datetime.now()}: {messages}\n\n")
                f.write(f"link - {link}")

            
            media_items = []
            for upd, msg in messages:
                if msg.photo and msg.photo[-1].file_id:
                    media_items.append({'type': 'photo', 'file_id': msg.photo[-1].file_id})
                if msg.video:
                    media_items.append({'type': 'video', 'file_id': msg.video.file_id})

            news_item = {
                'id': news_id,
                'source_code': "tg_channel",
                'media_group_id': group_id,
                'title': "Новый пост в Team Vibe",
                'content': main_msg.html_text,
                'caption': main_msg.caption or "",
                'content_type': 'media_group',
                'media_items': media_items,
                'link': link,
            }
            news_items.append(news_item)

        for update, msg in singles:
            news_id = f"tg_{update.update_id}" 
            news_item = self._convert_single_message(msg, news_id)
            if news_item:
                news_items.append(news_item)
        
        for item in news_items:
             print(f"Новость ID: {item['id']}")

        return news_items 
    
    def _convert_single_message(self, message, news_id):
        
        content_type = "text"
        media_items = []

        link = f"https://t.me/{self.channel.replace('@', '')}/{message.message_id}"
        print(f"link - {link}")

        
        with open('updates.log', 'a', encoding='utf-8') as f:
            f.write(f"{datetime.now()}: {message}\n\n")
            f.write(f"link - {link}")

        if message.photo:
            content_type = "photo"
            media_items = [{'type': 'photo', 'file_id':message.photo[-1].file_id}]
        elif message.video:
            content_type = "video"
            media_items = [{'type': 'video', 'file_id': message.video.file_id}]

        news_item = {
            'id': news_id,
            'source_code': "tg_channel",
            'title': "Новый пост в Team Vibe",
            'content': message.html_text or message.caption_html or "",
            'caption': message.caption or "",
            'content_type': content_type,
            'media_items': media_items,
            'link': link
        }
        
        return news_item
    
    async def fetch_news(self):
        try:
            return await self.fetch_new_news()
        except Exception as ex:
            print(f"Fetch_news error: ", ex)
    
    async def close(self):
        if self.bot:
            await self.bot.session.close()
            print("Сессия Telegram адаптера закрыта")
    

async def main():
    async with NewsStorage() as storage:
        config = Config()
        bot_token = config.load_config('telegram')['bot_reader']
        adapter = TelegramChannelAdapter(bot_token, "test_universe_dispatcher")
        items = await adapter.fetch_new_news()
        await adapter.close()

if __name__ == "__main__":
    asyncio.run(main())