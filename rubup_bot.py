import asyncio
import os
import secrets
import random
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (Message, CallbackQuery, InlineKeyboardMarkup,
                           InlineKeyboardButton, FSInputFile, InputMediaPhoto)
from aiogram.filters import CommandStart, CommandObject, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

TOKEN = "9133883650:AAEeRwUsB-njcfLTnhogsTWIZ6kfpP5PL0M"
BOT_USERNAME = "RubUpVapp_Bot"
SUPPORT_URL = "https://t.me/giftotcmarket"
CHANNEL_URL = "https://t.me/RubUpMarkets"

IMG_DIR = "assets"
IMG_MAIN = f"{IMG_DIR}/main_menu.jpg"
IMG_DEAL = f"{IMG_DIR}/new_deal.jpg"
IMG_BAL  = f"{IMG_DIR}/balance.jpg"
IMG_REQ  = f"{IMG_DIR}/requisites.jpg"
IMG_LANG = f"{IMG_DIR}/language.jpg"

GREEN, RED, PURPLE = "success", "danger", "primary"


class StyledButton(InlineKeyboardButton):
    style: str | None = None


def b(text, cd=None, style=None, url=None):
    btn = StyledButton(text=text, callback_data=cd, url=url)
    if style:
        btn.style = style
    return btn


def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)


reqs: dict[int, dict[str, str]] = {}
user_product: dict[int, str] = {}
balances: dict[int, dict[str, float]] = {}
lang: dict[int, str] = {}
last_msg_info: dict[int, dict] = {}
deals: dict[str, dict] = {}
deals_by_num: dict[int, str] = {}
used_nums: set[int] = set()
moderators: set[int] = set()

DEAL_NUM_MIN = 232
DEAL_NUM_MAX = 15000
bot: Bot = None


def gen_deal_num() -> int:
    while True:
        n = random.randint(DEAL_NUM_MIN, DEAL_NUM_MAX)
        if n not in used_nums:
            used_nums.add(n)
            return n


async def safe_del(chat_id: int, msg_id: int | None):
    if not msg_id:
        return
    try:
        await bot.delete_message(chat_id, msg_id)
    except Exception:
        pass


async def show(uid: int, caption: str, markup: InlineKeyboardMarkup, image: str | None = None):
    has_image = bool(image and os.path.exists(image))
    info = last_msg_info.get(uid)

    if info:
        msg_id = info["msg_id"]
        old_is_photo = info["type"] == "photo"
        old_image = info.get("image")

        try:
            if has_image and old_is_photo:
                if old_image == image:
                    await bot.edit_message_caption(
                        chat_id=uid,
                        message_id=msg_id,
                        caption=caption,
                        reply_markup=markup,
                        parse_mode="HTML"
                    )
                else:
                    await bot.edit_message_media(
                        chat_id=uid,
                        message_id=msg_id,
                        media=InputMediaPhoto(
                            media=FSInputFile(image),
                            caption=caption,
                            parse_mode="HTML"
                        ),
                        reply_markup=markup
                    )
                info["image"] = image
                return
            elif (not has_image) and (not old_is_photo):
                await bot.edit_message_text(
                    chat_id=uid,
                    message_id=msg_id,
                    text=caption,
                    reply_markup=markup,
                    parse_mode="HTML"
                )
                return
            else:
                await safe_del(uid, msg_id)
                last_msg_info.pop(uid, None)
        except TelegramBadRequest as e:
            err = str(e).lower()
            if "message is not modified" in err:
                return
            await safe_del(uid, msg_id)
            last_msg_info.pop(uid, None)
        except Exception:
            await safe_del(uid, msg_id)
            last_msg_info.pop(uid, None)

    if has_image:
        sent = await bot.send_photo(uid, FSInputFile(image), caption=caption,
                                    reply_markup=markup, parse_mode="HTML")
        last_msg_info[uid] = {"msg_id": sent.message_id, "type": "photo", "image": image}
    else:
        sent = await bot.send_message(uid, caption, reply_markup=markup, parse_mode="HTML")
        last_msg_info[uid] = {"msg_id": sent.message_id, "type": "text", "image": None}


FIAT = [("RUB", "Рубли · RUB"), ("UAH", "Гривны · UAH"), ("KZT", "Тенге · KZT"),
        ("BYN", "Белорусские рубли · BYN"), ("CNY", "Юани · CNY"), ("KRW", "Воны · KRW"),
        ("EUR", "Евро · EUR"), ("UZS", "Сумы · UZS"), ("VISA", "Visa карта")]
CRYPTO = [("stars", "Звёзды Telegram"), ("GRAM", "GRAM"), ("TON", "TON"), ("USDT", "USDT"),
          ("BTC", "BTC"), ("ETH", "ETH"), ("SOL", "SOL"), ("TRX", "TRX")]
FIAT_KEYS = {k for k, _ in FIAT}
CRYPTO_KEYS = {k for k, _ in CRYPTO}
NAMES = {**{k: k for k, _ in CRYPTO}, "RUB": "Рубли", "UAH": "Гривны", "KZT": "Тенге",
         "BYN": "Белорусские рубли", "CNY": "Юани", "KRW": "Воны", "EUR": "Евро",
         "UZS": "Сумы", "VISA": "Visa карта", "stars": "Звёзды Telegram"}

PRODUCTS = [("gift", "NFT-Подарок / Подарок"), ("chat", "Канал / чат"),
            ("stars", "Звёзды"), ("username", "NFT-Юзернейм / Тег"), ("other", "Другое")]


async def screen_main(uid: int):
    text = (
        "Добро пожаловать\n\n"
        "<blockquote>RubUp | Market — Мы специализированный сервис "
        "по обеспечению безопасности внебиржевых сделок. "
        "Удобный и быстрый вывод средств.</blockquote>\n\n"
        "<blockquote>Комиссия сервиса: 0%\n"
        "Режим работы: 24/7\n"
        "Техническая поддержка: @giftotcmarket\n"
        f"Канал: {CHANNEL_URL}</blockquote>\n\n"
        "Выберите нужный раздел ниже:"
    )
    rows = [
        [b("Создать сделку", "deal", GREEN),        b("Мой баланс", "balance", GREEN)],
        [b("Мои сделки", "deals", GREEN),           b("Реквизиты", "reqs", GREEN)],
        [b("Канал", url=CHANNEL_URL, style=GREEN),  b("Изменить язык", "lang", GREEN)],
        [b("Поддержка", url=SUPPORT_URL, style=GREEN)],
    ]
    await show(uid, text, kb(rows), IMG_MAIN)


async def screen_role(uid: int):
    rows = [
        [b("Я Продавец", "role:seller", GREEN)],
        [b("Я Покупатель", "role:buyer", GREEN)],
        [b("Вернуться в меню", "main", RED)],
    ]
    await show(uid, "Выберите вашу роль в сделке:", kb(rows), IMG_DEAL)


async def screen_product(uid: int):
    rows = [[b(label, f"prod:{key}", GREEN)] for key, label in PRODUCTS]
    rows.append([b("Отмена", "main", RED)])
    await show(uid, "Выберите тип товара для сделки:", kb(rows), IMG_DEAL)


async def screen_paycat(uid: int):
    product = user_product.get(uid, "")
    text = f"Создание сделки\n\n{product}\n\nВыберите валюту оплаты."
    rows = [
        [b("Валюты", "paycat:fiat", GREEN)],
        [b("Криптовалюты и звёзды", "paycat:crypto", GREEN)],
        [b("Мои Реквизиты", "reqs", GREEN)],
        [b("Вернуться в меню", "main", RED)],
    ]
    await show(uid, text, kb(rows), IMG_DEAL)


async def screen_currency(uid: int, kind: str):
    text = "Создание сделки\n\nВыберите валюту сделки"
    if kind == "fiat":
        rows = [[b(label, f"cur:{key}", GREEN)] for key, label in FIAT]
    else:
        rows = [[b("Звёзды Telegram", "cur:stars", GREEN)]]
        pairs = [("GRAM", "TON"), ("USDT", "BTC"), ("ETH", "SOL"), ("TRX", None)]
        for left, right in pairs:
            row = [b(left, f"cur:{left}", GREEN)]
            if right:
                row.append(b(right, f"cur:{right}", GREEN))
            rows.append(row)
    rows.append([b("Назад", "back:paycat", PURPLE)])
    await show(uid, text, kb(rows), IMG_DEAL)


async def screen_amount(uid: int, cur_key: str):
    text = f"Создание сделки\n\nВведите сумму ({cur_key.upper()}) в формате: 1000"
    await show(uid, text, kb([[b("Назад", "back:currency", PURPLE)]]), IMG_DEAL)


async def screen_link_input(uid: int):
    text = ("NFT-Подарок / Подарок:\n\n"
            "Введите ссылку(-и) на подарок(-и) в одном из форматов:\n\n"
            "https://... или t.me/...\n\n"
            "Пример:\n"
            "t.me/nft/PlushPepe-1\n\n"
            "Если у вас несколько подарков, указывайте каждую ссылку с новой строки.")
    await show(uid, text, kb([[b("Вернуться в меню", "main", RED)]]), IMG_DEAL)


async def screen_deal_created(uid: int, deal_id: str):
    deal = deals[deal_id]
    link = f"https://t.me/{BOT_USERNAME}?start={deal_id}"
    text = (f"Сделка успешно создана!\n\n"
            f"Сделка: #{deal['num']}\n"
            f"Сумма: {deal['amount']} {deal['cur'].upper()}\n"
            f"Валюта: {deal['cur'].upper()}\n"
            f"Товар: {deal['product']}\n"
            f"Описание: {deal['desc']}\n\n"
            f"Ссылка для продавца:\n{link}\n\n"
            "Скопируйте ссылку и отправьте продавцу.")
    rows = [
        [b("Поделиться ссылкой", url=f"https://t.me/share/url?url={link}", style=GREEN)],
        [b("Отменить сделку", f"deal_cancel:{deal_id}", RED)],
        [b("Вернуться в меню", "main", GREEN)],
    ]
    await show(uid, text, kb(rows), IMG_DEAL)


async def screen_deal_view(uid: int, deal_id: str, notice: str | None = None):
    deal = deals.get(deal_id)
    if not deal:
        await show(uid, "Сделка не найдена.", kb([[b("Вернуться в меню", "main", RED)]]))
        return

    if uid == deal.get("buyer_id"):
        role = "покупатель"
    elif uid == deal.get("seller_id"):
        role = "продавец"
    else:
        role = "наблюдатель"

    status = deal["status"]
    status_map = {
        "waiting": ("⏳", "Ожидается оплата"),
        "pending_mod": ("⏳", "Ожидает подтверждения"),
        "paid": ("🔑", "Оплата подтверждена; ожидается актив"),
        "asset_sent": ("", "Актив передан; ожидается подтверждение получения"),
        "cancelled": ("❌", "Отменена"),
        "dispute": ("⚠️", "Открыт спор"),
        "done": ("✅", "Завершена"),
    }
    icon, status_label = status_map.get(status, ("⏳", "Ожидается оплата"))
    buyer_name = deal.get("buyer_name", "покупателю")

    if status == "cancelled":
        todo = "Дождитесь, пока второй участник откроет ссылку на сделку."
    elif status == "waiting":
        if role == "покупатель":
            if not deal.get("seller_id"):
                todo = "Отправьте ссылку продавцу и дождитесь, пока он перейдёт по ней."
            else:
                todo = ("Оплатите сделку с баланса. Средства удерживаются сервисом "
                        "и передаются продавцу после вашего подтверждения.")
        else:
            todo = "Дождитесь оплаты покупателем. До подтверждения оплаты не передавайте актив."
    elif status == "pending_mod":
        todo = "Ожидайте подтверждения оплаты модератором."
    elif status == "paid":
        if role == "продавец":
            todo = (f"Оплата подтверждена. Передайте актив только покупателю {buyer_name}, "
                    f"затем нажмите «Я передал актив».")
        else:
            todo = "Оплата подтверждена. Ожидайте передачи актива продавцом."
    elif status == "asset_sent":
        if role == "продавец":
            todo = "Вы передали актив. Ожидайте подтверждения получения покупателем."
        else:
            todo = "Продавец передал товар. Проверьте и подтвердите получение."
    elif status == "done":
        todo = "Сделка завершена."
    else:
        todo = deal.get("todo", "Дождитесь действий второго участника.")

    prefix = f"{notice}\n\n" if notice else ""

    text = (f"{prefix}"
            f"OTC-сделка #{deal['num']}\n\n"
            f"Предмет сделки: {deal['product']} ·\n"
            f"{deal['desc']}\n"
            f"Сумма: {deal['amount']} {deal['cur'].upper()}\n\n"
            f"Продавец: {deal['seller_name']}\n"
            f"Покупатель: {deal['buyer_name']}\n"
            f"Ваша роль: {role}\n\n"
            f"{(icon + ' ') if icon else ''}Статус: {status_label}\n\n"
            f"Что делать сейчас:\n{todo}")

    rows = []
    if status == "waiting" and role == "покупатель" and deal.get("seller_id"):
        rows.append([b("Оплатить", f"deal_pay:{deal_id}", GREEN)])
        rows.append([b("Отменить до оплаты", f"deal_cancel:{deal_id}", RED)])
    elif status == "paid" and role == "продавец":
        buyer_username = deal.get("buyer_username")
        if buyer_username:
            buyer_url = f"https://t.me/{buyer_username.lstrip('@')}"
            rows.append([b("Передать актив", url=buyer_url, style=GREEN)])
        else:
            rows.append([b("Передать актив", f"deal_give:{deal_id}", GREEN)])
        rows.append([b("Я передал актив", f"deal_sent:{deal_id}", GREEN)])
    elif status == "asset_sent" and role == "покупатель":
        rows.append([b("Подтвердить получение", f"deal_received:{deal_id}", GREEN)])
        rows.append([b("Открыть спор", f"deal_dispute:{deal_id}", RED)])

    rows.append([b("Обновить", f"deal_refresh:{deal_id}", PURPLE)])
    rows.append([b("Вернуться в меню", "main", RED)])

    await show(uid, text, kb(rows), IMG_DEAL)


async def screen_panel(uid: int, user):
    uname = f"@{user.username}" if user.username else "—"
    bal = balances.get(uid, {})
    bal_str = " · ".join(f"{v:g} {k}" for k, v in bal.items()) if bal else "0"
    text = (f"Панель модератора OTC\n"
            f"{uname} · {uid}\n"
            f"Модератор OTC\n\n"
            "Оплата сделок\n"
            "Подтвердите оплату после проверки поступления или оплатите со своего баланса.\n\n"
            "Ваши показатели\n"
            f"Рабочий баланс: {bal_str}\n"
            f"OTC-баланс: 0 TON\n"
            f"Завершено сделок: 0\n\n"
            "Выберите действие ниже · /grom_hamam")
    rows = [
        [b("Подтвердить оплату", "mod_confirm", PURPLE)],
        [b("Оплатить со своего баланса", "mod_pay", PURPLE)],
        [b("Добавить баланс", "mod_balance", PURPLE)],
        [b("Сделки пользователю", "mod_user_deals", PURPLE), b("Мои сделки", "mod_my_deals", PURPLE)],
        [b("Обращения", "mod_tickets", PURPLE), b("Поддержка", url=SUPPORT_URL, style=PURPLE)],
        [b("Панель в мини-приложении", "mod_miniapp", PURPLE)],
        [b("Вернуться в меню", "main", RED)],
    ]
    await show(uid, text, kb(rows))


async def screen_mod_confirm(uid: int, user):
    waiting = [d for d in deals.values() if d["status"] in ("waiting", "pending_mod")]
    if waiting:
        items = "\n".join(f"#{d['num']} · {d['amount']} {d['cur'].upper()} · {d['product']}"
                          for d in waiting)
        text = (f"Подтверждение оплаты\n\n"
                f"Выберите свою сделку или отправьте её номер, например #40398.\n\n"
                f"TON — создаётся escrow без блокчейн-проверки.\n"
                f"RUB, STARS, USDT и др. — фиксируется оплата, внутренний TON-баланс не меняется.\n\n"
                f"Ожидающие оплаты:\n{items}")
    else:
        text = ("Подтверждение оплаты\n\n"
                "Выберите свою сделку или отправьте её номер, например #40398.\n\n"
                "TON — создаётся escrow без блокчейн-проверки.\n"
                "RUB, STARS, USDT и др. — фиксируется оплата, внутренний TON-баланс не меняется.\n\n"
                "Сейчас у вас нет сделок, ожидающих оплату.")
    rows = [
        [b("Обновить список", "mod_confirm", PURPLE)],
        [b("Назад в панель", "panel", RED)],
    ]
    await show(uid, text, kb(rows))


class ReqInput(StatesGroup):
    waiting = State()


class DealCreate(StatesGroup):
    amount = State()
    desc = State()


class ModConfirm(StatesGroup):
    number = State()


class ModBalance(StatesGroup):
    amount = State()


dp = Dispatcher(storage=MemoryStorage())


@dp.message(CommandStart())
async def cmd_start(m: Message, state: FSMContext, command: CommandObject):
    await state.clear()

    if command.args and command.args.startswith("deal_"):
        deal_id = command.args
        deal = deals.get(deal_id)
        if not deal:
            await screen_deal_view(m.from_user.id, deal_id)
            return

        uid = m.from_user.id
        uname = f"@{m.from_user.username}" if m.from_user.username else m.from_user.full_name
        raw_uname = f"@{m.from_user.username}" if m.from_user.username else None

        if uid == deal.get("buyer_id") or uid == deal.get("seller_id"):
            await screen_deal_view(uid, deal_id)
            return

        deal["seller_id"] = uid
        deal["seller_name"] = uname
        deal["seller_username"] = raw_uname

        buyer_id = deal.get("buyer_id")
        if buyer_id:
            try:
                await screen_deal_view(
                    buyer_id, deal_id,
                    notice=f"К сделке #{deal['num']} присоединился второй участник. Проверьте данные сделки."
                )
            except Exception:
                pass

        await screen_deal_view(uid, deal_id)
        return

    await screen_main(m.from_user.id)


@dp.message(Command("admin_add"))
async def cmd_admin_add(m: Message, state: FSMContext):
    await state.clear()
    await safe_del(m.chat.id, m.message_id)
    moderators.add(m.from_user.id)
    await screen_panel(m.from_user.id, m.from_user)


@dp.callback_query(F.data == "panel")
async def h_panel(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_panel(c.from_user.id, c.from_user)
    await c.answer()


@dp.callback_query(F.data == "mod_confirm")
async def h_mod_confirm(c: CallbackQuery, state: FSMContext):
    await state.set_state(ModConfirm.number)
    await screen_mod_confirm(c.from_user.id, c.from_user)
    await c.answer()


@dp.message(ModConfirm.number)
async def h_mod_number(m: Message, state: FSMContext):
    txt = (m.text or "").strip().replace("#", "")
    await safe_del(m.chat.id, m.message_id)
    if not txt.isdigit():
        await m.answer("Введите номер сделки, например: 232 или #232")
        return
    num = int(txt)
    deal_id = deals_by_num.get(num)
    if not deal_id or deal_id not in deals:
        await m.answer(f"Сделка #{num} не найдена.")
        return
    deal = deals[deal_id]
    if deal["status"] not in ("waiting", "pending_mod"):
        await m.answer(f"Сделка #{num} уже не ожидает оплату (статус: {deal['status_label']}).")
        return
    deal["status"] = "paid"
    deal["status_label"] = "Оплата подтверждена; ожидается актив"
    deal["todo"] = "Оплата подтверждена модератором."
    await state.clear()
    await m.answer(f"Оплата по сделке #{num} подтверждена.")
    buyer = deal.get("buyer_id")
    seller = deal.get("seller_id")
    if buyer:
        try:
            await screen_deal_view(buyer, deal_id)
        except Exception:
            pass
    if seller:
        try:
            await screen_deal_view(
                seller, deal_id,
                notice=f"Оплата покупателя {deal['buyer_name']} подтверждена"
            )
        except Exception:
            pass


@dp.callback_query(F.data.startswith("deal_pay:"))
async def h_deal_pay(c: CallbackQuery):
    deal_id = c.data.split(":")[1]
    deal = deals.get(deal_id)
    if not deal:
        await c.answer("Сделка не найдена", show_alert=True)
        return
    if deal.get("buyer_id") != c.from_user.id:
        await c.answer("Оплатить может только покупатель", show_alert=True)
        return
    if deal["status"] != "waiting":
        await c.answer("Сделка уже не ожидает оплаты", show_alert=True)
        return
    deal["status"] = "paid"
    deal["status_label"] = "Оплата подтверждена; ожидается актив"
    deal["todo"] = "Оплата подтверждена покупателем."
    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Оплата подтверждена")
    seller = deal.get("seller_id")
    if seller:
        try:
            await screen_deal_view(
                seller, deal_id,
                notice=f"Оплата покупателя {deal['buyer_name']} подтверждена"
            )
        except Exception:
            pass


@dp.callback_query(F.data.startswith("deal_give:"))
async def h_deal_give(c: CallbackQuery):
    await c.answer("У покупателя не указан @username — передайте актив по договорённости в чате", show_alert=True)


@dp.callback_query(F.data.startswith("deal_sent:"))
async def h_deal_sent(c: CallbackQuery):
    deal_id = c.data.split(":")[1]
    deal = deals.get(deal_id)
    if not deal:
        await c.answer("Сделка не найдена", show_alert=True)
        return
    if deal.get("seller_id") != c.from_user.id:
        await c.answer("Только продавец может подтвердить передачу", show_alert=True)
        return
    if deal["status"] != "paid":
        await c.answer("Сейчас нельзя подтвердить передачу", show_alert=True)
        return

    deal["status"] = "asset_sent"
    deal["status_label"] = "Актив передан; ожидается подтверждение получения"
    deal["todo"] = "Вы передали актив. Ожидайте подтверждения получения покупателем."

    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Отмечено: актив передан")

    buyer_id = deal.get("buyer_id")
    if buyer_id:
        try:
            buyer_rows = [
                [b("Подтвердить получение", f"deal_received:{deal_id}", GREEN)],
                [b("Открыть спор", f"deal_dispute:{deal_id}", RED)],
                [b("Обновить", f"deal_refresh:{deal_id}", PURPLE)],
                [b("Вернуться в меню", "main", RED)],
            ]
            await show(
                buyer_id,
                f"Продавец передал товар по сделке #{deal['num']}. "
                f"Проверьте и подтвердите получение.",
                kb(buyer_rows)
            )
        except Exception:
            pass


@dp.callback_query(F.data.startswith("deal_received:"))
async def h_deal_received(c: CallbackQuery):
    deal_id = c.data.split(":")[1]
    deal = deals.get(deal_id)
    if not deal:
        await c.answer("Сделка не найдена", show_alert=True)
        return
    if deal.get("buyer_id") != c.from_user.id:
        await c.answer("Только покупатель может подтвердить получение", show_alert=True)
        return
    if deal["status"] != "asset_sent":
        await c.answer("Сейчас нельзя подтвердить получение", show_alert=True)
        return

    deal["status"] = "done"
    deal["status_label"] = "Завершена"
    deal["todo"] = "Сделка завершена."

    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Получение подтверждено")

    seller_id = deal.get("seller_id")
    if seller_id:
        try:
            await bot.send_message(
                seller_id,
                f"Покупатель подтвердил сделку #{deal['num']}. "
                f"На баланс зачислено {deal['amount']} {deal['cur'].upper()}."
            )
        except Exception:
            pass


@dp.callback_query(F.data.startswith("deal_dispute:"))
async def h_deal_dispute(c: CallbackQuery):
    deal_id = c.data.split(":")[1]
    deal = deals.get(deal_id)
    if not deal:
        await c.answer("Сделка не найдена", show_alert=True)
        return
    await c.answer(
        f"Спор по сделке #{deal['num']} открыт. Поддержка: @giftotcmarket",
        show_alert=True
    )


@dp.callback_query(F.data == "mod_pay")
async def h_mod_pay(c: CallbackQuery):
    await c.answer("Оплата со своего баланса (демо)", show_alert=True)


@dp.callback_query(F.data == "mod_balance")
async def h_mod_balance(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_mod_balance_currencies(c.from_user.id)
    await c.answer()


async def screen_mod_balance_currencies(uid: int, notice: str | None = None):
    items = list(FIAT) + list(CRYPTO)
    rows = []
    for i in range(0, len(items), 2):
        row = [b(items[i][1], f"modbal:{items[i][0]}", PURPLE)]
        if i + 1 < len(items):
            row.append(b(items[i + 1][1], f"modbal:{items[i + 1][0]}", PURPLE))
        rows.append(row)
    rows.append([b("Назад в панель", "panel", RED)])
    prefix = f"{notice}\n\n" if notice else ""
    await show(uid, f"{prefix}Добавить баланс\n\nВыберите валюту для пополнения:",
               kb(rows))


@dp.callback_query(F.data.startswith("modbal:"))
async def h_modbal_cur(c: CallbackQuery, state: FSMContext):
    cur = c.data.split(":")[1]
    await state.set_state(ModBalance.amount)
    await state.update_data(cur=cur, amount=None)
    text = (f"Добавить баланс\n\n"
            f"Валюта: {NAMES.get(cur, cur)}\n\n"
            "Введите сумму пополнения в формате: 1000 или 1000.50")
    rows = [[b("Назад к валютам", "mod_balance", PURPLE)],
            [b("Назад в панель", "panel", RED)]]
    await show(c.from_user.id, text, kb(rows))
    await c.answer()


@dp.message(ModBalance.amount)
async def h_modbal_amount(m: Message, state: FSMContext):
    txt = (m.text or "").strip().replace(",", ".")
    try:
        amount = float(txt)
    except ValueError:
        await m.answer("Введите число, например: 1000 или 1000.50")
        return
    if amount <= 0:
        await m.answer("Сумма должна быть больше нуля.")
        return
    await state.update_data(amount=amount)
    await safe_del(m.chat.id, m.message_id)
    data = await state.get_data()
    cur = data.get("cur", "")
    text = (f"Добавить баланс\n\n"
            f"Валюта: {NAMES.get(cur, cur)}\n"
            f"Сумма: {amount:g}\n\n"
            "Проверьте данные и нажмите «Пополнить».")
    rows = [[b("Пополнить", "modbal_do", GREEN)],
            [b("Назад к валютам", "mod_balance", PURPLE)],
            [b("Назад в панель", "panel", RED)]]
    await show(m.from_user.id, text, kb(rows))


@dp.callback_query(F.data == "modbal_do")
async def h_modbal_do(c: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cur = data.get("cur")
    amount = data.get("amount")
    if not cur or amount is None:
        await c.answer("Сначала выберите валюту и введите сумму", show_alert=True)
        return
    uid = c.from_user.id
    user_bal = balances.setdefault(uid, {})
    user_bal[cur] = user_bal.get(cur, 0) + amount
    await state.clear()
    await c.answer(f"Баланс пополнен: +{amount:g} {cur}")
    lines = "\n".join(f"• {k}: {v:g}" for k, v in user_bal.items())
    text = f"ВАШ БАЛАНС\n\nДоступные средства\n{lines}"
    rows = [[b("Добавить ещё", "mod_balance", GREEN)],
            [b("Назад в панель", "panel", RED)]]
    await show(uid, text, kb(rows))


@dp.callback_query(F.data == "mod_user_deals")
async def h_mod_user_deals(c: CallbackQuery):
    await c.answer("Сделки пользователю (демо)", show_alert=True)


@dp.callback_query(F.data == "mod_my_deals")
async def h_mod_my_deals(c: CallbackQuery):
    await c.answer("Мои сделки (демо)", show_alert=True)


@dp.callback_query(F.data == "mod_tickets")
async def h_mod_tickets(c: CallbackQuery):
    await c.answer("Обращения (демо)", show_alert=True)


@dp.callback_query(F.data == "mod_miniapp")
async def h_mod_miniapp(c: CallbackQuery):
    await c.answer("Мини-приложение (демо)", show_alert=True)


@dp.callback_query(F.data == "main")
async def h_main(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_main(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data == "deal")
async def h_deal(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_role(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data.startswith("role:"))
async def h_role(c: CallbackQuery, state: FSMContext):
    await state.update_data(role="buyer")
    await screen_product(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data.startswith("prod:"))
async def h_prod(c: CallbackQuery, state: FSMContext):
    key = c.data.split(":")[1]
    await state.update_data(product=dict(PRODUCTS)[key], product_key=key)
    user_product[c.from_user.id] = dict(PRODUCTS)[key]
    await screen_paycat(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data.startswith("paycat:"))
async def h_paycat(c: CallbackQuery):
    await screen_currency(c.from_user.id, c.data.split(":")[1])
    await c.answer()


@dp.callback_query(F.data == "back:paycat")
async def h_back_paycat(c: CallbackQuery):
    await screen_paycat(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data.startswith("cur:"))
async def h_cur(c: CallbackQuery, state: FSMContext):
    cur_key = c.data.split(":")[1]
    await state.update_data(cur=cur_key)
    await state.set_state(DealCreate.amount)
    await screen_amount(c.from_user.id, cur_key)
    await c.answer()


@dp.callback_query(F.data == "back:currency")
async def h_back_cur(c: CallbackQuery, state: FSMContext):
    await state.set_state(None)
    await screen_paycat(c.from_user.id)
    await c.answer()


@dp.message(DealCreate.amount)
async def h_amount(m: Message, state: FSMContext):
    txt = (m.text or "").strip()
    if not txt.isdigit():
        await m.answer("Введите число, например: 1000")
        return
    await state.update_data(amount=txt)
    data = await state.get_data()
    await safe_del(m.chat.id, m.message_id)
    if data.get("product_key") == "gift":
        await state.set_state(DealCreate.desc)
        await screen_link_input(m.from_user.id)
    else:
        await finalize_deal(m, state)


@dp.message(DealCreate.desc)
async def h_desc(m: Message, state: FSMContext):
    value = (m.text or "").strip()
    await safe_del(m.chat.id, m.message_id)
    await state.update_data(desc=value)
    await finalize_deal(m, state)


async def finalize_deal(m: Message, state: FSMContext):
    data = await state.get_data()
    deal_id = f"deal_{secrets.token_urlsafe(8)}"
    user = m.from_user
    uname = f"@{user.username}" if user.username else user.full_name
    raw_uname = f"@{user.username}" if user.username else None
    num = gen_deal_num()
    deal = {
        "num": num,
        "amount": data.get("amount", "0"),
        "cur": data.get("cur", "RUB"),
        "product": data.get("product", "Другое"),
        "desc": data.get("desc", "—"),
        "seller_id": None,
        "seller_name": "ожидается",
        "seller_username": None,
        "buyer_id": user.id,
        "buyer_name": uname,
        "buyer_username": raw_uname,
        "status": "waiting",
        "status_label": "Ожидается оплата",
        "todo": "Отправьте ссылку продавцу.",
    }
    deals[deal_id] = deal
    deals_by_num[num] = deal_id
    await state.clear()
    await screen_deal_created(m.from_user.id, deal_id)


@dp.callback_query(F.data.startswith("deal_refresh:"))
async def h_refresh(c: CallbackQuery):
    deal_id = c.data.split(":")[1]
    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Обновлено")


@dp.callback_query(F.data.startswith("deal_cancel:"))
async def h_cancel(c: CallbackQuery):
    deal_id = c.data.split(":")[1]
    deal = deals.get(deal_id)
    if deal:
        deal["status"] = "cancelled"
        deal["status_label"] = "Отменена"
        deal["todo"] = "Дождитесь, пока второй участник откроет ссылку на сделку."
    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Сделка отменена")
    if deal:
        other = deal.get("seller_id") if c.from_user.id == deal.get("buyer_id") else deal.get("buyer_id")
        if other:
            try:
                await screen_deal_view(other, deal_id)
            except Exception:
                pass


@dp.callback_query(F.data == "balance")
async def h_balance(c: CallbackQuery, state: FSMContext):
    await state.clear()
    uid = c.from_user.id
    saved = reqs.get(uid, {})
    fiat_n = sum(1 for k in saved if k in FIAT_KEYS)
    crypto_n = sum(1 for k in saved if k in CRYPTO_KEYS)
    saved_bal = balances.get(uid, {})
    if saved_bal:
        bal_lines = "\n".join(f"• {k}: {v:g}" for k, v in saved_bal.items())
    else:
        bal_lines = "• пусто"
    text = ("ВАШ БАЛАНС\n\n"
            f"Пользователь: @{c.from_user.username or 'no_username'}\n\n"
            "Доступные средства\n"
            f"{bal_lines}\n\n"
            "Мои реквизиты\n"
            f"• Валюты: {fiat_n}\n"
            f"• Криптовалюты и звёзды: {crypto_n}\n\n"
            "Информация\n"
            "Комиссия сервиса: 0%\n"
            "Успешные сделки: 0")
    rows = [
        [b("Вывести средства", "withdraw", GREEN)],
        [b("История операций", "history", PURPLE)],
        [b("Вернуться в меню", "main", RED)],
    ]
    await show(uid, text, kb(rows), IMG_BAL)
    await c.answer()


@dp.callback_query(F.data == "withdraw")
async def h_withdraw(c: CallbackQuery):
    text = ("Вывод средств\n\n"
            "Выберите баланс для вывода.\n\n"
            "Выберите способ управления выводом. Сумма взята из вашего текущего баланса.")
    rows = [
        [b("Реквизиты", "reqs", PURPLE)],
        [b("Баланс сделок · Поддержка", url=SUPPORT_URL, style=GREEN)],
        [b("Мой баланс", "balance", RED)],
    ]
    await show(c.from_user.id, text, kb(rows), IMG_BAL)
    await c.answer()


@dp.callback_query(F.data == "history")
async def h_history(c: CallbackQuery):
    await show(c.from_user.id, "История операций\n\n• пока пусто",
               kb([[b("Вернуться в меню", "main", PURPLE)]]))
    await c.answer()


@dp.callback_query(F.data == "deals")
async def h_deals(c: CallbackQuery):
    await show(c.from_user.id, "Сделок пока нет.",
               kb([[b("Вернуться в меню", "main", PURPLE)]]))
    await c.answer()


@dp.callback_query(F.data == "lang")
async def h_lang(c: CallbackQuery):
    rows = [
        [b("Русский", "lang:ru", GREEN)],
        [b("English", "lang:en", GREEN)],
        [b("中文", "lang:zh", GREEN)],
        [b("한국어", "lang:ko", GREEN)],
    ]
    await show(c.from_user.id, "Выберите язык интерфейса", kb(rows), IMG_LANG)
    await c.answer()


@dp.callback_query(F.data.startswith("lang:"))
async def h_lang_set(c: CallbackQuery):
    lang[c.from_user.id] = c.data.split(":")[1]
    await screen_main(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data == "reqs")
async def h_reqs(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_reqs(c.from_user.id, "fiat")
    await c.answer()


@dp.callback_query(F.data.startswith("reqtab:"))
async def h_reqtab(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_reqs(c.from_user.id, c.data.split(":")[1])
    await c.answer()


@dp.callback_query(F.data.startswith("reqadd:"))
async def h_reqadd(c: CallbackQuery, state: FSMContext):
    _, key, tab = c.data.split(":")
    await state.set_state(ReqInput.waiting)
    await state.update_data(key=key, tab=tab)
    await screen_req_input(c.from_user.id, key, tab)
    await c.answer()


@dp.callback_query(F.data.startswith("reqdel:"))
async def h_reqdel(c: CallbackQuery):
    _, key, tab = c.data.split(":")
    reqs.get(c.from_user.id, {}).pop(key, None)
    await screen_reqs(c.from_user.id, tab)
    await c.answer()


@dp.callback_query(F.data == "noop")
async def h_noop(c: CallbackQuery):
    await c.answer()


@dp.message(ReqInput.waiting)
async def h_req_text(m: Message, state: FSMContext):
    uid = m.from_user.id
    data = await state.get_data()
    key, tab = data.get("key", "RUB"), data.get("tab", "fiat")
    value = (m.text or "").strip()
    await safe_del(uid, m.message_id)
    if len(value) < 4:
        await m.answer("Не удалось распознать реквизиты. Проверьте формат и отправьте ещё раз.")
        return
    reqs.setdefault(uid, {})[key] = value
    await state.clear()
    await screen_reqs(uid, tab, saved_name=NAMES.get(key, key))


async def screen_reqs(uid: int, tab: str = "fiat", saved_name: str | None = None):
    saved = reqs.get(uid, {})
    parts = []
    if saved_name:
        parts.append(f"Реквизиты {saved_name} сохранены.\n")
    parts.append("Мои реквизиты\n")
    parts.append("Выберите способ и отправьте реквизиты.")
    if saved:
        for k, v in saved.items():
            parts.append(f"• {NAMES.get(k, k)}: сохранено · •••• {v[-4:]}")
    else:
        parts.append("• пока ничего не сохранено")
    text = "\n\n".join(parts)
    rows = [[b("Валюты", "reqtab:fiat", PURPLE),
             b("Криптовалюты и звёзды", "reqtab:crypto", PURPLE)]]
    items = FIAT if tab == "fiat" else CRYPTO
    for key, label in items:
        if key in saved:
            rows.append([b(label, "noop", GREEN), b("Удалить", f"reqdel:{key}:{tab}", RED)])
        else:
            rows.append([b(label, f"reqadd:{key}:{tab}", GREEN)])
    rows.append([b("Назад", "main", PURPLE)])
    await show(uid, text, kb(rows), IMG_REQ)


async def screen_req_input(uid: int, key: str, tab: str):
    if key == "stars":
        text = ("Звёзды Telegram\n\n"
                "Отправьте ваш @username в Telegram — на него будут отправляться звёзды.")
    elif key in CRYPTO_KEYS:
        text = (f"Реквизиты · {key}\n\n"
                "Отправьте адрес кошелька для получения выплат.")
    else:
        text = (f"Реквизиты · {key}\n\n"
                "Отправьте реквизиты для получения выплат: номер карты, телефон (СБП) или счёт.\n\n"
                "Никогда не отправляйте CVV, срок действия карты или пароли.")
    await show(uid, text, kb([[b("Назад", f"reqtab:{tab}", PURPLE)]]), IMG_REQ)


async def main():
    global bot
    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())