from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, StateFilter
from aiogram.types import BotCommand, BotCommandScopeDefault
from storage import NewsStorage
import asyncio
from config_loader import Config
from aiogram.fsm.state import State, StatesGroup
from aiogram.client.session.aiohttp import AiohttpSession

class LinkState(StatesGroup):
    waiting_for_yandex_login = State()

class Messages:
    START = (
        "✨ <b>Добро пожаловать в бота Universe Dispatcher!</b>\n\n"
        "Перед началом использования бота необходимо привязать Яндекс Мессенджер\n\n"
        "Доступные команды:\n"
        # "/subscribe - подписаться\n"
        # "/unsubscribe - отписаться\n"
        "/start - Приветствие и подписка\n"
        "/link_yandex - Привязать Яндекс Мессенджер\n"
        "/unlink_yandex - Отвязать Яндекс Мессенджер\n"
        "/my_link - Привязанный аккаунт\n"
        "/help  - Помощь и информация"
    )
    SUBSCRIBED = "✅ Вы подписались на рассылку!"
    UNSUBSCRIBED = "❌ Вы отписались от рассылки"
    HELP = (
        "<b>Доступные команды:</b>\n\n"
        "/start - Начать работу и подписаться\n"
        # "/subscribe - Подписаться на новости\n"
        # "/unsubscribe - Отписаться от новостей\n"
        "/link_yandex - Привязать Яндекс Мессенджер\n"
        "/unlink_yandex - Отвязать Яндекс Мессенджер\n"
        "/my_link - Привязанный аккаунт\n"
        "/help - Помощь и информация\n\n"
        "📰 Новости автоматически приходят из портала Моя Команда, общего чата в Яндекс Мессенджере и Телеграм-канала Team Vibe!"
    )
    LINK_YX = ("🔗 Введите ваш логин (email) от Яндекс Мессенджера:\n"
               "Пример: ivan.ivanov@example.ru")
    MY_LINK =  "Привязанный логин - "
    UNLINK = "✅ Вы отвязали логин! Чтобы привязать Яндекс Мессенджер введите команду /link_yandex"

class NewsBot:

    def __init__(self, token , storage):

        self.bot = Bot(token=token)
        self.dp = Dispatcher()
        self.storage = storage

        self.dp.message(Command("start"))(self.start_handler)
        # self.dp.message(Command("subscribe"))(self.subscribe_handler)
        # self.dp.message(Command("unsubscribe"))(self.unsubscribe_handler)
        self.dp.message(Command("link_yandex"))(self.link_yandex_start)
        self.dp.message(Command("unlink_yandex"))(self.unlink_yandex)
        self.dp.message(Command("my_link"))(self.my_link)
        self.dp.message(StateFilter(LinkState.waiting_for_yandex_login))(self.link_yandex_finish)
        self.dp.message(Command("help"))(self.help_handler)

        self.dp.startup.register(self.set_commands)
        

    async def set_commands(self):

        commands = [
            BotCommand(command="start", description="Начать работу"),
            # BotCommand(command="subscribe", description="Подписаться на рассылку"),
            # BotCommand(command="unsubscribe", description="Отписаться от рассылки"),
            BotCommand(command="link_yandex", description="Привязать Яндекс Мессенджер"),
            BotCommand(command="unlink_yandex", description="Отвязать Яндекс Мессенджер"),
            BotCommand(command="my_link", description="Привязанный аккаунт"),
            BotCommand(command="help", description="Помощь и информация"),
        ]
        await self.bot.set_my_commands(commands, BotCommandScopeDefault())

    async def help_handler(self, message):

        help_text = (Messages.HELP)
        await message.answer(help_text, parse_mode="HTML")

    async def start_handler(self, message):
        user = message.from_user

        await self.storage.add_user_tg(
            user_id = user.id,
            chat_id = message.chat.id,
            user_name = user.username
        )

        await message.answer(Messages.START, parse_mode = "HTML")

    async def subscribe_handler(self, message):

        await self.storage.subscribe_user_tg(message.from_user.id)
        await message.answer(Messages.SUBSCRIBED)
    
    async def unsubscribe_handler(self, message):
        await self.storage.unsubsribe_user_tg(message.from_user.id)
        await message.answer(Messages.UNSUBSCRIBED)
    
    async def unlink_yandex(self, message):
        await self.storage.delete_link_tg_yx_by_tg_id(message.from_user.id)
        await message.answer(Messages.UNLINK)
    
    async def my_link(self, message):
        try:
            link = await self.storage.get_current_login_by_tg(message.from_user.id)
            if (link is not None):
                text_message = Messages.MY_LINK + link 
                await message.answer(text_message)
            else:
                await message.answer("Яндекс Мессенджер не привязан!")
        except Exception as ex:
            print(f"Error - {ex}")

    async def link_yandex_start(self, message, state):
        await message.answer(Messages.LINK_YX, parse_mode='HTML')
        await state.set_state(LinkState.waiting_for_yandex_login)
    
    
    
    async def link_yandex_finish(self, message, state):
        yandex_login = message.text.strip()
        if await self.storage.check_exist_yx_login(yandex_login):
            already_exists = await self.storage.check_exist_yx_login_tg_id(yandex_login)
            if already_exists > 0:
                await message.answer(f"❌ Логин {yandex_login} уже привязан!")
            else:
                await self.storage.link_accounts(message.from_user.id, yandex_login)
                await message.answer(f"✅ Яндекс Мессенджер {yandex_login} привязан!")
                await self.storage.subscribe_user_yx(yandex_login)
                await state.clear()
        else:
            await message.answer(f"❌ Логин {yandex_login} не найден!\n Напишите боту в Яндекс Мессенджере")
            await state.clear()

    async def run(self):
        retry_delay = 3 
            
        while True:
            try:
                await self.dp.start_polling(self.bot)
            except Exception as ex:
                print("Ошибка запуска бота: ", ex)
                print(f"Повторная попытка через {retry_delay} секунд")
                await asyncio.sleep(retry_delay)


async def main():

    async with NewsStorage() as storage:
        config = Config()
        token = config.load_config('telegram')['bot_token']
        bot = NewsBot(token, storage)
        await bot.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот отключен")
        