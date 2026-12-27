import asyncio
import os
import secrets
import random
import time
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (Message, CallbackQuery, InlineKeyboardMarkup,
                           InlineKeyboardButton, FSInputFile, InputMediaPhoto)
from aiogram.filters import CommandStart, CommandObject, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler("bot.log", encoding="utf-8"), logging.StreamHandler()]
)
log = logging.getLogger(__name__)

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
DEAL_TTL_MIN = 15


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
user_product_key: dict[int, str] = {}
user_product_label: dict[int, str] = {}
balances: dict[int, dict[str, float]] = {}
history_ops: dict[int, list[str]] = {}
lang: dict[int, str] = {}
deals: dict[str, dict] = {}
deals_by_num: dict[int, str] = {}
used_nums: set[int] = set()
moderators: set[int] = set()
deal_msg: dict[int, int] = {}
last_msg_id: dict[int, int] = {}

DEAL_NUM_MIN = 232
DEAL_NUM_MAX = 15000
bot: Bot = None

TEXTS = {
    "ru": {
        "welcome": "Добро пожаловать",
        "choose_section": "Выберите нужный раздел ниже:",
        "deal": "Создать сделку", "balance": "Мой баланс", "my_deals": "Мои сделки",
        "reqs": "Реквизиты", "channel": "Канал", "lang": "Изменить язык",
        "support": "Поддержка", "back_menu": "Вернуться в меню",
        "choose_lang": "Выберите язык интерфейса",
        "not_enough": "Недостаточно средств на балансе",
        "need": "Нужно",
        "deal_not_found": "Сделка не найдена.",
        "no_access": "У вас нет доступа к этой сделке.",
        "no_deals": "Сделок пока нет.",
        "my_deals_title": "Мои сделки",
        "history_title": "История операций",
        "history_empty": "• пока пусто",
        "balance_title": "ВАШ БАЛАНС",
        "user": "Пользователь",
        "available": "Доступные средства",
        "empty": "• пусто",
        "my_reqs": "Мои реквизиты",
        "currencies": "Валюты",
        "crypto_stars": "Криптовалюты и звёзды",
        "info": "Информация",
        "commission": "Комиссия сервиса: 0%",
        "success_deals": "Успешные сделки",
        "withdraw": "Вывести средства",
        "history": "История операций",
        "back": "Назад",
        "help": "Справка",
        "help_text": (
            "Справка по боту\n\n"
            "/start — главное меню\n"
            "/help — эта справка\n\n"
            "Сделка: создайте сделку, отправьте ссылку второму участнику, "
            "оплатите с баланса, продавец передаёт актив, покупатель подтверждает получение."
        ),
    },
    "en": {
        "welcome": "Welcome",
        "choose_section": "Choose section below:",
        "deal": "Create deal", "balance": "My balance", "my_deals": "My deals",
        "reqs": "Requisites", "channel": "Channel", "lang": "Change language",
        "support": "Support", "back_menu": "Back to menu",
        "choose_lang": "Choose interface language",
        "not_enough": "Insufficient balance",
        "need": "Needed",
        "deal_not_found": "Deal not found.",
        "no_access": "You have no access to this deal.",
        "no_deals": "No deals yet.",
        "my_deals_title": "My deals",
        "history_title": "Operations history",
        "history_empty": "• empty",
        "balance_title": "YOUR BALANCE",
        "user": "User",
        "available": "Available funds",
        "empty": "• empty",
        "my_reqs": "My requisites",
        "currencies": "Currencies",
        "crypto_stars": "Crypto and stars",
        "info": "Info",
        "commission": "Service fee: 0%",
        "success_deals": "Successful deals",
        "withdraw": "Withdraw",
        "history": "Operations history",
        "back": "Back",
        "help": "Help",
        "help_text": (
            "Bot help\n\n"
            "/start — main menu\n"
            "/help — this help\n\n"
            "Deal flow: create a deal, send the link to the second party, "
            "pay from your balance, seller sends the asset, buyer confirms receipt."
        ),
    },
    "zh": {
        "welcome": "欢迎",
        "choose_section": "选择下方栏目：",
        "deal": "创建交易", "balance": "我的余额", "my_deals": "我的交易",
        "reqs": "收款信息", "channel": "频道", "lang": "更改语言",
        "support": "支持", "back_menu": "返回菜单",
        "choose_lang": "选择界面语言",
        "not_enough": "余额不足",
        "need": "需要",
        "deal_not_found": "未找到交易。",
        "no_access": "您无权访问此交易。",
        "no_deals": "暂无交易。",
        "my_deals_title": "我的交易",
        "history_title": "操作记录",
        "history_empty": "• 暂无",
        "balance_title": "您的余额",
        "user": "用户",
        "available": "可用资金",
        "empty": "• 暂无",
        "my_reqs": "我的收款信息",
        "currencies": "货币",
        "crypto_stars": "加密货币与星星",
        "info": "信息",
        "commission": "服务费：0%",
        "success_deals": "成功交易",
        "withdraw": "提现",
        "history": "操作记录",
        "back": "返回",
        "help": "帮助",
        "help_text": (
            "帮助\n\n"
            "/start — 主菜单\n"
            "/help — 本帮助\n\n"
            "交易流程：创建交易，发送链接给对方，从余额支付，卖家发送资产，买家确认收到。"
        ),
    },
    "ko": {
        "welcome": "환영합니다",
        "choose_section": "아래 섹션을 선택하세요:",
        "deal": "거래 생성", "balance": "내 잔액", "my_deals": "내 거래",
        "reqs": "결제 정보", "channel": "채널", "lang": "언어 변경",
        "support": "지원", "back_menu": "메뉴로 돌아가기",
        "choose_lang": "인터페이스 언어 선택",
        "not_enough": "잔액 부족",
        "need": "필요",
        "deal_not_found": "거래를 찾을 수 없습니다.",
        "no_access": "이 거래에 액세스할 수 없습니다.",
        "no_deals": "거래가 없습니다.",
        "my_deals_title": "내 거래",
        "history_title": "작업 기록",
        "history_empty": "• 없음",
        "balance_title": "내 잔액",
        "user": "사용자",
        "available": "사용 가능한 자금",
        "empty": "• 없음",
        "my_reqs": "내 결제 정보",
        "currencies": "통화",
        "crypto_stars": "암호화폐 및 스타",
        "info": "정보",
        "commission": "서비스 수수료: 0%",
        "success_deals": "성공한 거래",
        "withdraw": "출금",
        "history": "작업 기록",
        "back": "뒤로",
        "help": "도움말",
        "help_text": (
            "도움말\n\n"
            "/start — главное меню\n"
            "/help — эта справка\n\n"
            "거래 흐름: 거래 생성, 상대방에게 링크 전송, 잔액에서 결제, 판매자가 자산 전송, 구매자가 수령 확인."
        ),
    },
}


def T(uid: int, key: str) -> str:
    l = lang.get(uid, "ru")
    return TEXTS.get(l, TEXTS["ru"]).get(key, TEXTS["ru"].get(key, key))


def gen_deal_num() -> int:
    while True:
        n = random.randint(DEAL_NUM_MIN, DEAL_NUM_MAX)
        if n not in used_nums:
            used_nums.add(n)
            return n


async def show(uid: int, caption: str, markup: InlineKeyboardMarkup, image: str | None = None):
    try:
        if image and os.path.exists(image):
            sent = await bot.send_photo(uid, FSInputFile(image), caption=caption,
                                        reply_markup=markup, parse_mode="HTML")
        else:
            sent = await bot.send_message(uid, caption, reply_markup=markup, parse_mode="HTML")
        if sent:
            last_msg_id[uid] = sent.message_id
    except TelegramBadRequest as e:
        log.warning("send failed uid=%s: %s", uid, e)
    except Exception as e:
        log.exception("send failed uid=%s: %s", uid, e)


async def edit_msg_by_id(uid: int, msg_id: int, caption: str,
                         markup: InlineKeyboardMarkup, image: str | None = None) -> bool:
    has_image = bool(image and os.path.exists(image))
    try:
        if has_image:
            await bot.edit_message_media(
                chat_id=uid, message_id=msg_id,
                media=InputMediaPhoto(media=FSInputFile(image), caption=caption, parse_mode="HTML"),
                reply_markup=markup
            )
        else:
            await bot.edit_message_text(
                chat_id=uid, message_id=msg_id, text=caption,
                reply_markup=markup, parse_mode="HTML"
            )
        return True
    except TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            return True
        log.warning("edit failed uid=%s msg=%s: %s", uid, msg_id, e)
        return False
    except Exception as e:
        log.warning("edit failed uid=%s msg=%s: %s", uid, msg_id, e)
        return False


async def edit_or_send_by_id(uid: int, caption: str, markup: InlineKeyboardMarkup,
                             image: str | None = None):
    msg_id = deal_msg.get(uid)
    if msg_id:
        if await edit_msg_by_id(uid, msg_id, caption, markup, image):
            return
    sent = None
    try:
        if image and os.path.exists(image):
            sent = await bot.send_photo(uid, FSInputFile(image), caption=caption,
                                        reply_markup=markup, parse_mode="HTML")
        else:
            sent = await bot.send_message(uid, caption, reply_markup=markup, parse_mode="HTML")
    except Exception as e:
        log.exception("send failed uid=%s: %s", uid, e)
    if sent:
        deal_msg[uid] = sent.message_id
        last_msg_id[uid] = sent.message_id


async def edit_cur_or_send(uid: int, caption: str, markup: InlineKeyboardMarkup,
                           image: str | None = None):
    """Редактирует текущее активное сообщение (last_msg_id); если нельзя — отправляет новое."""
    msg_id = last_msg_id.get(uid)
    if msg_id:
        if await edit_msg_by_id(uid, msg_id, caption, markup, image):
            return
    await show(uid, caption, markup, image)


async def edit_or_send(message: Message, caption: str, markup: InlineKeyboardMarkup,
                       image: str | None = None):
    try:
        if image and os.path.exists(image):
            if message.photo:
                await message.edit_caption(caption=caption, reply_markup=markup, parse_mode="HTML")
            else:
                await message.edit_text(caption, reply_markup=markup, parse_mode="HTML")
        else:
            if message.photo:
                await message.edit_caption(caption=caption, reply_markup=markup, parse_mode="HTML")
            else:
                await message.edit_text(caption, reply_markup=markup, parse_mode="HTML")
        return
    except TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            return
        log.warning("edit failed: %s", e)
    except Exception as e:
        log.warning("edit failed: %s", e)
    await show(message.from_user.id, caption, markup, image)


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


def is_mod(uid: int) -> bool:
    return uid in moderators


async def notify_mods(text: str, markup: InlineKeyboardMarkup | None = None):
    for mid in list(moderators):
        try:
            await bot.send_message(mid, text, reply_markup=markup, parse_mode="HTML")
        except Exception:
            pass


def deal_progress(deal: dict) -> str:
    st = deal["status"]
    order = ["created", "waiting", "pending_mod", "paid", "asset_sent", "done"]
    labels = {
        "created": "Создана", "waiting": "Ожидает оплаты",
        "pending_mod": "Заявка на оплату", "paid": "Оплачена",
        "asset_sent": "Актив передан", "done": "Завершена",
    }
    idx = order.index(st) if st in order else 1
    parts = []
    for i, k in enumerate(order[1:], start=1):
        mark = "✓" if i <= idx else "•"
        parts.append(f"{mark} {labels[k]}")
    return "  ".join(parts)


def deal_ttl(deal: dict) -> str:
    exp = deal.get("expires_at")
    if not exp:
        return ""
    left = int(exp - time.time())
    if left <= 0:
        return "истекло"
    m, s = divmod(left, 60)
    return f"{m:02d}:{s:02d}"


def add_history_op(uid: int, line: str):
    history_ops.setdefault(uid, []).insert(0, line)
    history_ops[uid] = history_ops[uid][:50]


async def screen_lang_first(uid: int, message: Message | None = None):
    rows = [
        [b("Русский", "lang:ru", PURPLE)],
        [b("English", "lang:en", PURPLE)],
        [b("中文", "lang:zh", PURPLE)],
        [b("한국어", "lang:ko", PURPLE)],
    ]
    text = T(uid, "choose_lang")
    if message:
        await edit_or_send(message, text, kb(rows), IMG_LANG)
    else:
        await show(uid, text, kb(rows), IMG_LANG)


async def screen_main(uid: int, message: Message | None = None):
    text = (
        f"{T(uid, 'welcome')}\n\n"
        "<blockquote>RubUp | Market — Мы специализированный сервис "
        "по обеспечению безопасности внебиржевых сделок. "
        "Удобный и быстрый вывод средств.</blockquote>\n\n"
        "<blockquote>Комиссия сервиса: 0%\n"
        "Режим работы: 24/7\n"
        "Техническая поддержка: @giftotcmarket\n"
        f"Канал: {CHANNEL_URL}</blockquote>\n\n"
        f"{T(uid, 'choose_section')}"
    )
    rows = [
        [b(T(uid, "deal"), "deal", GREEN),        b(T(uid, "balance"), "balance", GREEN)],
        [b(T(uid, "my_deals"), "deals", GREEN),   b(T(uid, "reqs"), "reqs", GREEN)],
        [b(T(uid, "channel"), url=CHANNEL_URL, style=GREEN),  b(T(uid, "lang"), "lang", GREEN)],
        [b(T(uid, "support"), url=SUPPORT_URL, style=GREEN)],
    ]
    if message:
        await edit_or_send(message, text, kb(rows), IMG_MAIN)
    else:
        await show(uid, text, kb(rows), IMG_MAIN)


async def screen_role(uid: int, edit: bool = False):
    rows = [
        [b("Я Продавец", "role:seller", GREEN)],
        [b("Я Покупатель", "role:buyer", GREEN)],
        [b("Вернуться в меню", "main", RED)],
    ]
    if edit:
        await edit_or_send_by_id(uid, "Выберите вашу роль в сделке:", kb(rows), IMG_DEAL)
    else:
        await show(uid, "Выберите вашу роль в сделке:", kb(rows), IMG_DEAL)


async def screen_product(uid: int, edit: bool = False):
    rows = [[b(label, f"prod:{key}", GREEN)] for key, label in PRODUCTS]
    rows.append([b("Отмена", "main", RED)])
    if edit:
        await edit_or_send_by_id(uid, "Выберите тип товара для сделки:", kb(rows), IMG_DEAL)
    else:
        await show(uid, "Выберите тип товара для сделки:", kb(rows), IMG_DEAL)


async def screen_paycat(uid: int, edit: bool = False):
    key = user_product_key.get(uid, "other")
    label = user_product_label.get(uid, "Другое")
    if key == "other":
        text = f"Создание сделки\n\n{label}\n\nВыберите валюту оплаты."
    else:
        text = (f"Создание сделки\n\n{label}\n\n"
                "Выберите валюту, в которой хотите получить оплату.")
    rows = [
        [b("Валюты", "paycat:fiat", GREEN)],
        [b("Криптовалюты и звёзды", "paycat:crypto", GREEN)],
        [b("Мои Реквизиты", "reqs", GREEN)],
        [b("Вернуться в меню", "main", RED)],
    ]
    if edit:
        await edit_or_send_by_id(uid, text, kb(rows), IMG_DEAL)
    else:
        await show(uid, text, kb(rows), IMG_DEAL)


async def screen_currency(uid: int, kind: str, edit: bool = True):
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
    if edit:
        await edit_or_send_by_id(uid, text, kb(rows), IMG_DEAL)
    else:
        await show(uid, text, kb(rows), IMG_DEAL)


async def screen_amount(uid: int, cur_key: str, edit: bool = True):
    c = cur_key.upper()
    if c in ("USDT", "BTC", "ETH", "SOL", "TRX", "TON", "GRAM"):
        text = f"Создание сделки\n\nВведите сумму ({c}) в формате: 0.5"
    elif c == "RUB":
        text = f"Создание сделки\n\nВведите сумму ({c}) в формате: 1000.50"
    else:
        text = f"Создание сделки\n\nВведите сумму ({c}) в формате: 1000"
    if edit:
        await edit_or_send_by_id(uid, text, kb([[b("Вернуться в меню", "main", RED)]]), IMG_DEAL)
    else:
        await show(uid, text, kb([[b("Вернуться в меню", "main", RED)]]), IMG_DEAL)


async def screen_wallet_input(uid: int, cur_key: str, edit: bool = True):
    text = (f"Реквизиты · {cur_key.upper()}\n\n"
            f"Отправьте адрес кошелька {cur_key.upper()} для получения выплат.")
    if edit:
        await edit_or_send_by_id(uid, text, kb([[b("Назад", "main", PURPLE)]]), IMG_REQ)
    else:
        await show(uid, text, kb([[b("Назад", "main", PURPLE)]]), IMG_REQ)


async def screen_stars_input(uid: int, edit: bool = True):
    text = ("Звёзды Telegram\n\n"
            "Отправьте ваш @username в Telegram — на него будут отправляться звёзды.")
    if edit:
        await edit_or_send_by_id(uid, text, kb([[b("Назад", "main", PURPLE)]]), IMG_REQ)
    else:
        await show(uid, text, kb([[b("Назад", "main", PURPLE)]]), IMG_REQ)


async def screen_link_input(uid: int, edit: bool = True):
    text = ("NFT-Подарок / Подарок:\n\n"
            "Введите ссылку(-и) на подарок(-и) в одном из форматов:\n\n"
            "https://... или t.me/...\n\n"
            "Пример:\n"
            "t.me/nft/PlushPepe-1\n\n"
            "Если у вас несколько подарков, указывайте каждую ссылку с новой строки.")
    if edit:
        await edit_or_send_by_id(uid, text, kb([[b("Вернуться в меню", "main", RED)]]), IMG_DEAL)
    else:
        await show(uid, text, kb([[b("Вернуться в меню", "main", RED)]]), IMG_DEAL)


async def screen_deal_created(uid: int, deal_id: str, role: str, edit: bool = True):
    deal = deals[deal_id]
    link = f"https://t.me/{BOT_USERNAME}?start={deal_id}"
    target = "покупателя" if role == "seller" else "продавца"
    text = (f"Сделка успешно создана!\n\n"
            f"Сделка: #{deal['num']}\n"
            f"Сумма: {deal['amount']} {deal['cur'].upper()}\n"
            f"Валюта: {deal['cur'].upper()}\n"
            f"Товар: {deal['product']}\n"
            f"Описание: {deal['desc']}\n\n"
            f"Прогресс: {deal_progress(deal)}\n"
            f"Оплатить до: {deal_ttl(deal)}\n\n"
            f"Ссылка для {target}:\n{link}\n\n"
            "Скопируйте ссылку и отправьте второму участнику.")
    rows = [
        [b("Поделиться ссылкой", url=f"https://t.me/share/url?url={link}", style=GREEN)],
        [b("Отменить сделку", f"deal_cancel:{deal_id}", RED)],
        [b("Вернуться в меню", "main", GREEN)],
    ]
    if edit:
        await edit_or_send_by_id(uid, text, kb(rows), IMG_DEAL)
    else:
        await show(uid, text, kb(rows), IMG_DEAL)


async def screen_deal_view(uid: int, deal_id: str, notice: str | None = None):
    deal = deals.get(deal_id)
    if not deal:
        await show(uid, T(uid, "deal_not_found"), kb([[b("Вернуться в меню", "main", RED)]]))
        return

    if uid == deal.get("seller_id"):
        role = "продавец"
    elif uid == deal.get("buyer_id"):
        role = "покупатель"
    else:
        role = "наблюдатель"

    if role == "наблюдатель":
        await show(uid, T(uid, "no_access"), kb([[b("Вернуться в меню", "main", RED)]]))
        return

    status = deal["status"]
    status_map = {
        "waiting": ("⏳", "Ожидается оплата"),
        "pending_mod": ("⏳", "Заявка на оплату отправлена модератору"),
        "paid": ("🔑", "Оплата подтверждена; ожидается актив"),
        "asset_sent": ("", "Актив передан; ожидается подтверждение получения"),
        "cancelled": ("❌", "Отменена"),
        "expired": ("⌛", "Истекло время оплаты"),
        "dispute": ("⚠️", "Открыт спор"),
        "done": ("✅", "Завершена"),
    }
    icon, status_label = status_map.get(status, ("⏳", "Ожидается оплата"))
    buyer_name = deal.get("buyer_name", "покупателю")

    if status == "cancelled":
        todo = "Дождитесь, пока второй участник откроет ссылку на сделку."
    elif status == "expired":
        todo = "Время на оплату истекло. Создайте новую сделку."
    elif status == "waiting":
        if role == "продавец":
            if not deal.get("buyer_id"):
                todo = "Отправьте ссылку покупателю и дождитесь, пока он перейдёт по ней."
            else:
                todo = "Дождитесь оплаты покупателем. До подтверждения оплаты не передавайте актив."
        else:
            todo = ("Оплатите сделку с баланса. Средства удерживаются сервисом "
                    "и передаются продавцу после вашего подтверждения.")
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
    elif status == "dispute":
        todo = "Открыт спор. Ожидайте решения модератора."
    else:
        todo = deal.get("todo", "Дождитесь действий второго участника.")

    hist = deal.get("history", [])
    hist_text = "\n".join(f"• {h}" for h in hist[-6:]) if hist else "• создана"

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
            f"Прогресс: {deal_progress(deal)}\n"
            f"Таймер: {deal_ttl(deal) if status in ('waiting', 'pending_mod') else '—'}\n\n"
            f"История:\n{hist_text}\n\n"
            f"Что делать сейчас:\n{todo}")

    rows = []
    if status == "waiting" and role == "покупатель" and deal.get("seller_id"):
        rows.append([b("Оплатить", f"deal_pay:{deal_id}", GREEN)])
        rows.append([b("Отменить до оплаты", f"deal_cancel:{deal_id}", RED)])
    elif status == "waiting" and role == "продавец":
        rows.append([b("Отменить сделку", f"deal_cancel:{deal_id}", RED)])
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
    elif status == "dispute" and role == "продавец":
        rows.append([b("Открыть спор", f"deal_dispute:{deal_id}", RED)])

    rows.append([b("Обновить", f"deal_refresh:{deal_id}", PURPLE)])
    rows.append([b("Вернуться в меню", "main", RED)])

    await show(uid, text, kb(rows), IMG_DEAL)


async def screen_my_deals(uid: int):
    if uid in moderators:
        items = list(deals.values())
    else:
        items = [d for d in deals.values() if d.get("seller_id") == uid or d.get("buyer_id") == uid]

    if not items:
        await show(uid, T(uid, "no_deals"), kb([[b("Вернуться в меню", "main", PURPLE)]]))
        return

    items.sort(key=lambda d: d["num"], reverse=True)
    lines = []
    for d in items[:30]:
        if d.get("seller_id") == uid:
            role = "продавец"
        elif d.get("buyer_id") == uid:
            role = "покупатель"
        else:
            role = "—"
        lines.append(
            f"#{d['num']} · {d['amount']} {d['cur'].upper()} · {d['product']}\n"
            f"Статус: {d['status_label']} · Роль: {role}"
        )
    text = f"{T(uid, 'my_deals_title')}\n\n" + "\n\n".join(lines)
    await show(uid, text, kb([[b("Вернуться в меню", "main", PURPLE)]]))


async def screen_history_ops(uid: int):
    ops = history_ops.get(uid, [])
    if not ops:
        text = f"{T(uid, 'history_title')}\n\n{T(uid, 'history_empty')}"
    else:
        text = f"{T(uid, 'history_title')}\n\n" + "\n".join(ops[:30])
    await show(uid, text, kb([[b("Вернуться в меню", "main", PURPLE)]]))


async def screen_balance(uid: int, username: str | None, edit: bool = True):
    saved = reqs.get(uid, {})
    fiat_n = sum(1 for k in saved if k in FIAT_KEYS)
    crypto_n = sum(1 for k in saved if k in CRYPTO_KEYS)
    saved_bal = balances.get(uid, {})
    if saved_bal:
        bal_lines = "\n".join(f"• {k}: {v:g}" for k, v in saved_bal.items())
    else:
        bal_lines = T(uid, "empty")
    text = (f"{T(uid, 'balance_title')}\n\n"
            f"{T(uid, 'user')}: @{username or 'no_username'}\n\n"
            f"{T(uid, 'available')}\n"
            f"{bal_lines}\n\n"
            f"{T(uid, 'my_reqs')}\n"
            f"• {T(uid, 'currencies')}: {fiat_n}\n"
            f"• {T(uid, 'crypto_stars')}: {crypto_n}\n\n"
            f"{T(uid, 'info')}\n"
            f"{T(uid, 'commission')}\n"
            f"{T(uid, 'success_deals')}: 0")
    rows = [
        [b(T(uid, "withdraw"), "withdraw", GREEN)],
        [b(T(uid, "history"), "history", PURPLE)],
        [b(T(uid, "back_menu"), "main", RED)],
    ]
    if edit:
        await edit_cur_or_send(uid, text, kb(rows), IMG_BAL)
    else:
        await show(uid, text, kb(rows), IMG_BAL)


async def screen_reqs(uid: int, tab: str = "fiat", saved_name: str | None = None, edit: bool = True):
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
    if edit:
        await edit_cur_or_send(uid, text, kb(rows), IMG_REQ)
    else:
        await show(uid, text, kb(rows), IMG_REQ)


async def screen_req_input(uid: int, key: str, tab: str, edit: bool = True):
    if key == "stars":
        text = ("Звёзды Telegram\n\n"
                "Отправьте ваш @username в Telegram — на него будут отправляться звёзды.")
    elif key in CRYPTO_KEYS:
        text = (f"Реквизиты · {key}\n\n"
                f"Отправьте адрес кошелька {key} для получения выплат.")
    else:
        text = (f"Реквизиты · {key}\n\n"
                "Отправьте реквизиты для получения выплат: номер карты, телефон (СБП) или счёт.\n\n"
                "Никогда не отправляйте CVV, срок действия карты или пароли.")
    rows = [[b("Назад", f"reqtab:{tab}", PURPLE)]]
    if edit:
        await edit_cur_or_send(uid, text, kb(rows), IMG_REQ)
    else:
        await show(uid, text, kb(rows), IMG_REQ)


async def screen_panel(uid: int, user):
    uname = f"@{user.username}" if user.username else "—"
    bal = balances.get(uid, {})
    bal_str = " · ".join(f"{v:g} {k}" for k, v in bal.items()) if bal else "0"
    done_n = sum(1 for d in deals.values() if d["status"] == "done" and d.get("seller_id") == uid)
    text = (f"Панель модератора OTC\n"
            f"{uname} · {uid}\n"
            f"Модератор OTC\n\n"
            "Оплата сделок\n"
            "Подтвердите оплату после проверки поступления или оплатите со своего баланса.\n\n"
            "Ваши показатели\n"
            f"Рабочий баланс: {bal_str}\n"
            f"OTC-баланс: 0 TON\n"
            f"Завершено сделок: {done_n}\n\n"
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
    await show(uid, f"{prefix}Добавить баланс\n\nВыберите валюту для пополнения:", kb(rows))


async def screen_tickets(uid: int):
    disputes = [d for d in deals.values() if d["status"] == "dispute"]
    if not disputes:
        text = "Обращения\n\nОткрытых споров нет."
        rows = [[b("Назад в панель", "panel", RED)]]
    else:
        lines = []
        rows = []
        for d in disputes[:20]:
            lines.append(f"#{d['num']} · {d['amount']} {d['cur'].upper()} · {d['product']}\n"
                         f"Продавец: {d['seller_name']} · Покупатель: {d['buyer_name']}")
            rows.append([b(f"Закрыть спор #{d['num']}", f"mod_close:{d['num']}", GREEN)])
        text = "Обращения (открытые споры)\n\n" + "\n\n".join(lines)
        rows.append([b("Назад в панель", "panel", RED)])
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


class ModUserDeals(StatesGroup):
    username = State()


class WithdrawFlow(StatesGroup):
    currency = State()
    amount = State()
    reqs = State()


dp = Dispatcher(storage=MemoryStorage())


@dp.message(CommandStart())
async def cmd_start(m: Message, state: FSMContext, command: CommandObject):
    await state.clear()
    uid = m.from_user.id

    if command.args and command.args.startswith("deal_"):
        deal_id = command.args
        deal = deals.get(deal_id)
        if not deal:
            await screen_deal_view(uid, deal_id)
            return

        uname = f"@{m.from_user.username}" if m.from_user.username else m.from_user.full_name
        raw_uname = f"@{m.from_user.username}" if m.from_user.username else None

        if uid == deal.get("seller_id") or uid == deal.get("buyer_id"):
            await screen_deal_view(uid, deal_id)
            return

        deal["buyer_id"] = uid
        deal["buyer_name"] = uname
        deal["buyer_username"] = raw_uname
        deal["history"].append("покупатель присоединился")

        seller_id = deal.get("seller_id")
        if seller_id:
            try:
                await screen_deal_view(
                    seller_id, deal_id,
                    notice=f"К сделке #{deal['num']} присоединился второй участник. Проверьте данные сделки."
                )
            except Exception:
                pass

        await screen_deal_view(uid, deal_id)
        return

    if uid not in lang:
        await screen_lang_first(uid)
        return

    await screen_main(uid)


@dp.callback_query(F.data.startswith("lang:"))
async def h_lang_set(c: CallbackQuery):
    code = c.data.split(":")[1]
    lang[c.from_user.id] = code
    if c.message:
        await screen_main(c.from_user.id, message=c.message)
    else:
        await screen_main(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data == "lang")
async def h_lang(c: CallbackQuery):
    await screen_lang_first(c.from_user.id)
    await c.answer()


@dp.message(Command("admin_add"))
async def cmd_admin_add(m: Message, state: FSMContext):
    await state.clear()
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
    deal["history"].append("оплата подтверждена модератором")

    seller_id = deal.get("seller_id")
    if seller_id:
        try:
            amt = float(str(deal.get("amount", "0")).replace(",", "."))
        except Exception:
            amt = 0.0
        cur_key = (deal.get("cur") or "RUB").upper()
        bal = balances.setdefault(seller_id, {})
        bal[cur_key] = bal.get(cur_key, 0) + amt
        add_history_op(seller_id, f"+{amt:g} {cur_key} · оплата сделки #{deal['num']}")

    await state.clear()
    await m.answer(f"Оплата по сделке #{num} подтверждена.")
    buyer = deal.get("buyer_id")
    if buyer:
        try:
            await screen_deal_view(buyer, deal_id)
        except Exception:
            pass
    if seller_id:
        try:
            await screen_deal_view(
                seller_id, deal_id,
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
    if deal["status"] != "waiting":
        await c.answer("Сделка уже не ожидает оплаты", show_alert=True)
        return
    if deal.get("buyer_id") != c.from_user.id:
        await c.answer("Оплатить может только покупатель", show_alert=True)
        return

    uid = c.from_user.id
    cur_key = (deal.get("cur") or "RUB").upper()
    try:
        need = float(str(deal.get("amount", "0")).replace(",", "."))
    except Exception:
        need = 0.0
    have = balances.get(uid, {}).get(cur_key, 0.0)

    if have < need:
        await c.answer(
            f"Недостаточно средств на балансе ({cur_key}). Нужно: {need:g}.",
            show_alert=True
        )
        return

    balances[uid][cur_key] = have - need
    add_history_op(uid, f"-{need:g} {cur_key} · оплата сделки #{deal['num']}")

    deal["status"] = "paid"
    deal["status_label"] = "Оплата подтверждена; ожидается актив"
    deal["todo"] = "Оплата подтверждена покупателем."
    deal["history"].append("оплата произведена покупателем")

    await screen_deal_view(uid, deal_id)
    await c.answer("Оплата подтверждена")

    seller_id = deal.get("seller_id")
    if seller_id:
        try:
            await screen_deal_view(
                seller_id, deal_id,
                notice=f"Оплата покупателя {deal['buyer_name']} подтверждена"
            )
        except Exception:
            pass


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
    deal["history"].append("актив передан продавцом")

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
    deal["history"].append("получение подтверждено покупателем")

    seller_id = deal.get("seller_id")
    if seller_id:
        try:
            amt = float(str(deal.get("amount", "0")).replace(",", "."))
        except Exception:
            amt = 0.0
        cur_key = (deal.get("cur") or "RUB").upper()
        bal = balances.setdefault(seller_id, {})
        bal[cur_key] = bal.get(cur_key, 0) + amt
        add_history_op(seller_id, f"+{amt:g} {cur_key} · завершена сделка #{deal['num']}")

    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Получение подтверждено")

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
    deal["status"] = "dispute"
    deal["status_label"] = "Открыт спор"
    deal["todo"] = "Открыт спор. Ожидайте решения модератора."
    deal["history"].append("открыт спор")
    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Спор открыт, модераторы уведомлены")
    await notify_mods(
        f"⚠️ Открыт спор по сделке #{deal['num']}.\n"
        f"Продавец: {deal['seller_name']} · Покупатель: {deal['buyer_name']}",
        kb([[b("Открыть обращения", "mod_tickets", PURPLE)]])
    )


@dp.callback_query(F.data == "mod_tickets")
async def h_mod_tickets(c: CallbackQuery):
    await screen_tickets(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data.startswith("mod_close:"))
async def h_mod_close(c: CallbackQuery):
    if c.from_user.id not in moderators:
        await c.answer("Только модератор может закрыть спор", show_alert=True)
        return
    num = int(c.data.split(":")[1])
    deal_id = deals_by_num.get(num)
    if not deal_id or deal_id not in deals:
        await c.answer("Сделка не найдена", show_alert=True)
        return
    deal = deals[deal_id]
    deal["status"] = "cancelled"
    deal["status_label"] = "Отменена (спор закрыт)"
    deal["todo"] = "Спор закрыт модератором. Сделка отменена."
    deal["history"].append("спор закрыт модератором")
    await screen_tickets(c.from_user.id)
    await c.answer(f"Спор по сделке #{num} закрыт")
    for uid in {deal.get("seller_id"), deal.get("buyer_id")}:
        if uid:
            try:
                await screen_deal_view(uid, deal_id)
            except Exception:
                pass


@dp.callback_query(F.data == "mod_pay")
async def h_mod_pay(c: CallbackQuery):
    await c.answer("Оплата со своего баланса (демо)", show_alert=True)


@dp.callback_query(F.data == "mod_balance")
async def h_mod_balance(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_mod_balance_currencies(c.from_user.id)
    await c.answer()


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
    add_history_op(uid, f"+{amount:g} {cur} · пополнение баланса")
    await state.clear()
    await c.answer(f"Баланс пополнен: +{amount:g} {cur}")
    lines = "\n".join(f"• {k}: {v:g}" for k, v in user_bal.items())
    text = f"ВАШ БАЛАНС\n\nДоступные средства\n{lines}"
    rows = [[b("Добавить ещё", "mod_balance", GREEN)],
            [b("Назад в панель", "panel", RED)]]
    await show(uid, text, kb(rows))


@dp.callback_query(F.data == "mod_user_deals")
async def h_mod_user_deals(c: CallbackQuery, state: FSMContext):
    await state.set_state(ModUserDeals.username)
    await show(c.from_user.id,
               "Сделки пользователю\n\nОтправьте @username пользователя:",
               kb([[b("Назад в панель", "panel", RED)]]))
    await c.answer()


@dp.message(ModUserDeals.username)
async def h_mod_user_deals_input(m: Message, state: FSMContext):
    uname = (m.text or "").strip()
    if not uname.startswith("@"):
        await m.answer("Введите @username, например: @voxoru")
        return
    await state.clear()
    items = [d for d in deals.values()
             if d.get("seller_username") == uname or d.get("buyer_username") == uname]
    if not items:
        await show(m.from_user.id, f"У пользователя {uname} сделок не найдено.",
                   kb([[b("Назад в панель", "panel", RED)]]))
        return
    items.sort(key=lambda d: d["num"], reverse=True)
    lines = []
    for d in items[:30]:
        lines.append(f"#{d['num']} · {d['amount']} {d['cur'].upper()} · {d['product']}\n"
                     f"Статус: {d['status_label']}")
    await show(m.from_user.id, f"Сделки пользователя {uname}\n\n" + "\n\n".join(lines),
               kb([[b("Назад в панель", "panel", RED)]]))


@dp.callback_query(F.data == "mod_my_deals")
async def h_mod_my_deals(c: CallbackQuery):
    await screen_my_deals(c.from_user.id)
    await c.answer()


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
    deal_msg.pop(c.from_user.id, None)
    await screen_role(c.from_user.id, edit=False)
    await c.answer()


@dp.callback_query(F.data.startswith("role:"))
async def h_role(c: CallbackQuery, state: FSMContext):
    await state.update_data(role="buyer")
    await screen_product(c.from_user.id, edit=True)
    await c.answer()


@dp.callback_query(F.data.startswith("prod:"))
async def h_prod(c: CallbackQuery, state: FSMContext):
    key = c.data.split(":")[1]
    label = dict(PRODUCTS)[key]
    await state.update_data(product=label, product_key=key)
    user_product_key[c.from_user.id] = key
    user_product_label[c.from_user.id] = label
    await screen_paycat(c.from_user.id, edit=True)
    await c.answer()


@dp.callback_query(F.data.startswith("paycat:"))
async def h_paycat(c: CallbackQuery):
    await screen_currency(c.from_user.id, c.data.split(":")[1], edit=True)
    await c.answer()


@dp.callback_query(F.data == "back:paycat")
async def h_back_paycat(c: CallbackQuery):
    await screen_paycat(c.from_user.id, edit=True)
    await c.answer()


@dp.callback_query(F.data.startswith("cur:"))
async def h_cur(c: CallbackQuery, state: FSMContext):
    cur_key = c.data.split(":")[1]
    await state.update_data(cur=cur_key)
    await state.set_state(DealCreate.amount)
    await screen_amount(c.from_user.id, cur_key, edit=True)
    await c.answer()


@dp.callback_query(F.data == "back:currency")
async def h_back_cur(c: CallbackQuery, state: FSMContext):
    await state.set_state(None)
    await screen_paycat(c.from_user.id, edit=True)
    await c.answer()


@dp.message(DealCreate.amount)
async def h_amount(m: Message, state: FSMContext):
    txt = (m.text or "").strip().replace(",", ".")
    try:
        amount = float(txt)
    except ValueError:
        await m.answer("Введите число, например: 1000")
        return
    if amount <= 0:
        await m.answer("Сумма должна быть больше нуля.")
        return
    await state.update_data(amount=str(amount))
    data = await state.get_data()
    if data.get("product_key") == "gift":
        await state.set_state(DealCreate.desc)
        await screen_link_input(m.from_user.id, edit=True)
    else:
        await finalize_deal(m, state)


@dp.message(DealCreate.desc)
async def h_desc(m: Message, state: FSMContext):
    value = (m.text or "").strip()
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
        "seller_id": user.id,
        "seller_name": uname,
        "seller_username": raw_uname,
        "buyer_id": None,
        "buyer_name": "ожидается",
        "buyer_username": None,
        "status": "waiting",
        "status_label": "Ожидается оплата",
        "todo": "Отправьте ссылку покупателю.",
        "expires_at": time.time() + DEAL_TTL_MIN * 60,
        "history": ["создана"],
    }
    deals[deal_id] = deal
    deals_by_num[num] = deal_id
    await state.clear()
    await screen_deal_created(m.from_user.id, deal_id, "seller", edit=True)


@dp.callback_query(F.data.startswith("deal_refresh:"))
async def h_refresh(c: CallbackQuery):
    deal_id = c.data.split(":")[1]
    deal = deals.get(deal_id)
    if deal and deal["status"] in ("waiting", "pending_mod") and deal.get("expires_at", 0) < time.time():
        deal["status"] = "expired"
        deal["status_label"] = "Истекло время оплаты"
        deal["todo"] = "Время на оплату истекло. Создайте новую сделку."
        deal["history"].append("истекло время оплаты")
    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Обновлено")


@dp.callback_query(F.data.startswith("deal_cancel:"))
async def h_cancel(c: CallbackQuery):
    deal_id = c.data.split(":")[1]
    deal = deals.get(deal_id)
    if not deal:
        await c.answer("Сделка не найдена", show_alert=True)
        return
    deal["status"] = "cancelled"
    deal["status_label"] = "Отменена"
    deal["todo"] = "Дождитесь, пока второй участник откроет ссылку на сделку."
    deal["history"].append("отменена")
    await screen_deal_view(c.from_user.id, deal_id)
    await c.answer("Сделка отменена")
    other = deal.get("seller_id") if c.from_user.id == deal.get("buyer_id") else deal.get("buyer_id")
    if other:
        try:
            await screen_deal_view(other, deal_id)
        except Exception:
            pass


@dp.callback_query(F.data == "balance")
async def h_balance(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_balance(c.from_user.id, c.from_user.username, edit=True)
    await c.answer()


@dp.callback_query(F.data == "withdraw")
async def h_withdraw(c: CallbackQuery, state: FSMContext):
    await state.set_state(WithdrawFlow.currency)
    items = list(FIAT) + list(CRYPTO)
    rows = []
    for i in range(0, len(items), 2):
        row = [b(items[i][1], f"wd_cur:{items[i][0]}", PURPLE)]
        if i + 1 < len(items):
            row.append(b(items[i + 1][1], f"wd_cur:{items[i + 1][0]}", PURPLE))
        rows.append(row)
    rows.append([b("Назад", "balance", RED)])
    await edit_cur_or_send(c.from_user.id, "Вывод средств\n\nВыберите валюту для вывода:", kb(rows), IMG_BAL)
    await c.answer()


@dp.callback_query(F.data.startswith("wd_cur:"))
async def h_wd_cur(c: CallbackQuery, state: FSMContext):
    cur = c.data.split(":")[1]
    await state.update_data(cur=cur)
    await state.set_state(WithdrawFlow.amount)
    have = balances.get(c.from_user.id, {}).get(cur.upper(), 0.0)
    await edit_cur_or_send(c.from_user.id,
                           f"Вывод средств\n\nВалюта: {NAMES.get(cur, cur)}\n"
                           f"Доступно: {have:g}\n\nВведите сумму вывода:",
                           kb([[b("Назад", "withdraw", PURPLE)]]), IMG_BAL)
    await c.answer()


@dp.message(WithdrawFlow.amount)
async def h_wd_amount(m: Message, state: FSMContext):
    txt = (m.text or "").strip().replace(",", ".")
    try:
        amount = float(txt)
    except ValueError:
        await m.answer("Введите число, например: 1000")
        return
    if amount <= 0:
        await m.answer("Сумма должна быть больше нуля.")
        return
    data = await state.get_data()
    cur = data.get("cur", "RUB").upper()
    have = balances.get(m.from_user.id, {}).get(cur, 0.0)
    if have < amount:
        await m.answer(f"Недостаточно средств на балансе ({cur}). Нужно: {amount:g}.")
        return
    await state.update_data(amount=amount)
    await state.set_state(WithdrawFlow.reqs)
    await edit_cur_or_send(m.from_user.id,
                           f"Вывод средств\n\nВалюта: {cur}\nСумма: {amount:g}\n\n"
                           "Отправьте реквизиты для вывода:",
                           kb([[b("Назад", "withdraw", PURPLE)]]), IMG_BAL)


@dp.message(WithdrawFlow.reqs)
async def h_wd_reqs(m: Message, state: FSMContext):
    value = (m.text or "").strip()
    if len(value) < 4:
        await m.answer("Проверьте реквизиты и отправьте ещё раз.")
        return
    data = await state.get_data()
    cur = data.get("cur", "RUB").upper()
    amount = data.get("amount", 0)
    balances[m.from_user.id][cur] = balances.get(m.from_user.id, {}).get(cur, 0.0) - amount
    add_history_op(m.from_user.id, f"-{amount:g} {cur} · заявка на вывод (в обработке)")
    await state.clear()
    await show(m.from_user.id,
               f"Заявка на вывод {amount:g} {cur} отправлена.\nСтатус: в обработке.",
               kb([[b("Вернуться в меню", "main", RED)]]))
    await notify_mods(f"Заявка на вывод: {m.from_user.full_name} · {amount:g} {cur}\nРеквизиты: {value}")


@dp.callback_query(F.data == "history")
async def h_history(c: CallbackQuery):
    await screen_history_ops(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data == "deals")
async def h_deals(c: CallbackQuery):
    await screen_my_deals(c.from_user.id)
    await c.answer()


@dp.callback_query(F.data == "reqs")
async def h_reqs(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_reqs(c.from_user.id, "fiat", edit=True)
    await c.answer()


@dp.callback_query(F.data.startswith("reqtab:"))
async def h_reqtab(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await screen_reqs(c.from_user.id, c.data.split(":")[1], edit=True)
    await c.answer()


@dp.callback_query(F.data.startswith("reqadd:"))
async def h_reqadd(c: CallbackQuery, state: FSMContext):
    _, key, tab = c.data.split(":")
    await state.set_state(ReqInput.waiting)
    await state.update_data(key=key, tab=tab)
    await screen_req_input(c.from_user.id, key, tab, edit=True)
    await c.answer()


@dp.callback_query(F.data.startswith("reqdel:"))
async def h_reqdel(c: CallbackQuery):
    _, key, tab = c.data.split(":")
    reqs.get(c.from_user.id, {}).pop(key, None)
    await screen_reqs(c.from_user.id, tab, edit=True)
    await c.answer()


@dp.message(ReqInput.waiting)
async def h_req_text(m: Message, state: FSMContext):
    uid = m.from_user.id
    data = await state.get_data()
    key, tab = data.get("key", "RUB"), data.get("tab", "fiat")
    value = (m.text or "").strip()
    if len(value) < 4:
        await m.answer("Не удалось распознать реквизиты. Проверьте формат и отправьте ещё раз.")
        return
    reqs.setdefault(uid, {})[key] = value
    await state.clear()
    await screen_reqs(uid, tab, saved_name=NAMES.get(key, key), edit=True)


@dp.callback_query(F.data == "noop")
async def h_noop(c: CallbackQuery):
    await c.answer()


@dp.message(Command("help"))
async def cmd_help(m: Message):
    await show(m.from_user.id, T(m.from_user.id, "help_text"),
               kb([[b("Вернуться в меню", "main", RED)]]))


async def main():
    global bot
    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
