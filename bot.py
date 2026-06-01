"""
NationCraft Bot - بازی حکومت‌داری چندنفره تلگرام
"""

import asyncio
import logging
import json
import os
import random
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

BOT_TOKEN = os.getenv("BOT_TOKEN", "8805179156:AAGguC3hSVdSYdR5b8kBf_MltIvvx7kG-Ss")
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

games = {}
players = {}
alliances = {}

class CreateNation(StatesGroup):
    name = State()
    type = State()
    ideology = State()

class AllianceState(StatesGroup):
    name = State()
    invite = State()

def get_player(user_id):
    return players.get(user_id)

def create_player(user_id, username, nation_name, nation_type, ideology):
    player = {
        "user_id": user_id,
        "username": username,
        "nation_name": nation_name,
        "nation_type": nation_type,
        "ideology": ideology,
        "founded": datetime.now().isoformat(),
        "resources": {"gold": 1000, "food": 500, "oil": 200, "iron": 300, "manpower": 1000},
        "military": {"army": 100, "navy": 20, "airforce": 10},
        "stats": {"population": 1000000, "happiness": 70, "economy": 60, "technology": 40, "territory": 100},
        "diplomacy": {"allies": [], "enemies": [], "treaties": [], "messages": []},
        "wars": [],
        "alliance_id": None,
        "turn": 0,
        "alive": True,
    }
    players[user_id] = player
    return player

def calculate_military_power(p):
    m = p["military"]
    return m["army"] * 2 + m["navy"] * 3 + m["airforce"] * 4

def nation_summary(p):
    m = p["military"]
    r = p["resources"]
    s = p["stats"]
    icons = {"monarchy": "👑", "republic": "🏛️", "empire": "🦅", "federation": "🤝"}
    ideo_icons = {"capitalist": "💰", "communist": "☭", "nationalist": "🔱", "liberal": "🕊️"}
    icon = icons.get(p["nation_type"], "🌍")
    ideo = ideo_icons.get(p["ideology"], "⚖️")
    return (
        f"{icon} **{p['nation_name']}** {ideo}\n"
        f"━━━━━━━━━━━━━━━\n"
        f"👥 جمعیت: {s['population']:,}\n"
        f"😊 رضایت: {s['happiness']}%\n"
        f"📈 اقتصاد: {s['economy']}%\n"
        f"🔬 فناوری: {s['technology']}%\n"
        f"🗺️ قلمرو: {s['territory']} واحد\n\n"
        f"💰 منابع:\n"
        f"  🪙 طلا: {r['gold']:,}\n"
        f"  🌾 غذا: {r['food']:,}\n"
        f"  🛢️ نفت: {r['oil']:,}\n"
        f"  ⚙️ آهن: {r['iron']:,}\n"
        f"  👨 نیروی انسانی: {r['manpower']:,}\n\n"
        f"⚔️ نظامی:\n"
        f"  🪖 ارتش: {m['army']:,}\n"
        f"  🚢 نیروی دریایی: {m['navy']:,}\n"
        f"  ✈️ نیروی هوایی: {m['airforce']:,}\n"
        f"  💪 قدرت نظامی: {calculate_military_power(p):,}\n"
    )

def get_all_nations_list(exclude_id=None):
    return [p for uid, p in players.items() if uid != exclude_id and p["alive"]]

def main_menu_kb():
    builder = ReplyKeyboardBuilder()
    builder.button(text="🌍 کشور من")
    builder.button(text="🤝 دیپلماسی")
    builder.button(text="⚔️ جنگ")
    builder.button(text="🏛 سیاست داخلی")
    builder.button(text="💹 اقتصاد")
    builder.button(text="🔬 تحقیق و توسعه")
    builder.button(text="🤜 اتحادیه")
    builder.button(text="🗺️ نقشه جهان")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

dp = Dispatcher(storage=MemoryStorage())
bot = Bot(token=BOT_TOKEN)

@dp.message(CommandStart())
async def cmd_start(msg: types.Message):
    p = get_player(msg.from_user.id)
    if p:
        await msg.answer(f"🌍 خوش برگشتی، حاکم **{p['nation_name']}**!\n\nچه کاری می‌خوای انجام بدی؟", reply_markup=main_menu_kb(), parse_mode="Markdown")
    else:
        kb = InlineKeyboardBuilder()
        kb.button(text="🚀 شروع بازی", callback_data="start_game")
        await msg.answer("🌐 **به NationCraft خوش آمدید!**\n\nدر این بازی شما یک کشور تأسیس می‌کنید و با دیگران رقابت می‌کنید.\n\n🏛️ **ویژگی‌ها:**\n• مدیریت منابع و اقتصاد\n• دیپلماسی و پیمان‌نامه\n• جنگ و تسخیر قلمرو\n• سیاست داخلی و ایدئولوژی\n• اتحادیه‌های چندنفره\n\nبرای شروع روی دکمه بزن 👇", reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data == "start_game")
async def cb_start_game(cb: types.CallbackQuery, state: FSMContext):
    if get_player(cb.from_user.id):
        await cb.answer("شما قبلاً کشور دارید!", show_alert=True)
        return
    await cb.message.answer("🏷 **نام کشورت رو بنویس:**", parse_mode="Markdown")
    await state.set_state(CreateNation.name)
    await cb.answer()

@dp.message(CreateNation.name)
async def cn_name(msg: types.Message, state: FSMContext):
    name = msg.text.strip()
    if len(name) < 2 or len(name) > 30:
        await msg.answer("❌ نام باید بین ۲ تا ۳۰ کاراکتر باشد.")
        return
    await state.update_data(name=name)
    kb = InlineKeyboardBuilder()
    kb.button(text="👑 پادشاهی", callback_data="type_monarchy")
    kb.button(text="🏛️ جمهوری", callback_data="type_republic")
    kb.button(text="🦅 امپراتوری", callback_data="type_empire")
    kb.button(text="🤝 فدراسیون", callback_data="type_federation")
    kb.adjust(2)
    await msg.answer(f"✅ نام **{name}** ثبت شد!\n\n🏛️ **نوع حکومت رو انتخاب کن:**\n\n👑 پادشاهی: +۲۰% ثبات\n🏛️ جمهوری: +۲۰% اقتصاد\n🦅 امپراتوری: +۲۰% نظامی\n🤝 فدراسیون: +۲۰% دیپلماسی", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await state.set_state(CreateNation.type)

@dp.callback_query(CreateNation.type, F.data.startswith("type_"))
async def cn_type(cb: types.CallbackQuery, state: FSMContext):
    await state.update_data(nation_type=cb.data.replace("type_", ""))
    kb = InlineKeyboardBuilder()
    kb.button(text="💰 سرمایه‌داری", callback_data="ideo_capitalist")
    kb.button(text="☭ کمونیسم", callback_data="ideo_communist")
    kb.button(text="🔱 ناسیونالیسم", callback_data="ideo_nationalist")
    kb.button(text="🕊️ لیبرالیسم", callback_data="ideo_liberal")
    kb.adjust(2)
    await cb.message.answer("🧭 **ایدئولوژی کشورت رو انتخاب کن:**\n\n💰 سرمایه‌داری: +۳۰% طلا\n☭ کمونیسم: +۳۰% نیروی انسانی\n🔱 ناسیونالیسم: +۳۰% ارتش\n🕊️ لیبرالیسم: +۳۰% فناوری", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await state.set_state(CreateNation.ideology)
    await cb.answer()

@dp.callback_query(CreateNation.ideology, F.data.startswith("ideo_"))
async def cn_ideology(cb: types.CallbackQuery, state: FSMContext):
    ideology = cb.data.replace("ideo_", "")
    data = await state.get_data()
    p = create_player(cb.from_user.id, cb.from_user.username or cb.from_user.first_name, data["name"], data["nation_type"], ideology)
    if data["nation_type"] == "empire": p["military"]["army"] = int(p["military"]["army"] * 1.2)
    elif data["nation_type"] == "republic": p["stats"]["economy"] = int(p["stats"]["economy"] * 1.2)
    elif data["nation_type"] == "monarchy": p["stats"]["happiness"] = int(p["stats"]["happiness"] * 1.2)
    if ideology == "capitalist": p["resources"]["gold"] = int(p["resources"]["gold"] * 1.3)
    elif ideology == "communist": p["resources"]["manpower"] = int(p["resources"]["manpower"] * 1.3)
    elif ideology == "nationalist": p["military"]["army"] = int(p["military"]["army"] * 1.3)
    elif ideology == "liberal": p["stats"]["technology"] = int(p["stats"]["technology"] * 1.3)
    await state.clear()
    await cb.message.answer(f"🎉 **کشور {p['nation_name']} تأسیس شد!**\n\n{nation_summary(p)}\n\nحالا می‌تونی کشورت رو مدیریت کنی!", reply_markup=main_menu_kb(), parse_mode="Markdown")
    await cb.answer()

@dp.message(F.text == "🌍 کشور من")
async def my_nation(msg: types.Message):
    p = get_player(msg.from_user.id)
    if not p:
        await msg.answer("❌ ابتدا با /start یک کشور بساز!")
        return
    kb = InlineKeyboardBuilder()
    kb.button(text="🔄 نوبت بعدی", callback_data="next_turn")
    await msg.answer(nation_summary(p), reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data == "next_turn")
async def next_turn(cb: types.CallbackQuery):
    p = get_player(cb.from_user.id)
    if not p:
        await cb.answer("کشوری ندارید!", show_alert=True)
        return
    p["turn"] += 1
    ef = p["stats"]["economy"] / 100
    gold_income = int(500 * ef)
    food_income = int(200 * ef)
    oil_income = int(100 * ef)
    army_cost = int(p["military"]["army"] * 0.1)
    navy_cost = int(p["military"]["navy"] * 0.3)
    air_cost = int(p["military"]["airforce"] * 0.5)
    p["resources"]["gold"] += gold_income - army_cost - navy_cost - air_cost
    p["resources"]["food"] += food_income
    p["resources"]["oil"] += oil_income
    pop_growth = int(p["stats"]["population"] * 0.01 * (p["stats"]["happiness"] / 100))
    p["stats"]["population"] += pop_growth
    events = [("🌾 برداشت خوب!", "food", 200), ("💰 کشف معدن طلا!", "gold", 500), ("🔥 آتشسوزی انبار!", "food", -300), ("📉 بحران اقتصادی", "gold", -200), ("🛢️ کشف نفت!", "oil", 300)]
    ev = random.choice(events)
    p["resources"][ev[1]] = max(0, p["resources"][ev[1]] + ev[2])
    await cb.message.answer(f"⏭️ **نوبت {p['turn']} پایان یافت!**\n\n📈 درآمد:\n  🪙 طلا: +{gold_income} (هزینه: -{army_cost+navy_cost+air_cost})\n  🌾 غذا: +{food_income}\n  🛢️ نفت: +{oil_income}\n  👥 جمعیت: +{pop_growth:,}\n\n{'✅' if ev[2]>0 else '❌'} رویداد: {ev[0]}\n\n💰 طلای فعلی: {p['resources']['gold']:,}", parse_mode="Markdown")
    await cb.answer("نوبت بعدی!")

@dp.message(F.text == "🤝 دیپلماسی")
async def diplomacy_menu(msg: types.Message):
    p = get_player(msg.from_user.id)
    if not p:
        await msg.answer("❌ ابتدا با /start یک کشور بساز!")
        return
    nations = get_all_nations_list(exclude_id=msg.from_user.id)
    kb = InlineKeyboardBuilder()
    kb.button(text="📋 لیست کشورها", callback_data="list_nations")
    kb.button(text="📩 پیام‌های دریافتی", callback_data="inbox")
    kb.adjust(2)
    await msg.answer(f"🤝 **دیپلماسی {p['nation_name']}**\n\n🤜 متحدان: {len(p['diplomacy']['allies'])} کشور\n⚔️ دشمنان: {len(p['diplomacy']['enemies'])} کشور\n🌍 کشورهای دیگر: {len(nations)} کشور", reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data == "list_nations")
async def list_nations(cb: types.CallbackQuery):
    p = get_player(cb.from_user.id)
    nations = get_all_nations_list(exclude_id=cb.from_user.id)
    if not nations:
        await cb.answer("هیچ کشور دیگری وجود ندارد!", show_alert=True)
        return
    text = "🗺️ **کشورهای موجود:**\n\n"
    kb = InlineKeyboardBuilder()
    for n in nations:
        status = "🤝" if n["user_id"] in p["diplomacy"]["allies"] else "⚔️" if n["user_id"] in p["diplomacy"]["enemies"] else "🌐"
        text += f"{status} **{n['nation_name']}** (@{n['username']})\n  💪 {calculate_military_power(n):,} | 💰 {n['resources']['gold']:,}\n\n"
        kb.button(text=f"👁️ {n['nation_name']}", callback_data=f"view_nation_{n['user_id']}")
    kb.adjust(1)
    await cb.message.answer(text, reply_markup=kb.as_markup(), parse_mode="Markdown")
    await cb.answer()

@dp.callback_query(F.data.startswith("view_nation_"))
async def view_nation(cb: types.CallbackQuery):
    target_id = int(cb.data.replace("view_nation_", ""))
    target = players.get(target_id)
    if not target:
        await cb.answer("این کشور وجود ندارد!", show_alert=True)
        return
    my = get_player(cb.from_user.id)
    kb = InlineKeyboardBuilder()
    if target_id not in my["diplomacy"]["allies"]:
        kb.button(text="🤝 پیشنهاد اتحاد", callback_data=f"propose_alliance_{target_id}")
    kb.button(text="📩 ارسال پیام", callback_data=f"send_msg_{target_id}")
    kb.adjust(1)
    await cb.message.answer(nation_summary(target), reply_markup=kb.as_markup(), parse_mode="Markdown")
    await cb.answer()

@dp.callback_query(F.data.startswith("propose_alliance_"))
async def propose_alliance(cb: types.CallbackQuery):
    target_id = int(cb.data.replace("propose_alliance_", ""))
    target = players.get(target_id)
    my = get_player(cb.from_user.id)
    if not target:
        await cb.answer("کشور پیدا نشد!", show_alert=True)
        return
    target["diplomacy"]["messages"].append({"type": "alliance_proposal", "from": cb.from_user.id, "from_name": my["nation_name"], "message": f"🤝 {my['nation_name']} پیشنهاد اتحاد داده است!"})
    await cb.message.answer(f"✅ پیشنهاد اتحاد به **{target['nation_name']}** ارسال شد!", parse_mode="Markdown")
    try:
        kb = InlineKeyboardBuilder()
        kb.button(text="✅ قبول", callback_data=f"accept_alliance_{cb.from_user.id}")
        kb.button(text="❌ رد", callback_data=f"reject_alliance_{cb.from_user.id}")
        await bot.send_message(target_id, f"📩 **پیشنهاد اتحاد!**\n\n{my['nation_name']} از شما درخواست اتحاد کرده است.", reply_markup=kb.as_markup(), parse_mode="Markdown")
    except: pass
    await cb.answer()

@dp.callback_query(F.data.startswith("accept_alliance_"))
async def accept_alliance(cb: types.CallbackQuery):
    from_id = int(cb.data.replace("accept_alliance_", ""))
    my = get_player(cb.from_user.id)
    requester = players.get(from_id)
    if not requester or not my:
        await cb.answer("خطا!", show_alert=True)
        return
    if from_id not in my["diplomacy"]["allies"]: my["diplomacy"]["allies"].append(from_id)
    if cb.from_user.id not in requester["diplomacy"]["allies"]: requester["diplomacy"]["allies"].append(cb.from_user.id)
    await cb.message.answer(f"🎉 **اتحاد با {requester['nation_name']} برقرار شد!**", parse_mode="Markdown")
    try: await bot.send_message(from_id, f"🎉 {my['nation_name']} اتحاد را پذیرفت!")
    except: pass
    await cb.answer()

@dp.callback_query(F.data.startswith("reject_alliance_"))
async def reject_alliance(cb: types.CallbackQuery):
    from_id = int(cb.data.replace("reject_alliance_", ""))
    my = get_player(cb.from_user.id)
    await cb.message.answer("❌ پیشنهاد اتحاد رد شد.")
    try: await bot.send_message(from_id, f"❌ {my['nation_name']} اتحاد را رد کرد.")
    except: pass
    await cb.answer()

@dp.callback_query(F.data == "inbox")
async def inbox(cb: types.CallbackQuery):
    p = get_player(cb.from_user.id)
    messages = p["diplomacy"]["messages"]
    if not messages:
        await cb.answer("صندوق ورودی خالی است!", show_alert=True)
        return
    text = "📩 **پیام‌های دریافتی:**\n\n"
    for m in messages[-5:]: text += f"• {m['message']}\n"
    p["diplomacy"]["messages"] = []
    await cb.message.answer(text, parse_mode="Markdown")
    await cb.answer()

@dp.message(F.text == "⚔️ جنگ")
async def war_menu(msg: types.Message):
    p = get_player(msg.from_user.id)
    if not p:
        await msg.answer("❌ ابتدا با /start یک کشور بساز!")
        return
    nations = get_all_nations_list(exclude_id=msg.from_user.id)
    if not nations:
        await msg.answer("⚔️ هیچ کشوری برای حمله وجود ندارد!")
        return
    kb = InlineKeyboardBuilder()
    for n in nations:
        if n["user_id"] not in p["diplomacy"]["allies"]:
            diff = calculate_military_power(p) - calculate_military_power(n)
            status = "💪" if diff > 0 else "⚠️"
            kb.button(text=f"{status} حمله به {n['nation_name']}", callback_data=f"attack_{n['user_id']}")
    kb.adjust(1)
    await msg.answer(f"⚔️ **مرکز فرماندهی**\n\n💪 قدرت: {calculate_military_power(p):,}\n🪖 ارتش: {p['military']['army']:,}\n\nیک هدف انتخاب کن:", reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data.startswith("attack_"))
async def attack_nation(cb: types.CallbackQuery):
    target_id = int(cb.data.replace("attack_", ""))
    attacker = get_player(cb.from_user.id)
    defender = players.get(target_id)
    if not defender or not attacker:
        await cb.answer("خطا!", show_alert=True)
        return
    if target_id in attacker["diplomacy"]["allies"]:
        await cb.answer("نمی‌توانید به متحد حمله کنید!", show_alert=True)
        return
    att_roll = calculate_military_power(attacker) * (0.8 + random.random() * 0.4) * (1 + attacker["stats"]["technology"] / 200)
    def_roll = calculate_military_power(defender) * (0.8 + random.random() * 0.4) * (1 + defender["stats"]["technology"] / 200) * 1.1
    wins = att_roll > def_roll
    att_cas = random.randint(5, 20)
    def_cas = random.randint(5, 20)
    if wins:
        gain = random.randint(5, 20)
        loot = random.randint(100, 500)
        attacker["stats"]["territory"] += gain
        defender["stats"]["territory"] = max(0, defender["stats"]["territory"] - gain)
        attacker["resources"]["gold"] += loot
        defender["resources"]["gold"] = max(0, defender["resources"]["gold"] - loot)
        result = f"⚔️ **پیروزی! 🎉**\n\n🗺️ قلمرو: +{gain}\n🪙 طلا: +{loot}\n📉 تلفات شما: {att_cas}%"
        try: await bot.send_message(target_id, f"⚠ {attacker['nation_name']} حمله کرد و برنده شد!\n🗺️ -{gain} قلمرو | 🪙 -{loot} طلا")
        except: pass
    else:
        result = f"⚔️ **شکست! 😞**\n\nحمله شما شکست خورد.\n📉 تلفات شما: {att_cas}%"
        try: await bot.send_message(target_id, f"🛡️ {attacker['nation_name']} حمله کرد اما شکست خورد! دفاع شما موفق بود!")
        except: pass
    attacker["military"]["army"] = max(10, int(attacker["military"]["army"] * (1 - att_cas/100)))
    defender["military"]["army"] = max(10, int(defender["military"]["army"] * (1 - def_cas/100)))
    attacker["wars"].append({"opponent": defender["nation_name"], "result": "win" if wins else "loss"})
    if target_id not in attacker["diplomacy"]["enemies"]: attacker["diplomacy"]["enemies"].append(target_id)
    if cb.from_user.id not in defender["diplomacy"]["enemies"]: defender["diplomacy"]["enemies"].append(cb.from_user.id)
    await cb.message.answer(result, parse_mode="Markdown")
    await cb.answer()

@dp.message(F.text == "🏛️ سیاست داخلی")
async def internal_politics(msg: types.Message):
    p = get_player(msg.from_user.id)
    if not p:
        await msg.answer("❌ ابتدا با /start یک کشور بساز!")
        return
    kb = InlineKeyboardBuilder()
    kb.button(text="🎭 جشن ملی (+رضایت، -300🪙)", callback_data="policy_festival")
    kb.button(text="⚖️ اصلاحات (+اقتصاد، -200🪙)", callback_data="policy_reform")
    kb.button(text="🤝 انتخابات (+رضایت، -100🪙)", callback_data="policy_election")
    kb.button(text="🔒 سرکوب (-رضایت)", callback_data="policy_suppress")
    kb.adjust(1)
    await msg.answer(f"🏛️ **سیاست داخلی**\n\n😊 رضایت: {p['stats']['happiness']}%\n📈 اقتصاد: {p['stats']['economy']}%\n🪙 طلا: {p['resources']['gold']:,}", reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data.startswith("policy_"))
async def handle_policy(cb: types.CallbackQuery):
    p = get_player(cb.from_user.id)
    policy = cb.data.replace("policy_", "")
    results = {
        "festival": ("🎭 جشن ملی برگزار شد!", {"happiness": 10, "gold": -300}),
        "reform": ("⚖️ اصلاحات انجام شد!", {"economy": 10, "gold": -200}),
        "election": ("🤝 انتخابات برگزار شد!", {"happiness": 20, "gold": -100}),
        "suppress": ("🔒 مخالفان سرکوب شدند!", {"happiness": -15}),
    }
    text, changes = results[policy]
    for key, val in changes.items():
        if key in p["stats"]: p["stats"][key] = max(0, min(100, p["stats"][key] + val))
        elif key in p["resources"]: p["resources"][key] = max(0, p["resources"][key] + val)
    await cb.message.answer(f"✅ {text}", parse_mode="Markdown")
    await cb.answer()

@dp.message(F.text == "💹 اقتصاد")
async def economy_menu(msg: types.Message):
    p = get_player(msg.from_user.id)
    if not p:
        await msg.answer("❌ ابتدا با /start یک کشور بساز!")
        return
    kb = InlineKeyboardBuilder()
    kb.button(text="🏗️ کارخانه (500🪙)", callback_data="build_factory")
    kb.button(text="🌾 مزرعه (300🪙)", callback_data="build_farm")
    kb.button(text="🛢️ چاه نفت (700🪙)", callback_data="build_oil")
    kb.button(text="⚙️ معدن (400🪙)", callback_data="build_mine")
    kb.adjust(2)
    r = p["resources"]
    await msg.answer(f"💹 **اقتصاد**\n\n🪙 طلا: {r['gold']:,}\n🌾 غذا: {r['food']:,}\n🛢️ نفت: {r['oil']:,}\n⚙️ آهن: {r['iron']:,}", reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data.startswith("build_"))
async def build_infrastructure(cb: types.CallbackQuery):
    p = get_player(cb.from_user.id)
    build_type = cb.data.replace("build_", "")
    costs = {
        "factory": ("🏗️ کارخانه", 500, {"economy": 5, "gold": -500}),
        "farm": ("🌾 مزرعه", 300, {"food": 200, "gold": -300}),
        "oil": ("🛢️ چاه نفت", 700, {"oil": 150, "gold": -700}),
        "mine": ("⚙️ معدن", 400, {"iron": 200, "gold": -400}),
    }
    name, cost, changes = costs[build_type]
    if p["resources"]["gold"] < cost:
        await cb.answer(f"❌ طلای کافی ندارید! نیاز: {cost}", show_alert=True)
        return
    for key, val in changes.items():
        if key in p["stats"]: p["stats"][key] = min(100, p["stats"][key] + val)
        elif key in p["resources"]: p["resources"][key] = max(0, p["resources"][key] + val)
    await cb.message.answer(f"✅ **{name} ساخته شد!**\n💰 طلای باقیمانده: {p['resources']['gold']:,}", parse_mode="Markdown")
    await cb.answer()

@dp.message(F.text == "🔬 تحقیق و توسعه")
async def research_menu(msg: types.Message):
    p = get_player(msg.from_user.id)
    if not p:
        await msg.answer("❌ ابتدا با /start یک کشور بساز!")
        return
    kb = InlineKeyboardBuilder()
    kb.button(text="🪖 فناوری نظامی (600🪙)", callback_data="research_military")
    kb.button(text="🏭 فناوری صنعتی (400🪙)", callback_data="research_industry")
    kb.button(text="🌾 کشاورزی پیشرفته (300🪙)", callback_data="research_agriculture")
    kb.button(text="🚀 فضا و موشک (1000🪙)", callback_data="research_space")
    kb.adjust(1)
    await msg.answer(f"🔬 **تحقیق و توسعه**\n\n📊 فناوری: {p['stats']['technology']}%\n🪙 طلا: {p['resources']['gold']:,}", reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data.startswith("research_"))
async def do_research(cb: types.CallbackQuery):
    p = get_player(cb.from_user.id)
    research = cb.data.replace("research_", "")
    researches = {
        "military": ("🪖 فناوری نظامی", 600, "army", 50, 10),
        "industry": ("🏭 فناوری صنعتی", 400, "gold", 200, 5),
        "agriculture": ("🌾 کشاورزی پیشرفته", 300, "food", 300, 3),
        "space": ("🚀 فناوری فضایی", 1000, "airforce", 30, 20),
    }
    name, cost, bonus_key, bonus_val, tech_gain = researches[research]
    if p["resources"]["gold"] < cost:
        await cb.answer(f"❌ نیاز: {cost} طلا", show_alert=True)
        return
    p["resources"]["gold"] -= cost
    p["stats"]["technology"] = min(100, p["stats"]["technology"] + tech_gain)
    if bonus_key in p["military"]: p["military"][bonus_key] += bonus_val
    elif bonus_key in p["resources"]: p["resources"][bonus_key] += bonus_val
    await cb.message.answer(f"🔬 **{name} توسعه یافت!**\n📈 فناوری: +{tech_gain}% → {p['stats']['technology']}%", parse_mode="Markdown")
    await cb.answer()

@dp.message(F.text == "🤜 اتحادیه")
async def alliance_menu(msg: types.Message):
    p = get_player(msg.from_user.id)
    if not p:
        await msg.answer("❌ ابتدا با /start یک کشور بساز!")
        return
    if p["alliance_id"] and p["alliance_id"] in alliances:
        al = alliances[p["alliance_id"]]
        members = [players[uid]["nation_name"] for uid in al["members"] if uid in players]
        kb = InlineKeyboardBuilder()
        kb.button(text="❌ ترک اتحادیه", callback_data="leave_alliance")
        await msg.answer(f"🤜 **اتحادیه: {al['name']}**\n\n👥 اعضا: {len(members)}\n🌍 {', '.join(members)}", reply_markup=kb.as_markup(), parse_mode="Markdown")
    else:
        kb = InlineKeyboardBuilder()
        kb.button(text="🆕 تأسیس اتحادیه", callback_data="create_alliance")
        await msg.answer("🤜 **اتحادیه**\n\nشما عضو هیچ اتحادیه‌ای نیستید.", reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data == "create_alliance")
async def create_alliance_cb(cb: types.CallbackQuery, state: FSMContext):
    await cb.message.answer("🏷️ نام اتحادیه رو بنویس:")
    await state.set_state(AllianceState.name)
    await cb.answer()

@dp.message(AllianceState.name)
async def al_name(msg: types.Message, state: FSMContext):
    p = get_player(msg.from_user.id)
    al_id = f"al_{msg.from_user.id}_{len(alliances)}"
    alliances[al_id] = {"id": al_id, "name": msg.text.strip(), "leader": msg.from_user.id, "members": [msg.from_user.id]}
    p["alliance_id"] = al_id
    await msg.answer(f"🎉 **اتحادیه '{msg.text.strip()}' تأسیس شد!**", parse_mode="Markdown")
    await state.clear()

@dp.message(F.text == "🗺️ نقشه جهان")
async def world_map(msg: types.Message):
    nations = list(players.values())
    if not nations:
        await msg.answer("🌍 هنوز هیچ کشوری وجود ندارد!")
        return
    ranked = sorted(nations, key=lambda n: calculate_military_power(n) + n["stats"]["territory"] * 10, reverse=True)
    text = "🗺️ **نقشه جهان - رتبه‌بندی:**\n\n"
    medals = ["🥇", "🥈", "🥉"] + ["🏅"] * 20
    for i, n in enumerate(ranked[:10]):
        text += f"{medals[i]} **{n['nation_name']}** (@{n['username']})\n  💪 {calculate_military_power(n):,} | 🗺️ {n['stats']['territory']} | 💰 {n['resources']['gold']:,}\n\n"
    await msg.answer(text, parse_mode="Markdown")

@dp.message(Command("help"))
async def cmd_help(msg: types.Message):
    await msg.answer("📖 **راهنمای NationCraft**\n\n🌍 کشور من - آمار و نوبت\n🤝 دیپلماسی - ارتباط با کشورها\n⚔️ جنگ - حمله و دفاع\n🏛️ سیاست داخلی - تصمیمات\n💹 اقتصاد - ساخت زیرساخت\n🔬 تحقیق - ارتقای فناوری\n🤜 اتحادیه - پیمان چندنفره\n🗺️ نقشه جهان - رتبه‌بندی", parse_mode="Markdown")

async def main():
    logger.info("NationCraft Bot starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
