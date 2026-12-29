FROM python:3.11-slim
WORKDIR /app
COPY api/requirements.txt /app/api/requirements.txt
COPY bot/requirements.txt /app/bot/requirements.txt
RUN pip install --no-cache-dir -r /app/api/requirements.txt -r /app/bot/requirements.txt
COPY api/ /app/api/
COPY bot/ /app/bot/
COPY db/ /app/db/
COPY db/init.sql /app/init.sql
COPY api/static /app/static
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh
EXPOSE 8000
CMD ["/app/entrypoint.sh"]
