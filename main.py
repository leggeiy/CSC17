import discord, sqlite3
from discord.ext import commands
from discord import app_commands
from config import token

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

# Emojis
burn = "<:burn:1466378042254557344>"
giphy = "<:giphy:1466378821711298744>"
explode = "<:explode:1466379100217151508>"
money_sucks = "<:money_sucks:1466379642293194805>"

@bot.event
async def on_ready():
    # Database setup
    bot.db = sqlite3.connect("defdata.db")
    bot.cur = bot.db.cursor()

    bot.cur.execute("""
    CREATE TABLE IF NOT EXISTS FAQ (
        question TEXT,
        answer TEXT
    )
    """)
    bot.cur.execute("""
    CREATE TABLE IF NOT EXISTS WebDept (
        question TEXT,
        answer TEXT,
        userid INTEGER
    )
    """)
    bot.cur.execute("""
    CREATE TABLE IF NOT EXISTS SalesDept (
        question TEXT,
        answer TEXT,
        userid INTEGER
    )
    """)

    try:
        await bot.tree.sync()
        print("Sync-successful")
    except Exception as e:
        print(f"failed because someone's a dummy, error: {e}")
    print(f"boys, we are in. (as {bot.user})")

# -----------------------------
# VIEW SETUP
# -----------------------------
class FAQView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        db = sqlite3.connect("defdata.db")
        cur = db.cursor()
        cur.execute("SELECT * FROM FAQ")
        questionsFAQ = cur.fetchall()
        db.close()

        for row in questionsFAQ:
            question_text = row[0]
            safe_label = (question_text[:77] + "...") if len(question_text) > 80 else question_text

            button = discord.ui.Button(
                label=safe_label,
                style=discord.ButtonStyle.blurple,
                custom_id=f"faq_{row[0]}"
            )

            async def callback(interaction, q=row):
                await interaction.response.send_message(
                    f"**Q:** {q[0]}\n**A:** {q[1]}",
                    ephemeral=True
                )

            button.callback = callback
            self.add_item(button)

def aa(quest, uid):
    db = sqlite3.connect("defdata.db")
    cur = db.cursor()
    cur.execute("INSERT INTO WebDept (question, answer, userid) VALUES (?, ?, ?)", (quest, 'Not Answered', uid))
    db.commit()
    db.close()

def bb(quest, uid):
    db = sqlite3.connect("defdata.db")
    cur = db.cursor()
    cur.execute("INSERT INTO SalesDept (question, answer, userid) VALUES (?, ?, ?)", (quest, 'Not Answered', uid))
    db.commit()
    db.close()

class ITModal(discord.ui.Modal, title="Ask IT"):
    question = discord.ui.TextInput(
        label="Ask a question to IT",
        placeholder="ask here!",
        required=True,
        max_length=2000
    )
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message("Question Sent! nice!", ephemeral=True)
        aa(quest=self.question.value, uid=interaction.user.id)

class SalesModal(discord.ui.Modal, title="Ask our Staff"):
    question = discord.ui.TextInput(
        label="Ask a question to our Staff",
        placeholder="ask here!",
        required=True,
        max_length=2000
    )
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message("Question Sent! nice!", ephemeral=True)
        bb(quest=self.question.value, uid=interaction.user.id)

class MyView(discord.ui.View):
    @discord.ui.button(label="FAQ!", style=discord.ButtonStyle.primary, emoji=explode)
    async def faq(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            f"Welcome to FAQ, {interaction.user.name}! If your question is missing, feel free to ask our IT or staff by re-doing /need_help!",
            view=FAQView(),
            ephemeral=True
        )

    @discord.ui.button(label="Talk to our IT!", style=discord.ButtonStyle.primary, emoji=money_sucks)
    async def programmers(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ITModal())

    @discord.ui.button(label="Talk with other Staff!", style=discord.ButtonStyle.primary, emoji=burn)
    async def staff(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(SalesModal())

# -----------------------------
# SLASH COMMANDS
# -----------------------------

#AI CODE IM SORRY
@bot.tree.command(name="answer", description="[administrators only!]")
@app_commands.describe(answer="answer to the question", question="the question text")
async def checkrole(interaction: discord.Interaction, question: str, answer: str):
    guild = interaction.guild
    owner = guild.owner

    target_role = discord.utils.find(lambda r: r.name.lower().startswith("c17staff"), guild.roles)

    if target_role is None:
        await interaction.response.send_message(
            "operator error: no role starting with c17staff, please add a role with the c17staff suffix for your customer service staff.",
            ephemeral=True
        )
        return

    if target_role in interaction.user.roles or interaction.user.id == owner.id:
        db = sqlite3.connect("defdata.db")
        cur = db.cursor()

        cur.execute("UPDATE SalesDept SET answer = ? WHERE question = ?", (answer, question))
        if cur.rowcount == 0:
            cur.execute("UPDATE WebDept SET answer = ? WHERE question = ?", (answer, question))

        db.commit()
        db.close()

        await interaction.response.send_message(
            f"Answer recorded for question: {question}\nNew answer: {answer}",
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            f"{interaction.user.name} does not have {target_role.name}. Access denied.",
            ephemeral=True
        )

# Autocomplete for unanswered questions
@checkrole.autocomplete("question")
async def question_autocomplete(interaction: discord.Interaction, current: str):
    db = sqlite3.connect("defdata.db")
    cur = db.cursor()

    # Fetch unanswered SalesDept questions
    cur.execute("SELECT question FROM SalesDept WHERE answer = 'Not Answered'")
    sales_questions = [(row[0], "Sales Department") for row in cur.fetchall()]

    # Fetch unanswered WebDept questions
    cur.execute("SELECT question FROM WebDept WHERE answer = 'Not Answered'")
    web_questions = [(row[0], "Web Department") for row in cur.fetchall()]

    db.close()

    # Combine both lists
    all_questions = sales_questions + web_questions

    # Format as "question (department)"
    formatted = [f"{q} ({dept})" for q, dept in all_questions]

    # Filter by what the user typed
    suggestions = [q for q in formatted if current.lower() in q.lower()]

    # Return up to 25 suggestions
    return [app_commands.Choice(name=q, value=q) for q in suggestions[:25]]

@bot.tree.command(name="send_answers", description="[administrators only!] Send all answered questions to their askers via DM")
async def send_answers(interaction: discord.Interaction):
    guild = interaction.guild
    owner = guild.owner

    # Find the staff role
    target_role = discord.utils.find(lambda r: r.name.lower().startswith("c17staff"), guild.roles)

    if target_role is None:
        await interaction.response.send_message(
            "operator error: no role starting with c17staff, please add a role with the c17staff suffix for your customer service staff.",
            ephemeral=True
        )
        return

    # Check permissions
    if target_role in interaction.user.roles or interaction.user.id == owner.id:
        db = sqlite3.connect("defdata.db")
        cur = db.cursor()

        # Collect answered questions from SalesDept
        cur.execute("SELECT question, answer, userid FROM SalesDept WHERE answer != 'Not Answered'")
        sales_answers = cur.fetchall()

        # Collect answered questions from WebDept
        cur.execute("SELECT question, answer, userid FROM WebDept WHERE answer != 'Not Answered'")
        web_answers = cur.fetchall()

        db.close()

        sent_count = 0
        failed_count = 0

        # Send DMs for SalesDept
        for q, a, uid in sales_answers:
            user = await bot.fetch_user(uid)
            try:
                await user.send(f"Hello! your question has been answered by the Sales Department: ** {q}\n**A:** {a}")
                sent_count += 1
            except discord.Forbidden:
                failed_count += 1

        # Send DMs for WebDept
        for q, a, uid in web_answers:
            user = await bot.fetch_user(uid)
            try:
                await user.send(f"Hello! your question has been answered by the Tech/IT Department: ** {q}\n**A:** {a}")
                sent_count += 1
            except discord.Forbidden:
                failed_count += 1

        await interaction.response.send_message(
            f"✅ Sent {sent_count} answers via DM.\n⚠️ Failed to deliver {failed_count} (users may have DMs disabled).",
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            f"{interaction.user.name} does not have {target_role.name}. Access denied.",
            ephemeral=True
        )


#AI CODE, IM SORRY (is over)

@bot.tree.command(name="about", description="About this bot")
async def about(interaction: discord.Interaction):
    await interaction.response.send_message(
        "bot for a store! made with ❤️ by signality\nwith small help from AI!"
    )

@bot.tree.command(name="need_help", description="Get support (the bot's only purpose in life.)")
async def need_help(interaction: discord.Interaction):
    view = MyView()
    await interaction.response.send_message(
        "Welcome to the Customer Service bot for \n 'Semua Bisa Kamu Beli', powered with CSC17 by signality",
        view=view,
        ephemeral=True
    )

if __name__ == "__main__":
    bot.run(token)
