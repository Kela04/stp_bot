import disnake
from disnake.ext import commands

class Dropdown(disnake.ui.StringSelect):
    def __init__(self):
        options = [
            disnake.SelectOption(label="Burger", description="Дороже родины!", emoji="🍔"),
            disnake.SelectOption(label="Sushi", description="Подается после букакэ!", emoji="🍣"),
            disnake.SelectOption(label="Pizza", description="Только жульен!", emoji="🍕")
        ]

        super().__init__(
            placeholder="MENU",
            min_values=1,
            max_values=2,
            options=options
        )

    async def callback(self, inter: disnake.MessageInteraction):
        await inter.response.send_message(f"Вы заказали {self.values[0]}. Ожидайте доставки")


class DropdownView(disnake.ui.View):
    def __init__(self):
        super().__init__()
        self.add_item(Dropdown())


class FoodOrder(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def order(self, ctx):
        await ctx.send("Выберите еду:", view=DropdownView())


def setup(bot):
    bot.add_cog(FoodOrder(bot))
