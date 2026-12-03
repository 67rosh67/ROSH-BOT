
import discord
from discord.ext import commands
from discord import app_commands
import sqlite3

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

db = sqlite3.connect("rosh.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    coins INTEGER DEFAULT 0,
    messages INTEGER DEFAULT 0
)
""")
db.commit()


def get_user(user_id):
    cursor.execute(
        "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
        (user_id,)
    )
    db.commit()
    cursor.execute(
        "SELECT coins, messages FROM users WHERE user_id = ?",
        (user_id,)
    )
    return cursor.fetchone()


@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"ROSH BOT ONLINE: {bot.user}")


@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return

    coins, messages = get_user(message.author.id)
    messages += 1

    if messages % 50 == 0:
        coins += 10
        await message.channel.send(
            f"مبروك {message.author.mention}! حصلت على 10 عملات "
            f"من ROSH. رصيدك الآن: {coins}"
        )

    cursor.execute(
        "UPDATE users SET coins = ?, messages = ? WHERE user_id = ?",
        (coins, messages, message.author.id)
    )
    db.commit()


@bot.tree.command(name="balance", description="عرض رصيدك")
async def balance(interaction: discord.Interaction):
    coins, messages = get_user(interaction.user.id)
    await interaction.response.send_message(
        f"رصيدك: **{coins}** عملة\n"
        f"عدد رسائلك: **{messages}**",
        ephemeral=True
    )


@bot.tree.command(name="addcoins", description="إضافة عملات لعضو")
@app_commands.checks.has_permissions(administrator=True)
async def addcoins(
    interaction: discord.Interaction,
    member: discord.Member,
    amount: app_commands.Range[int, 1, 1000000]
):
    coins, messages = get_user(member.id)
    coins += amount
    cursor.execute(
        "UPDATE users SET coins = ? WHERE user_id = ?",
        (coins, member.id)
    )
    db.commit()
    await interaction.response.send_message(
        f"تمت إضافة {amount} عملة إلى {member.mention}. رصيده: {coins}"
    )


@bot.tree.command(name="removecoins", description="سحب عملات من عضو")
@app_commands.checks.has_permissions(administrator=True)
async def removecoins(
    interaction: discord.Interaction,
    member: discord.Member,
    amount: app_commands.Range[int, 1, 1000000]
):
    coins, messages = get_user(member.id)
    coins = max(0, coins - amount)
    cursor.execute(
        "UPDATE users SET coins = ? WHERE user_id = ?",
        (coins, member.id)
    )
    db.commit()
    await interaction.response.send_message(
        f"تم سحب العملات من {member.mention}. رصيده: {coins}"
    )


@bot.tree.command(name="leaderboard", description="قائمة أغنى الأعضاء")
async def leaderboard(interaction: discord.Interaction):
    cursor.execute(
        "SELECT user_id, coins FROM users ORDER BY coins DESC LIMIT 10"
    )
    rows = cursor.fetchall()

    if not rows:
        await interaction.response.send_message("لا توجد أرصدة حتى الآن.")
        return

    result = []
    for i, (user_id, coins) in enumerate(rows, 1):
        result.append(f"**{i}.** <@{user_id}> — {coins} عملة")

    await interaction.response.send_message(
        "قائمة أغنى أعضاء ROSH:\n" + "\n".join(result)
    )


@bot.tree.error
async def on_app_command_error(interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        message = "هذا الأمر مخصص للإدارة فقط."
    else:
        message = "حدث خطأ أثناء تنفيذ الأمر."

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


import os
TOKEN = os.environ.get("DISCORD_TOKEN")

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is missing")

bot.run(TOKEN)
