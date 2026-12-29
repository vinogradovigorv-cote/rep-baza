import asyncio, os, socket, aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.client.session.aiohttp import AiohttpSession
from keyboards import contact_kb, cabinet_kb, admin_kb
from handlers import student, admin

ADMIN_ID = int(os.getenv("ADMIN_TG_ID"))
API = os.getenv("API_URL")

session = AiohttpSession()
bot = Bot(os.getenv("BOT_TOKEN"), session=session)
dp = Dispatcher()

@dp.message(CommandStart())
async def start(msg: Message):
    if msg.from_user.id == ADMIN_ID:
        await msg.answer("Вы — репетитор. Админ-панель:", reply_markup=admin_kb())
    else:
        await msg.answer(
            "Привет! Я кабинет репетитора.\n"
            "Чтобы получить доступ, поделитесь номером телефона — "
            "он должен быть в списке у репетитора.",
            reply_markup=contact_kb()
        )

@dp.message(F.contact)
async def contact(msg: Message):
    phone = msg.contact.phone_number
    # Нормализация: оставляем только цифры, 8→7, добавляем 7 если 10 цифр
    digits = ''.join(c for c in phone if c.isdigit())
    if len(digits) == 11 and digits[0] == '8':
        digits = '7' + digits[1:]
    elif len(digits) == 10:
        digits = '7' + digits
    phone = digits
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(family=socket.AF_INET)) as s:
        async with s.get(f"{API}/check_whitelist?phone={phone}") as r:
            ok = (await r.json()).get("allowed")
        if ok:
            async with s.post(f"{API}/register", json={
                "tg_id": msg.from_user.id, "phone": phone,
                "name": msg.from_user.first_name}) as r:
                await r.json()
            await msg.answer("Доступ открыт 👇", reply_markup=cabinet_kb())
        else:
            await msg.answer("Номер не в списке. Попросите репетитора добавить вас.")

dp.include_router(student.router)
dp.include_router(admin.router)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
