import os
import disnake
from dotenv import load_dotenv
from disnake.ext import commands

load_dotenv()

bot = commands.Bot(command_prefix="!", help_command = None, intents = disnake.Intents.all(), test_guilds=[1421486317535100940])
token = os.getenv('DISCORD_TOKEN')

@bot.event
async def on_ready():
    print(f"Bot {bot.user} is ready!")
    print("Загруженные команды:", [c.name for c in bot.commands])

@bot.command()
@commands.is_owner()
async def load(ctx, extension):
    try:
        bot.load_extension(f"cogs.{extension}")
        await ctx.send(f"✅ Cog `{extension}` загружен.")
    except Exception as e:
        await ctx.send(f"❌ Ошибка загрузки `{extension}`: ```{e}```")

@bot.command()
@commands.is_owner()
async def unload(ctx, extension):
    try:
        bot.unload_extension(f"cogs.{extension}")
        await ctx.send(f"✅ Cog `{extension}` выгружен.")
    except Exception as e:
        await ctx.send(f"❌ Ошибка выгрузки `{extension}`: ```{e}```")

@bot.command()
@commands.is_owner()
async def reload(ctx, extension):
    try:
        bot.reload_extension(f"cogs.{extension}")
        await ctx.send(f"✅ Cog `{extension}` перезагружен.")
    except Exception as e:
        await ctx.send(f"❌ Ошибка перезагрузки `{extension}`: ```{e}```")



# Сначала грузим main.py
bot.load_extension("cogs.main")

# Затем всё остальное
for filename in os.listdir("cogs"):
    if filename.endswith(".py") and filename not in ("__init__.py", "main.py"):
        bot.load_extension(f"cogs.{filename[:-3]}")



bot.run(token)
