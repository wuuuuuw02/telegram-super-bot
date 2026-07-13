from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
import os
from dotenv import load_dotenv
import asyncio

load_dotenv()

giga = GigaChat(
    credentials=os.getenv("GIGACHAT_AUTH_KEY"),
    scope=os.getenv("GIGACHAT_SCOPE"),
    verify_ssl_certs=False
)

async def ask_ai(user_message: str) -> str:
    """
    Асинхронный запрос к GigaChat
    """
    try:
        # Создаем объект Chat с сообщениями
        chat = Chat(
            messages=[
                Messages(
                    role=MessagesRole.SYSTEM,
                    content="Ты полезный ассистент. Отвечай кратко и по делу на русском языке."
                ),
                Messages(
                    role=MessagesRole.USER,
                    content=user_message
                )
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        # Запускаем синхронный метод в отдельном потоке
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: giga.chat(chat))
        
        return response.choices[0].message.content
        
    except Exception as e:
        print(f"Ошибка при обращении к GigaChat: {e}")
        return "Извините, произошла ошибка при обработке запроса. Попробуйте позже."