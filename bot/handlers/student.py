import os, aiohttp
from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards import cabinet_kb
router = Router()

@router.callback_query(F.data == "pay_lesson")
async def pay_lesson(cb: CallbackQuery):
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{os.getenv('API_URL')}/create_payment",
                          json={"tg_id": cb.from_user.id, "lessons_count": 1}) as r:
            d = await r.json()
    if d.get("url"):
        await cb.message.answer(f"Оплата 1 занятия (1500₽):\n{d['url']}")
    else:
        await cb.message.answer("Не удалось создать платёж.")

@router.message(F.text == "🎓 Кабинет")
async def cabinet_btn(msg):
    await msg.answer("Ваш кабинет:", reply_markup=cabinet_kb())
