import aiohttp
from aiohttp import web
import asyncio
import json
from dataclasses import dataclass
from config_loader import Config
from datetime import datetime

class BotCommand:
    SUBSCRIBE_TG = "Подписаться на рассылку в Telegram"
    UNSUBSCRIBE_TG = "Отписаться от рассылки в Telegram"
    SUBSCRIBE_YX = "Подписаться на рассылку в Яндекс Мессенджере"
    UNSUBSCRIBE_YX = "Отписаться от рассылки в Яндекс Мессенджере"
    CURRENT_SUB = "Текущие подписки"
    LINK_TELEGRAM = "Привязать Telegram-аккаунт"
    FIND_OUT_LOGIN = "Узнать логин"


@dataclass
class YandexBotConfig:
    bot_token: str
    webhook_url: str
    send_message_url: str

    @classmethod
    def from_config(cls, config: Config):
        yandex_config = config.load_config('yandex')
        return cls(
            bot_token=yandex_config['bot_token'],
            webhook_url=yandex_config['set_webhook'],
            send_message_url=yandex_config['send_message_url']
        )

class YandexBot:

    WELCOME_MESSAGE = """✨ Добро пожаловать в **Яндекс Бот**!

     Здесь вы можете настроить доставку 
     корпоративных новостей
"""

    def __init__(self, config: YandexBotConfig, storage):
        self.config = config
        self.storage = storage
        self._session = None
        self._setup_ui_texts()
        self._setup_headers()
        self.new_messages = []

    def _setup_ui_texts(self):
        self.subscribe_tg = BotCommand.SUBSCRIBE_TG
        self.unsubscribe_tg = BotCommand.UNSUBSCRIBE_TG
        self.subscribe_yx = BotCommand.SUBSCRIBE_YX
        self.unsubscribe_yx = BotCommand.UNSUBSCRIBE_YX
        self.current_sub = BotCommand.CURRENT_SUB
        self.link_telegram = BotCommand.LINK_TELEGRAM
        self.find_out_login = BotCommand.FIND_OUT_LOGIN

        self.keyboard = [{"text": btn} for btn in [
            self.subscribe_tg,
            self.unsubscribe_tg,
            self.subscribe_yx,
            self.unsubscribe_yx,
            self.current_sub,
            self.find_out_login
        ]]

        self.keyboard.append({"text": self.link_telegram, "url": "https://t.me/universe_data_bot"})
    
    def _setup_headers(self):
        self.headers = {"Authorization": f"OAuth {self.config.bot_token}"}
    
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
            print("Ошибка запроса: ", ex)
    
    async def send_message_with_buttons(self, login: str, text: str, btn=None):
        if btn is None:
            btn = self.keyboard
        return await self._make_request(
            'POST',
            self.config.send_message_url,
            json={
                "login": login,
                "text": text,
                "inline_keyboard": btn
            }
        )

    async def send_message(self, login: str, text: str):
        response = await self._make_request(
            'POST',
            self.config.send_message_url,
            json={"login": login, "text": text}
        )
        return response and response.get('ok', False)

    async def send_welcome(self, login: str):
        return await self.send_message_with_buttons(login, self.WELCOME_MESSAGE)

    async def set_webhook(self, webhook_url):
        print("Установка новго веб-хука: ", webhook_url)
        return await self._make_request(
            "POST",
            self.config.webhook_url,
            json={"webhook_url": webhook_url}
        )
    
    async def handle_webhook(self, request):
        try:
            data = await request.json()
            asyncio.create_task(self._process_webhook_data(data))
            return web.json_response({'ok': True}, status=200)
        except Exception as ex:
            print(f"Ошибка обработки вебхука: {ex}")
            return web.Response(text='Error', status=500)
    
    async def _process_webhook_data(self, data):
        if 'updates' in data:
            for update in data['updates']:
                await self._process_update(update)
                
    async def _process_update(self, update):
        try:

            text = update.get('text')
            user_login = update['from']['login']
            user_fio = update['from']['display_name']
            user_id = update['from']['id']
            chat_type = update['chat']['type']
            important = update.get('important')
            forwarded = update.get('forwarded_messages', [])
   
            if forwarded:
                important = forwarded[0].get('important', False)

            with open('updates.log', 'a', encoding='utf-8') as f:
                f.write(f"{datetime.now()}: {update}\n important: {important}\n login: {user_login}")

            if not text and 'forwarded_messages' in update:
                text = update['forwarded_messages'][0].get('text')

            if chat_type == "private":
                if text == "/start":
                    await self.handle_start(user_login, user_id, user_fio)
                elif text == "/help":
                    await self.send_help(user_login, user_id, user_fio)
                elif text in ["/subscribe_tg", self.subscribe_tg]:
                    await self.handle_subscribe_tg(user_login)
                elif text in ["/unsubscribe_tg", self.unsubscribe_tg]:
                    await self.handle_unsubscribe_tg(user_login)
                elif text in ["/subscribe_yx", self.subscribe_yx]:
                    await self.handle_subscribe_yx(user_login)
                elif text in ["/unsubscribe_yx", self.unsubscribe_yx]:
                    await self.handle_unsubscribe_yx(user_login)
                elif text in ["/status", self.current_sub]:
                    await self.handle_status(user_login)
                elif text in ["/login", self.find_out_login]:
                    await self.handle_login(user_login)
                else:
                    await self.send_help(user_login, user_id, user_fio)

            elif chat_type == "group" and user_login == "hr-brand@universe-data.ru":
                self.new_messages.append({
                    'id': f"yx_{update.get('update_id')}",
                    'text': text,
                    'login': user_login,
                })

        except Exception as ex:
            print(f"Ошибка обработки обновления: {ex}")


    async def get_new_messages(self, last_id=None):
        messages = self.new_messages.copy()
        self.new_messages.clear()
        print(f"messages: {messages}")
        return messages

    async def send_help(self, login: str, id, fio):
        if not await self.storage.check_exist_yx_login(login):
            await self.storage.add_user_yx(login, id, fio)
        return await self.send_message_with_buttons(login, "Доступные команды")

    async def check_link(self, login: str):
        tg_id = await self.storage.get_tg_id_by_yx(login)
        if not tg_id:
            await self.send_message_with_buttons(
                login, 
                f"❌ Для использования бота необходимо привязать Telegram-аккаунт!\nВаш логин: {login}"
            )
        return tg_id

    async def handle_login(self, login: str):
        await self.send_message_with_buttons(
            login, 
            f"Ваш логин: {login}"
        )
  


    async def handle_start(self, login: str, id, fio):
        if not await self.storage.check_exist_yx_login(login):
            await self.storage.add_user_yx(login, id, fio)
        await self.send_welcome(login)
    
    async def handle_subscribe_tg(self, login: str):
        tg_id = await self.check_link(login)
        if tg_id:
            await self.storage.subscribe_user_tg(tg_id)
            await self.send_message_with_buttons(login, "✅ Подписка на Telegram включена!")

    async def handle_unsubscribe_tg(self, login: str):
        tg_id = await self.check_link(login)
        yx_sub = await self.storage.check_active_yx(login)
        if not yx_sub:
            await self.send_message_with_buttons(login, "❌ Нельзя отменить подписку!\nВы должны быть подписаны хотя бы в одном мессенджере!")
        else:
            if tg_id:
                await self.storage.unsubscribe_user_tg(tg_id)
                await self.send_message_with_buttons(login, "❌ Подписка на Telegram отключена")
    
    async def handle_status(self, login: str):
        tg_id = await self.check_link(login)
        if tg_id:
            active_tg = "**активна** ✅" if await self.storage.check_active_tg(tg_id) else "**неактивна** ❌"
            active_yx = "**активна** ✅" if await self.storage.check_active_yx(login) else "**неактивна** ❌"
            
            await self.send_message_with_buttons(
                login, 
                f"Ваши подписки:\n\n"
                f"Telegram: {active_tg}\n"
                f"Яндекс: {active_yx}"
            )
         
    async def handle_subscribe_yx(self, login: str):
        tg_id = await self.check_link(login)
        if tg_id:
            await self.storage.subscribe_user_yx(login)
            await self.send_message_with_buttons(login, "✅ Подписка на Яндекс включена!")
        
    async def handle_unsubscribe_yx(self, login: str):
        tg_id = await self.check_link(login)
        tg_sub = await self.storage.check_active_tg(tg_id)
        if not tg_sub:
            await self.send_message_with_buttons(login, "❌ Нельзя отменить подписку!\nВы должны быть подписаны хотя бы в одном мессенджере!")
        else:
            if tg_id:
                await self.storage.unsubscribe_user_yx(login)
                await self.send_message_with_buttons(login, "❌ Подписка на Яндекс отключена")
        
    