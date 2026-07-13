# Берем легкий образ Python
FROM python:3.11-slim

# Устанавливаем рабочую папку внутри контейнера
WORKDIR /app

# Копируем файл с зависимостями и ставим их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь наш код в контейнер
COPY . .

# Команда, которая запустит бота при старте контейнера
CMD ["python", "bot.py"]