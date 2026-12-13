import os
import re
import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
COOLDOWN_SECONDS = 24 * 60 * 60

user_phone = {}
last_gift_claim = {}


def normalize_phone(raw_text: str) -> str | None:
    digits = re.sub(r"\D", "", raw_text or "")
    if digits.startswith("213") and len(digits) == 12:
        digits = "0" + digits[3:]
    if len(digits) == 10 and digits.startswith(("05", "06", "07")):
        return digits
    return None


def menu_keyboard(phone: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"⚡ تحويل 2 جيجا ({phone})", callback_data="2gb")],
        [InlineKeyboardButton("🎁 هدية يومية", callback_data="gift")],
        [InlineKeyboardButton("🛍️ عروض أخرى", callback_data="offers")],
        [InlineKeyboardButton("🔄 تغيير الرقم", callback_data="change")],
    ])


def phone_summary(phone: str) -> str:
    if phone.startswith("07"):
        net = "عروض 07 السريعة"
    elif phone.startswith("05"):
        net = "عروض 05 للباقات"
    else:
        net = "العروض المتاحة"
    return f"📱 الرقم: *{phone}* ({net})\nاختر زر التنفيذ الفوري:"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    name = user.first_name or "صديقي"
    phone = user_phone.get(user.id)
    intro = f"السلام عليكم يا *{name}*، معك *NexaBot*.\n"

    if phone:
        await update.message.reply_text(
            intro + phone_summary(phone),
            reply_markup=menu_keyboard(phone),
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(
            intro + "أرسل رقم هاتفك الآن للبدء:",
            parse_mode="Markdown",
        )


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    name = user.first_name or "صديقي"
    phone = normalize_phone(update.message.text or "")

    if not phone:
        await update.message.reply_text(
            f"أهلاً *{name}*، أرسل رقماً صحيحاً (مثال: `07xxxxxxxx`).",
            parse_mode="Markdown",
        )
        return

    user_phone[user.id] = phone
    await update.message.reply_text(
        f"✅ تم حفظ الرقم *{phone}* يا *{name}*.\n" + phone_summary(phone),
        reply_markup=menu_keyboard(phone),
        parse_mode="Markdown",
    )


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    uid = query.from_user.id
    phone = user_phone.get(uid)

    if not phone:
        await query.edit_message_text("أرسل رقم هاتفك أولاً لعرض العروض.")
        return

    if query.data == "change":
        await query.edit_message_text(f"الرقم الحالي *{phone}* — أرسل الرقم الجديد:", parse_mode="Markdown")
        return

    if query.data == "2gb":
        msg = f"✅ تم تفعيل/تسجيل *2 جيجا* للرقم *{phone}*."
    elif query.data == "gift":
        now = time.time()
        rem = COOLDOWN_SECONDS - (now - last_gift_claim.get(uid, 0))
        if rem > 0:
            h = int(rem // 3600)
            m = int((rem % 3600) // 60)
            msg = f"⏳ الهدية اليومية بعد *{h}س {m}د* للرقم *{phone}*."
        else:
            last_gift_claim[uid] = now
            msg = f"🎁 مبروك! تم منح *الهدية اليومية* للرقم *{phone}*."
    else:
        msg = f"🛍️ عروض إضافية جاهزة للرقم *{phone}*:\n• 2 جيجا\n• هدية يومية كل 24 ساعة"

    await query.edit_message_text(
        msg + "\n\n" + phone_summary(phone),
        reply_markup=menu_keyboard(phone),
        parse_mode="Markdown",
    )


def main() -> None:
    if not TOKEN:
        raise ValueError("BOT_TOKEN غير موجود.")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.run_polling()


if __name__ == "__main__":
    main()
