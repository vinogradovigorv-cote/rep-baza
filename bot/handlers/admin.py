import os, aiohttp
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from keyboards import admin_kb
router = Router()
ADMIN_ID = int(os.getenv("ADMIN_TG_ID"))
API = os.getenv("API_URL")

@router.message(Command("admin"))
async def admin_cmd(msg: Message):
    if msg.from_user.id != ADMIN_ID:
        return
    await msg.answer("Админ-панель:", reply_markup=admin_kb())

@router.callback_query(F.data == "admin_students")
async def admin_students(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID: return
    async with aiohttp.ClientSession() as s:
        async with s.get(f"{API}/admin/students") as r:
            st = await r.json()
    if not st:
        await cb.message.answer("Пока нет учеников."); return
    lines = [f"• {x['name']} | тел {x['phone']} | баланс {x['balance']}" for x in st]
    await cb.message.answer("Ученики:\n" + "\n".join(lines))

@router.callback_query(F.data == "admin_add_phone")
async def ask_phone(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID: return
    await cb.message.answer("Отправьте номер в формате +79991234567")
    # ждём ответ следующим сообщением

@router.message(F.text.regexp(r"^\+?\d{10,15}$"))
async def add_phone(msg: Message):
    if msg.from_user.id != ADMIN_ID: return
    phone = msg.text.replace(" ", "").replace("+", "")
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{API}/admin/add_whitelist", json={"phone": phone}) as r:
            d = await r.json()
    await msg.answer("✅ Добавлен в whitelist" if d.get("ok") else "Ошибка")

@router.callback_query(F.data == "admin_mock_pay")
async def mock_pay(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID: return
    await cb.message.answer("Отправьте tg_id ученика, которому начислить 1 занятие:")

@router.message(F.text.regexp(r"^\d{5,}$"))
async def mock_pay_target(msg: Message):
    if msg.from_user.id != ADMIN_ID: return
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{API}/admin/mock_credit", json={"tg_id": int(msg.text)}) as r:
            d = await r.json()
    await msg.answer("Начислено 1 занятие ✅" if d.get("ok") else "Не найдено")
