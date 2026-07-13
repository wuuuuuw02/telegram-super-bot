import asyncio
import logging
import os
from ai_module import ask_ai
from sheets_module import add_request_to_sheet, get_last_request, get_statistics
from dotenv import load_dotenv
from aiogram.fsm.context import FSMContext # Менеджер состояний
from aiogram.fsm.state import State, StatesGroup # Описание шагов
from aiogram.filters import StateFilter # Фильтр, чтобы ловить сообщения только в нужном состоянии
from aiogram import Bot, Dispatcher, Router, types
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram import F
from aiogram.filters import Command
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

load_dotenv() # Загружаем переменные из .env файла

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

# Создаем объект с настройками по умолчанию
default_bot_properties = DefaultBotProperties(parse_mode=ParseMode.HTML)
# Включаем логирование, чтобы видеть ошибки и события в консоли
logging.basicConfig(level=logging.INFO)

# 2. Инициализируем объекты Бота и Диспетчера
bot = Bot(token=TOKEN, default=default_bot_properties)
dp = Dispatcher()

# Создаем Роутер. В aiogram 3 вся логика разбивается на роутеры (как маршруты в Django)
router = Router()
# Подключаем роутер к диспетчеру
dp.include_router(router)

class RequestForm(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_service = State()

# 3. Обработчик команды /start
# Декоратор @router.message говорит: "Слушай все сообщения, но срабатывай только если это команда /start"
@router.message(Command('start'))
async def cmd_start(message: types.Message):
    # Отвечаем пользователю. Можно использовать HTML-разметку!
    await message.answer(f"Привет, <b>{message.from_user.first_name}</b>! 👋\nЯ твой первый бот на aiogram 3.")
    await message.answer("Напиши /menu, чтобы узнать, что я умею.")

# # 4. Обработчик команды /help
# @router.message(Command("help"))
# async def cmd_help(message: types.Message):
#     await message.answer("/menu - чтобы ознакомиться с возможностями бота")

@router.message(Command('ask'))
async def cmd_ask(message: types.Message):
    """
    Команда для общения с ИИ
    Использование: /ask <вопрос>
    """
    # Забираем текст после команды /ask
    question = message.text.replace("/ask", "").strip()

    if not question:
        await message.answer("❓ Пожалуйста, задайте вопрос после команды.\n\nПример: `/ask Как написать парсер на Python?`", parse_mode="Markdown")
        return
    
    # Отправляем сообщение "думаю..."
    thinking_msg = await message.answer("Думаю...")

    # Получаем ответ от ИИ
    answer = await ask_ai(question)

    # Удаляем сообщение "думаю..."
    await thinking_msg.delete()

    # Отправляем ответ
    await message.answer(f"<b>Ответ:</b>\n\n{answer}", parse_mode="HTML")

@router.message(Command('menu'))
async def cmd_menu(message: types.Message):
    # Создаем "строителя" клавиатуры. Это самый современный и удобный способ в aiogram 3
    builder = InlineKeyboardBuilder()

    # Добавляем кнопки. 
    # text - то, что видит пользователь.
    # callback_data - скрытый сигнал, который прилетит боту при нажатии.
    builder.button(text="📋 Оставить заявку", callback_data="create_request")
    builder.button(text="ℹ️ Узнать цены", callback_data="show_prices")

    # Кнопка-ссылка. При нажатии откроет Telegram-чат или сайт.
    builder.button(text="📞 Связаться с админом", url="https://t.me/@gooner137") 

    # Собираем кнопки в столбик (по 1 в ряд). Можно сделать в строку, указав другую цифру.
    builder.adjust(1)

    # Отправляем сообщение и "приклеиваем" к нему нашу клавиатуру
    await message.answer("👋 Главное меню. Выберите действие:", reply_markup=builder.as_markup())

@router.callback_query(F.data == 'create_request')
async def process_request(callback: CallbackQuery, state: FSMContext):
    await callback.answer("⏳ Начинаем оформление...")

    # Очищаем предыдущие данные (на случай, если юзер прервал заявку на середине)
    await state.clear()

    # Устанавливаем первый шаг! Бот теперь "ждет имя" от ЭТОГО конкретного юзера.
    await state.set_state(RequestForm.waiting_for_name)

    await callback.message.answer("📝 Отлично! Давайте оформим заявку.\n\nКак вас зовут?")

# ШАГ 1: Принимаем имя
@router.message(RequestForm.waiting_for_name)
async def process_name(message: types.Message, state: FSMContext):
    # Сохраняем имя в "тетрадку" (в словарь data)
    await state.update_data(name=message.text)

    # Переходим на следующий шаг
    await state.set_state(RequestForm.waiting_for_phone)
    await message.answer("📱 Отлично! Напишите ваш номер телефона:")

# ШАГ 2: Принимаем телефон
@router.message(RequestForm.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext):
    await state.update_data(phone=message.text)

    # Переходим к выбору услуги. Тут сделаем кнопки, чтобы юзер не печатал.
    await state.set_state(RequestForm.waiting_for_service)

    builder = InlineKeyboardBuilder()
    builder.button(text="🤖 Telegram-бот", callback_data="service_bot")
    builder.button(text="🕷️ Парсер данных", callback_data="service_parser")
    builder.button(text="🌐 Сайт на Django", callback_data="service_django")
    builder.adjust(1)

    await message.answer("Какую услугу вы хотите заказать?", reply_markup=builder.as_markup())

# ШАГ 3: Принимаем услугу (через callback) и завершаем
@router.callback_query(RequestForm.waiting_for_service, F.data.in_({'service_bot', 'service_parser', 'service_django'}))
async def process_service(callback: CallbackQuery, state: FSMContext, bot: Bot):
        # Сохраняем выбранную услугу
        serivce_name = 'Telegram-бот' if callback.data == "service_bot" else ("Парсер данных" if callback.data == "service_parser" else "Сайт на Django")
        await state.update_data(service=serivce_name)

        # Достаем все сохраненные данные из "тетрадки"
        data = await state.get_data()

        # Формируем красивое сообщение-заявку
        result_msg = (
            f"🚀 <b>Новая заявка с сайта/бота!</b>\n\n"
            f"👤 Имя: {data['name']}\n"
            f"📱 Телефон: {data['phone']}\n"
            f"🛠 Услуга: {data['service']}\n\n"
            f"🆔 ID клиента: <code>{callback.from_user.id}</code>\n"
            f"👤 Username клиента: @{callback.from_user.username or 'не указан'}"
        )

        # 4. ОТПРАВЛЯЕМ ЗАЯВКУ АДМИНУ!
        try:
            await bot.send_message(
                chat_id = ADMIN_ID,
                text=result_msg,
                parse_mode="HTML"
            )
            await callback.message.answer("✅ Спасибо! Ваша заявка принята. Администратор скоро свяжется с вами.")
        except Exception as e:
             # На случай, если админ не написал боту первым (Telegram не дает боту писать людям, которые не нажимали Start)
             print(f"Ошибка отправки админу: {e}")
             await callback.message.answer("⚠️ Произошла техническая ошибка. Пожалуйста, напишите админу напрямую.")
        
        # 🚀 НОВАЯ ФИЧА: Сохраняем в Google Таблицу!
        if add_request_to_sheet(data['name'], data['phone'], data['service']):
            await callback.message.answer("✅ Заявка принята и сохранена в CRM (Google Таблицу)!")
        else:
            await callback.message.answer("⚠️ Заявка отправлена админу, но произошла ошибка с таблицей.")

        await callback.answer()

        # ⚠️ ОЧЕНЬ ВАЖНО: Завершаем FSM. Стираем "тетрадку", чтобы бот вернулся в обычный режим.
        await state.clear()

# 🆕 КОМАНДА /admin - вход в админ-панель
@router.message(Command("admin"))
async def cmd_admin(message: types.Message):
    # Проверяем, что это админ
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет доступа к этой команде.")
        return
    
    # Создаем клавиатуру админ-панели
    builder = InlineKeyboardBuilder()
    builder.button(text="📋 Последние заявки", callback_data="admin_last_requests")
    builder.button(text="📈 Статистика", callback_data="admin_statistics")
    builder.button(text="🔙 Назад в меню", callback_data="admin_back_to_menu")
    builder.adjust(1)

    await message.answer(
        "<b>Админ-панель</b>\n\nВыберите действие:",
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )

# 🆕 Обработчик: Последние заявки
@router.callback_query(F.data == "admin_last_requests")
async def admin_last_requests(callback: CallbackQuery):
    # Проверяем, что это админ
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.answer("Загружаю заявки...")

    # Получаем последние 10 заявок
    requests = get_last_request(limit=10)

    if not requests:
        await callback.message.answer("Заявок пока нет.")
        return
    
    # Формируем красивое сообщение
    text = "📋 <b>Последние 10 заявок:</b>\n\n"

    for i, req in enumerate(requests, 1):
        name = req.get("name", "Не указано")
        phone = req.get("phone", "Не указан")
        service = req.get("service", "Не указана")

        text += f"{i}. 👤 {name}\n"
        text += f"   📱 {phone}\n"
        text += f"   🛠 {service}\n\n"

    await callback.message.answer(text, parse_mode="HTML")


# 🆕 Обработчик: Статистика
@router.callback_query(F.data == "admin_statistics")
async def admin_statistics(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.answer("Считаю статистику...")

    stats = get_statistics()

    text = "📈 <b>Статистика заявок:</b>\n\n"
    text += f"📊 Всего заявок: <b>{stats['total']}</b>\n\n"

    if stats['by_service']:
        text += '🛠 <b>По типам услуг:</b>\n'
        for service, count in stats['by_service'].items():
            text += f"   • {service}: {count}\n"
    else:
        text += "Заявок пока нет."

    await callback.message.answer(text, parse_mode="HTML")

# 🆕 Обработчик: Назад в меню
@router.callback_query(F.data == "admin_back_to_menu")
async def admin_back_to_menu(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.answer()
    await callback.message.answer("Главное меню. Используйте /menu для навигации.")

# Ловим скрытый сигнал "show_prices"
@router.callback_query(F.data == "show_prices")
async def process_price(callback: CallbackQuery):
    await callback.answer() # Просто убираем "крутилку", без текста
    await callback.message.answer("💰 Наши цены:\n- Бот под ключ: от 5000₽\n- Парсер: от 2000₽")
# 5. Главная функция запуска
async def main():
    # Очищаем очередь обновлений (на случай, если бот падал, пока ты его не запускал)
    await bot.delete_webhook(drop_pending_updates=True)
    print("🤖 Бот успеншо запущен и слушает сообщениея...")
    # Запускаем "поллинг" - бот начинает постоянно опрашивать сервера Telegram на предмет новых сообщений
    await dp.start_polling(bot)

# Точка входа
if __name__ == '__main__':
    try:
        # Запускаем асинхронный цикл событий
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен пользователем.")