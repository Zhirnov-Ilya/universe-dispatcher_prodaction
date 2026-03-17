from base_adapter import BaseNewsAdapter

class YandexChannelAdapter(BaseNewsAdapter):
    
    def __init__(self, yandex_bot):  
        super().__init__(
            name="Яндекс канал",
            source_code="yx_channel"
        )
        self.bot = yandex_bot 
    
    async def fetch_new_news(self, last_id=None):

        raw_messages = await self.bot.get_new_messages(last_id)
        
        news_items = []
        for msg in raw_messages:
            news_item = self._convert_to_news_item(msg)
            if news_item:
                news_items.append(news_item)
        
        return news_items
    
    def _convert_to_news_item(self, raw_message):
        return {
            'id': raw_message['id'],
            'source_code': "yx_channel",
            'title': "Новая новость в Яндекс Мессенджере!",
            'content': raw_message.get('text', ''),
            'content_type': 'text',
            'media_items': [],
            'link': 'https://messenger.360.yandex.ru/#/chats/0%2F0%2F40ca9c48-8579-4281-815d-9059e04e1daa'
        }
    
    async def fetch_news(self):
        try:
            return await self.fetch_new_news()
        except Exception as ex:
            print(f"Yandex Fetch_news error", ex)



    