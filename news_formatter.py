from bs4 import BeautifulSoup
import html
import re

class NewsFormatter:

    RUBRIC_EMOJIS = {
        'Anniversary time': '🎉',
        'Career upgrade': '🚀',
        'день рождения': '🎂',
        'Farewell message': '👋',
        "It's a baby": '👶',
        'Mission completed': '😎',
        'Важные события': '📌',
        'Добро пожаловать': '🤗',
        'Мероприятия': '📆',
        'офис': '🏠',
        'праздники': '🎊',
        'С Днём Свадьбы': '👰🤵'
    }
    
    @staticmethod
    def for_telegram_from_hr(news_item):

        title = NewsFormatter._escape_html(news_item.get('title', ''))
        content = NewsFormatter._escape_html(news_item.get('content', ''))
        rubric = NewsFormatter._escape_html(news_item.get('rubric', 'Без рубрики'))
        link = NewsFormatter._escape_html(news_item.get('link', '#'))
        
        emoji = NewsFormatter.RUBRIC_EMOJIS.get(rubric, '📰')
        
        return (
            f"<b>🌠 Новость Моей Команды</b>\n" 
            f"<i>{title}</i>\n"
            f"{emoji} <b>Рубрика</b>: <i>{rubric}</i>\n"
            f"🔗 <a href='{link}'><b>Прочитать новость</b></a>"
        )
    
    @staticmethod
    def for_yandex_from_hr(news_item):
        
        title = news_item.get('title', '')
        content = news_item.get('content', '')
        rubric = news_item.get('rubric', 'Без рубрики')
        link = news_item.get('link', '#')
        
        emoji = NewsFormatter.RUBRIC_EMOJIS.get(rubric, '📌')
        
        return (
            f"**🌠 Новость Моей Команды**\n"
            f"__{title}__\n"
            f"{emoji} **Рубрика**: __{rubric}__\n"
            f"🔗 [**Прочитать новость**]({link})"
        )
    
    @staticmethod
    def _escape_html(text):
        if not text:
            return ""
        return (text.replace('&', '&amp;')
                   .replace('<', '&lt;')
                   .replace('>', '&gt;')
                   .replace('"', '&quot;')
                   .replace("'", '&#39;'))
    
    @staticmethod
    def for_telegram(news_item):
        
        title = news_item.get('title', '')
        content = news_item.get('content', '')
        link = news_item.get('link', '')
        

        return f"<b>{title}</b>\n<a href='{link}'>🔗<b>Прочитать пост</b></a>"
    
    @staticmethod
    def for_yandex(news_item):

        title = news_item.get('title', '')
        content = news_item.get('content', '')
        link = news_item.get('link', '')
        
        return f"**{title}**\n🔗[**Прочитать пост**]({link})"

    @staticmethod
    def for_yandex_from_telegram(news_item):
        
        title = news_item.get('title', '')
        content = NewsFormatter._parser_for_yandex(news_item.get('content', ''))
        link = news_item.get('link', '')
        
        return f"**{title}**\n🔗[**Прочитать пост**]({link})"
        

    
    @staticmethod
    def for_telegram_from_yandex(news_item):
        
        title = news_item.get('title', '')
        content = NewsFormatter._parser_for_telegram(news_item.get('content', ''))
        link = news_item.get('link', '')

        return f"<b>{title}</b>\n<a href='{link}'>🔗<b>Прочитать пост</b></a>"
        


    
    @staticmethod
    def _parser_for_yandex(html_content):
        
        if not html_content: return ""

        try:

            soup = BeautifulSoup(html_content, 'html.parser')
            for tag in soup.find_all("i"):
                text = ' '.join(tag.get_text().split())
                tag.replace_with(f"__{text}__")

            for tag in soup.find_all("tg-emoji"):
                text = ' '.join(tag.get_text().split())
                tag.replace_with(f"{text}")
            
            for tag in soup.find_all("b"):
                text = ' '.join(tag.get_text().split())
                tag.replace_with(f"**{text}**")
            
            for tag in soup.find_all("s"):
                text = ' '.join(tag.get_text().split())
                tag.replace_with(f"~~{text}~~")

            for link in soup.find_all("a"):
                href = link.get('href')
                text = link.get_text()
                link.replace_with(f"[{text}]({href})")
            
            
            return str(soup)

        except Exception as ex:
            print(f"Ошибка парсинга tg_html: {ex}")
    
    @staticmethod
    def _parser_for_telegram(text):

        try:
            text = html.escape(text)

            text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
            text = re.sub(r'__(.*?)__', r'<i>\1</i>', text)
            text = re.sub(r'~~(.*?)~~', r'<s>\1</s>', text)
            text = re.sub(r'\+\+(.*?)\+\+', r'<u>\1</u>', text)
            
            
            text = re.sub(r'\[(.*?)\]\((.*?)\)', r'<a href="\2">\1</a>', text)
            
            return text
    
        except Exception as ex:
            print(f"Ошибка парсинга yx_markdown: {ex}")
