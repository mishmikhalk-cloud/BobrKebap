import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

BOT_TOKEN = "9023401990:AAF-LesXUz1R_ahmLSeOGtAkcruj0npxbzk"

# Меню товаров: ключ -> (название, цена)
MENU = {
    "standard": ("Шаурма стандартная 200г", 13),
    "cheese":   ("Шаурма сырная 350г", 17),
}


class OrderStates(StatesGroup):
    choosing = State()
    entering_quantity = State()


def build_menu(has_items: bool = False) -> InlineKeyboardMarkup:
    kb = [
        [InlineKeyboardButton(text="Шаурма стандартная 200г — 13 руб", callback_data="add_standard")],
        [InlineKeyboardButton(text="Шаурма сырная 350г — 17 руб", callback_data="add_cheese")],
    ]
    if has_items:
        kb.append([InlineKeyboardButton(text="✅ Это всё", callback_data="checkout")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


dp = Dispatcher(storage=MemoryStorage())


@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await state.update_data(cart=[])
    await state.set_state(OrderStates.choosing)
    await message.answer(
        "Привет! Что ты выберешь?",
        reply_markup=build_menu(has_items=False),
    )


@dp.callback_query(F.data.startswith("add_"))
async def add_item(callback: CallbackQuery, state: FSMContext):
    key = callback.data.removeprefix("add_")
    if key not in MENU:
        await callback.answer()
        return

    name, price = MENU[key]
    await state.update_data(current_key=key)
    await state.set_state(OrderStates.entering_quantity)
    await callback.message.edit_text(
        f"Ты выбрал: <b>{name}</b> — {price} руб.\n\n"
        f"1 шт или своё количество? Напиши число.",
        parse_mode="HTML",
    )
    await callback.answer()


@dp.message(OrderStates.entering_quantity)
async def enter_quantity(message: Message, state: FSMContext):
    try:
        qty = int((message.text or "").strip())
        if qty <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Пожалуйста, введи целое число больше 0. Например: 1 или 2.")
        return

    data = await state.get_data()
    key = data.get("current_key")
    if not key or key not in MENU:
        await message.answer("Что-то пошло не так, начни заново: /start")
        return

    name, price = MENU[key]
    cart = data.get("cart", [])
    cart.append({"key": key, "name": name, "price": price, "qty": qty})
    await state.update_data(cart=cart, current_key=None)

    total_items = sum(i["qty"] for i in cart)
    total_sum = sum(i["price"] * i["qty"] for i in cart)

    await message.answer(
        f"Хорошо! Добавлено: {name} × {qty} = <b>{price * qty} руб.</b>\n"
        f"В корзине: {total_items} шт на <b>{total_sum} руб.</b>\n\n"
        f"Что-то ещё?",
        parse_mode="HTML",
        reply_markup=build_menu(has_items=True),
    )
    await state.set_state(OrderStates.choosing)


@dp.callback_query(F.data == "checkout")
async def checkout(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", [])
    if not cart:
        await callback.answer("Корзина пуста", show_alert=True)
        return

    lines = ["🛒 <b>Твой заказ:</b>"]
    total = 0
    for item in cart:
        s = item["price"] * item["qty"]
        total += s
        lines.append(f"• {item['name']} × {item['qty']} = {s} руб.")
    lines.append(f"\n💰 <b>Итого: {total} руб.</b>")
    lines.append("\nСпасибо за заказ! 🥙")

    await callback.message.edit_text("\n".join(lines), parse_mode="HTML")
    await state.clear()
    await callback.answer("Заказ оформлен ✅")


@dp.message(OrderStates.choosing)
async def choosing_fallback(message: Message):
    await message.answer("Пожалуйста, выбери из меню 👆")


async def main():
    bot = Bot(token=BOT_TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())