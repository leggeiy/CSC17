import discord
from discord.ext import commands
from config import token
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

@bot.command()
async def listemojis(ctx):
    # Get all emojis from the server where the command was run
    emojis = ctx.guild.emojis
    
    # Print them out with name and ID
    if emojis:
        response = "Here are the emojis in this server:\n"
        for emoji in emojis:
            response += f"{emoji} — name: `{emoji.name}`, ID: `{emoji.id}`\n"
        await ctx.send(response)
    else:
        await ctx.send("This server has no custom emojis.")

bot.run(token)
