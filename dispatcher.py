import asyncio
import datetime
from datetime import datetime
from news_formatter import NewsFormatter 

class Dispatcher:

    def __init__(self, adapters, storage, telegram, yandex, check_interval):
   
        self.adapters = adapters  
        self.storage = storage
        self.telegram = telegram
        self.yandex = yandex
        self.check_interval = check_interval
        self.running = False

    async def run_once(self):
        print(f"Проверка в {datetime.now().strftime('%H:%M:%S')}")

        total_new = 0

        for adapter in self.adapters:
            new_count = await self._check_adapter(adapter)
            if (new_count is None):
                total_new += 0
            else:
                total_new += new_count

        return total_new

    async def _check_adapter(self, adapter):

        try:
        
            last_id = await self.storage.get_last_id(adapter.source_code)
            print(f"[{adapter.name}] Последний id: {last_id}")

            time_start = datetime.now()
            new_news = await adapter.fetch_new_news(last_id)
            time_finish = datetime.now()
            total_time = time_finish-time_start
            print(f"Время получения новстей: {total_time.seconds} сек.")

            if not new_news:
                return 0

            if new_news:

                max_id = max(new_news, key=lambda x: x['id'])['id']
                await self.storage.update_id(adapter.source_code, max_id, last_id)

            chat_ids = await self.storage.get_all_activate_users_tg()
            logins = await self.storage.get_all_activate_users_yx()


            for news in new_news:
                await self._send_news(news, adapter.source_code, chat_ids, logins, news.get('media_items'))

            print(f"[{adapter.name}] Новых: {len(new_news)}")
            return len(new_news)
        except Exception as ex:
            print(f"Ошибка получения новостей: {ex}")

    async def _send_news(self, news, source_code, chat_ids, logins, media_items):

        if source_code == "hr_portal":
            tg_text = NewsFormatter.for_telegram_from_hr(news)
            yx_text = NewsFormatter.for_yandex_from_hr(news)
        
        elif source_code == "tg_channel":
            tg_text = NewsFormatter.for_telegram(news)
            yx_text = NewsFormatter.for_yandex_from_telegram(news)
        
        elif source_code == "yx_channel":
            tg_text = NewsFormatter.for_telegram_from_yandex(news)
            yx_text = NewsFormatter.for_yandex(news)
        
        else:
            print(f"Неизвестный источник: {source_code}")
            return

        if chat_ids:
            # if media_items:
            #     caption = news.get('caption', '')
            #     if len(caption) >= 1000:
            #         print("Слишком большая caption. Отправка без картинок")
            #         await self.telegram.send_to_many(tg_text, chat_ids)
            #     else:
            #         await self.telegram.send_to_many("<b>Заголовок: 📢 Новая новость в TeamVibe!</b>", chat_ids)
            #         await self.telegram.send_media_to_many(media_items, caption, chat_ids)
            # else:
            await self.telegram.send_to_many(tg_text, chat_ids)
        
        if logins:
            await self.yandex.send_to_many(yx_text, logins)

    async def stop(self):
        self.running = False

    async def run_forever(self):
        self.running = True
        print(f"Диспетчер запущен. Интервал: {self.check_interval} сек")
        print(f"Адаптеры: {[a.name for a in self.adapters]}")

        try: 
            while self.running:
                
                new_count = await self.run_once()
                if new_count > 0:
                    print(f"Всего новых: {new_count}")
                print(f"Следующая проверка через {self.check_interval} сек\n")
                
                for _ in range(self.check_interval):
                    if not self.running:
                        break
                    await asyncio.sleep(1)
        except asyncio.CancelledError:
            print("Диспетчер отменён")
            self.running = False
            raise
        except Exception as e:
            print(f"Ошибка в диспетчере: {e}")
            self.running = False
 