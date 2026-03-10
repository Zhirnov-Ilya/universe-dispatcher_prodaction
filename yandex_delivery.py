import aiohttp
import asyncio

class YandexDelivery:
    
    def __init__(self, bot_token, config):
        self.bot_token = bot_token
        self._session = None
        self._config = config
        self._urls = config.load_config('yandex')
        self._setup_headers()
    
    def _setup_headers(self):
        self.headers = {"Authorization": f"OAuth {self.bot_token}"}
    
    async def _get_session(self):
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session
    
    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def _make_request(self, method: str, url: str, **kwargs):
        try:
            session = await self._get_session()
            kwargs['headers'] = self.headers
            async with session.request(method, url, **kwargs) as response:
                return await response.json()
        except Exception as ex:
            print(f"Ошибка запроса: {ex}")
    
    async def send_message(self, login: str, text: str):
        url = self._urls['send_message_url']
        response = await self._make_request(
            'POST',
            url,
            json={"login": login, "text": text}
        )
        return response and response.get('ok', False)
    
    async def send_to_many(self, text, logins):
        if not logins:
            return 0
        
        try:
            tasks = [self.send_message(login, text) for login in logins]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            successful = sum(1 for r in results if isinstance(r, bool) and r)
            print(f"Яндекс: успешно - {successful}")
            return successful
            
        except Exception as ex:
            print(f"Ошибка в send_to_many: {ex}")
            return 0
    
    async def __aenter__(self):
        self._session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()