import disnake
from disnake.ext import commands

class CMDusers(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        print("Cog CMDusers готов к работе!")

    @commands.command()
    async def profile(self, ctx):
        await ctx.reply("Ты оборался!")

def setup(bot):
    bot.add_cog(CMDusers(bot))
