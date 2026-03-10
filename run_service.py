import asyncio
from storage import NewsStorage
from hr_portal_adapter import HRPortalAdapter
from telegram_adapter import TelegramChannelAdapter  
from yandex_adapter import YandexChannelAdapter
from dispatcher import Dispatcher
from config_loader import Config
from telegram_delivery import TelegramDelivery
from telegram_bot import NewsBot
from yandex_delivery import YandexDelivery
from yandex_bot import YandexBot, YandexBotConfig
from webhook_server import WebhookServer

async def run_all():

    config = Config()

    async with NewsStorage() as storage:

        news_bot = NewsBot(
            token=config.load_config('telegram')['bot_token'],
            storage=storage
        )

        telegram_sender = TelegramDelivery(
            bot_token=config.load_config('telegram')['bot_token'],
            default_chat_id=config.load_config('telegram')['chat_id']
        )

        yandex_sender = YandexDelivery(
            bot_token=config.load_config('yandex')['bot_token'],
            config=config
        )

        yx_bot_config = YandexBotConfig.from_config(config)
        yx_bot = YandexBot(yx_bot_config, storage)
        yx_adapter = YandexChannelAdapter(yx_bot) 
        
        server = WebhookServer(yx_bot, "0.0.0.0", 8080)
        await server.start()
        await yx_bot.set_webhook(config.load_config('server')['base_url'])

        hr_adapter = HRPortalAdapter(
            base_url=config.load_config('hr_portal')['base_url'],
            api_url=config.load_config('hr_portal')['api_url'],
            username=config.load_config('hr_portal')['username'],
            password=config.load_config('hr_portal')['password'],
            api_token=config.load_config('hr_portal')['api_token']
        )
        await hr_adapter.connect()

        tg_adapter = TelegramChannelAdapter(
            bot_token=config.load_config('telegram')['bot_reader'],
            channel_username="test_universe_dispatcher"  
        )

        dispatcher = Dispatcher(
            adapters=[hr_adapter, tg_adapter, yx_adapter], 
            storage=storage,
            telegram=telegram_sender,
            yandex=yandex_sender,
            check_interval=30
        )

        dispatcher_task = asyncio.create_task(dispatcher.run_forever())
        bot_task = asyncio.create_task(news_bot.run())

        try:
            print("Запуск Universe Dispatcher!")
            done, pending = await asyncio.wait(
            [dispatcher_task, bot_task],
            return_when=asyncio.FIRST_EXCEPTION
          )

            for task in done:
                if task.exception():
                    print(f"Задача завершилась с ошибкой: {task.exception()}")
        except:
            dispatcher.running = False
            await asyncio.sleep(2)
        finally:
            print("Завершение работы...")
            dispatcher.running = False
            dispatcher_task.cancel()
            bot_task.cancel()

            await asyncio.sleep(2)

            await server.stop()
            await yx_bot.close()
            await yandex_sender.close()
            await hr_adapter.close()
            await tg_adapter.close()

     
            tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
            for task in tasks:
                task.cancel()

            await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.sleep(0.5)
            print("Диспетчер остановлен")

if __name__ == "__main__":
    try:
        asyncio.run(run_all())
    except Exception:
        print("Диспетчер остановлен")
