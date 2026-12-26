import os
from aiogram.types import WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder

def contact_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📱 Поделиться контактом", request_contact=True)
    return kb.as_markup()

def cabinet_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="🎓 Личный кабинет", web_app=WebAppInfo(url=os.getenv("WEBAPP_URL")))
    kb.button(text="💳 Оплатить занятие", callback_data="pay_lesson")
    return kb.as_markup()

def admin_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📅 Календарь (веб)", web_app=WebAppInfo(url=os.getenv("WEBAPP_URL") + "/admin.html"))
    kb.button(text="👥 Ученики", callback_data="admin_students")
    kb.button(text="➕ Добавить номер в whitelist", callback_data="admin_add_phone")
    kb.button(text="💰 Симулировать оплату (mock)", callback_data="admin_mock_pay")
    return kb.as_markup()
