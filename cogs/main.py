# cogs/user_cmd.py

import disnake
from disnake.ext import commands
import json
import re


with open("censored_words.json", "r", encoding="utf-8") as f:
    CENSORED_WORDS = json.load(f)["words"]
auto_role_store = {}
ping_role_store = {}
mute_role_store = {}
voice_channel_links = {}  # guild.id -> URL

class UserCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"Cog UserCommands готов к работе!")

    @commands.Cog.listener()
    async def on_member_join(self, member: disnake.Member):
        guild = member.guild
        role_id = auto_role_store.get(guild.id)
        channel = member.guild.system_channel

        embed = disnake.Embed(
            title="Новый участник!",
            description=f"{member.name}",
            color=0xffffff
        )
        if channel:
            await channel.send(embed=embed)

        if role_id is None:
            return

        role = guild.get_role(role_id)
        if role is None:
            auto_role_store.pop(guild.id, None)
            return

        if guild.me.guild_permissions.manage_roles and role < guild.me.top_role:
            try:
                await member.add_roles(role, reason="Авто-роль при входе")
            except (disnake.Forbidden, disnake.HTTPException):
                pass

    @commands.Cog.listener()
    async def on_message(self, message: disnake.Message):
        if message.author.bot:
            return

        text = message.content.lower()

        # Удаляем символы которые используются для обхода фильтра
        cleaned = re.sub(r"[^а-яa-z0-9]+", "", text)

        for bad in CENSORED_WORDS:
            if bad in cleaned:
                try:
                    await message.delete()
                    await message.channel.send(
                        f"{message.author.mention}, избегайте нецензурной лексики!",
                        delete_after=5
                    )
                except disnake.Forbidden:
                    pass
                return

    @commands.command(name="set_system_channel")
    @commands.has_guild_permissions(manage_guild=True)
    async def set_system_channel(self, ctx, channel: disnake.TextChannel):
        if not ctx.guild.me.guild_permissions.manage_guild:
            await ctx.send("У бота недостаточно прав (требуется 'Управление сервером').")
            return
        try:
            await ctx.guild.edit(system_channel=channel)
            await ctx.send(f"Системный канал успешно изменён на {channel.mention}.")
        except disnake.Forbidden:
            await ctx.send("Не удалось изменить системный канал. Проверьте права бота.")
        except Exception as e:
            await ctx.send(f"Произошла ошибка: {e}")

    @commands.command(name="setautorole")
    @commands.has_guild_permissions(manage_roles=True)
    async def set_auto_role(self, ctx, role: disnake.Role):
        auto_role_store[ctx.guild.id] = role.id
        await ctx.send(f"Авто-роль установлена: {role.mention}. Новые участники будут получать её при входе.")

    @commands.command(name="setpingrole")
    @commands.has_guild_permissions(manage_roles=True)
    async def set_ping_role(self, ctx, role: disnake.Role):
        from .main import ping_role_store

        ping_role_store[ctx.guild.id] = role.id
        await ctx.send(f"🔔 Роль для пинга при опросе установлена: {role.mention}")

    @commands.command(name="createmuterole")
    @commands.has_guild_permissions(manage_roles=True)
    async def create_mute_role(self, ctx):
        guild = ctx.guild

        # Проверяем, не создана ли уже роль
        for role in guild.roles:
            if role.name.lower() == "muted":
                await ctx.send(f"❌ Роль **Muted** уже существует: {role.mention}\n"
                               f"Если хотите использовать её — выполните: `!setmuterole @Muted`")
                return

        # Проверяем права бота
        if not guild.me.guild_permissions.manage_roles:
            await ctx.send("❌ У меня нет прав на создание ролей!")
            return

        try:
            # Создаём роль
            mute_role = await guild.create_role(
                name="Muted",
                permissions=disnake.Permissions(send_messages=False, speak=False),
                reason="Создание роли для мута"
            )

            # Ограничиваем отправку сообщений в каждом канале
            for channel in guild.channels:
                try:
                    await channel.set_permissions(mute_role, send_messages=False, speak=False)
                except disnake.Forbidden:
                    pass  # Некоторые каналы могут быть недоступны — игнорируем
                except disnake.HTTPException:
                    pass

            # Сохраняем роль в конфиг
            mute_role_store[guild.id] = mute_role.id

            await ctx.send(
                f"✅ Роль **Muted** успешно создана и назначена для мута!\n"
                f"Используемая роль: {mute_role.mention}"
            )

        except Exception as e:
            await ctx.send(f"❌ Ошибка при создании роли: `{e}`")

    @commands.command(name="setmuterole")
    @commands.has_guild_permissions(manage_roles=True)
    async def set_mute_role(self, ctx, role: disnake.Role):
        if role >= ctx.guild.me.top_role:
            await ctx.send("❌ Я не могу управлять этой ролью — она выше моей!")
            return

        mute_role_store[ctx.guild.id] = role.id
        await ctx.send(f"🔇 Роль мута успешно установлена: {role.mention}")

    @commands.command(name="setvoicechannel")
    @commands.has_guild_permissions(manage_channels=True)
    async def set_voice_channel(self, ctx, link: str):

        # Разрешённые форматы:
        valid_prefixes = [
            "https://discord.gg/",
            "http://discord.gg/",
            "https://www.discord.gg/",
            "https://discord.com/invite/",
        ]

        voice_channel_links[ctx.guild.id] = link
        await ctx.send(f"✅ Ссылка на голосовой канал сохранена:\n{link}")

    @commands.command()
    @commands.has_guild_permissions(kick_members=True)
    async def kick(self, ctx, member: disnake.Member, *, reason="Нарушение правил"):
        await member.kick(reason=reason)
        await ctx.send(f"Модератор {ctx.author.mention} выгнал {member.mention}", delete_after=120)
        await ctx.message.delete()

    @commands.command()
    @commands.has_guild_permissions(ban_members=True)
    async def ban(self, ctx, member: disnake.Member, *, reason="Нарушение правил"):
        await member.ban(reason=reason)
        await ctx.send(f"Модератор {ctx.author.mention} отправил в Азкабан {member.mention}", delete_after=120)
        await ctx.message.delete()

    @commands.command(name="mute")
    @commands.has_guild_permissions(manage_roles=True)
    async def mute(self, ctx, member: disnake.Member, *, reason="Не указана"):
        if not ctx.guild.me.guild_permissions.manage_roles:
            await ctx.send("❌ У меня нет прав для управления ролями!")
            return

        role_id = mute_role_store.get(ctx.guild.id)

        if role_id is None:
            await ctx.send("❌ Вы не указали роль мута!\nИспользуйте: `!setmuterole @роль`")
            return

        role = ctx.guild.get_role(role_id)
        if role is None:
            await ctx.send("❌ Указанная роль мута не существует!")
            mute_role_store.pop(ctx.guild.id, None)
            return

        if role in member.roles:
            await ctx.send(f"❌ {member.mention} уже имеет мут!")
            return

        if ctx.author.top_role.position <= member.top_role.position:
            await ctx.send("❌ Вы не можете замутить этого пользователя!")
            return

        if ctx.guild.me.top_role.position <= role.position:
            await ctx.send("❌ Моя роль должна быть выше роли мута!")
            return

        try:
            await member.add_roles(role, reason=reason)
            embed = disnake.Embed(
                title="🔇 Пользователь замьючен!",
                description=f"**Пользователь:** {member.mention}\n"
                            f"**Причина:** {reason}\n"
                            f"**Модератор:** {ctx.author.mention}",
                color=0xff0000,
                timestamp=ctx.message.created_at
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            channel = ctx.guild.system_channel or ctx.channel
            await channel.send(embed=embed)
            await ctx.send(f"✅ {member.mention} успешно замьючен!", delete_after=5)
        except disnake.Forbidden:
            await ctx.send("❌ Недостаточно прав для выдачи мута!")
        except disnake.HTTPException:
            await ctx.send("❌ Произошла ошибка при выдаче мута!")

    @commands.command(name="unmute")
    @commands.has_guild_permissions(manage_roles=True)
    async def unmute(self, ctx, member: disnake.Member, *, reason="Не указана"):
        if not ctx.guild.me.guild_permissions.manage_roles:
            await ctx.send("❌ У меня нет прав для управления ролями!")
            return

        role_id = mute_role_store.get(ctx.guild.id)

        if role_id is None:
            await ctx.send("❌ Вы не указали роль мута!\nИспользуйте: `!setmuterole @роль`")
            return

        role = ctx.guild.get_role(role_id)
        if role is None:
            await ctx.send("❌ Указанная роль мута не существует!")
            mute_role_store.pop(ctx.guild.id, None)
            return

        if role not in member.roles:
            await ctx.send(f"❌ {member.mention} не имеет мута!")
            return

        if ctx.author.top_role.position <= member.top_role.position:
            await ctx.send("❌ Вы не можете размутить этого пользователя!")
            return

        if ctx.guild.me.top_role.position <= role.position:
            await ctx.send("❌ Моя роль должна быть выше роли мута!")
            return

        try:
            await member.remove_roles(role, reason=reason)
            embed = disnake.Embed(
                title="🔊 Пользователь размьючен!",
                description=f"**Пользователь:** {member.mention}\n"
                            f"**Причина:** {reason}\n"
                            f"**Модератор:** {ctx.author.mention}",
                color=0x00ff00,
                timestamp=ctx.message.created_at
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            channel = ctx.guild.system_channel or ctx.channel
            await channel.send(embed=embed)
            await ctx.send(f"✅ {member.mention} успешно размьючен!", delete_after=5)
        except disnake.Forbidden:
            await ctx.send("❌ Недостаточно прав для снятия мута!")
        except disnake.HTTPException:
            await ctx.send("❌ Произошла ошибка при снятии мута!")

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send(f"{ctx.author} у вас недостаточно прав для выполнения данной команды")
        elif isinstance(error, commands.UserInputError):
            await ctx.send(embed=disnake.Embed(
                description=f"Правильное использование команды: `{ctx.prefix}{ctx.command.name}`"
            ))

def setup(bot: commands.Bot):
    bot.add_cog(UserCommands(bot))