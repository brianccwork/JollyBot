FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py classic_bot.py responses.py data_loader.py ./
COPY data/ ./data/
COPY images/ ./images/
CMD ["python", "main.py"]
