
import discord
from discord.ext import commands
import sqlite3
import random
import requests
from urllib.parse import quote

# ---------------- BOT AYARLARI ----------------

TOKEN = ""
PREFIX = "!"

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)


# ---------------- VERİTABANI ----------------

def veritabani_olustur():
    db = sqlite3.connect("bot_data.db")

    db.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            description TEXT
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            content TEXT
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS cities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        )
    """)

    db.commit()
    db.close()


# ---------------- BOT BAŞLANGIÇ ----------------

@bot.event
async def on_ready():
    print("------------------------------")
    print("Bot aktif:", bot.user)
    print("Harita botu çalışıyor!")
    print("------------------------------")


# ---------------- HARİTA KOMUTU ----------------

@bot.command(name="harita", aliases=["map"])
async def harita(ctx, *, sehir):

    db = sqlite3.connect("bot_data.db")
    db.execute(
        "INSERT OR IGNORE INTO cities (name) VALUES (?)",
        (sehir,)
    )
    db.commit()
    db.close()

    sehir_linki = quote(sehir)

    link = "https://www.google.com/maps/search/?api=1&query=" + sehir_linki

    embed = discord.Embed(
        title="📍 " + sehir,
        description="İstediğin şehrin haritası hazır!",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="Haritayı aç",
        value=f"[Buraya tıkla]({link})",
        inline=False
    )

    await ctx.send(embed=embed)


# ---------------- HAVA DURUMU ----------------

@bot.command(name="hava", aliases=["weather"])
async def hava(ctx, *, sehir):

    await ctx.send("Hava durumu kontrol ediliyor...")

    try:
        adres = "https://wttr.in/" + quote(sehir) + "?format=3"

        cevap = requests.get(adres, timeout=10)

        if cevap.status_code == 200:
            await ctx.send("🌤️ " + cevap.text)
        else:
            await ctx.send("Hava durumu alınamadı.")

    except requests.exceptions.RequestException:
        await ctx.send("Hava durumu servisine bağlanılamadı.")


# ---------------- GÖREVLER ----------------

@bot.group(name="task", invoke_without_command=True)
async def task(ctx):
    await ctx.send(
        "Kullanım:\n"
        "`!task add görev`\n"
        "`!task list`\n"
        "`!task delete ID`"
    )


@task.command(name="add")
async def task_add(ctx, *, gorev):

    db = sqlite3.connect("bot_data.db")

    db.execute(
        "INSERT INTO tasks (user_id, description) VALUES (?, ?)",
        (ctx.author.id, gorev)
    )

    db.commit()
    db.close()

    await ctx.send("Görev kaydedildi!")


@task.command(name="list")
async def task_list(ctx):

    db = sqlite3.connect("bot_data.db")

    sonuclar = db.execute(
        "SELECT id, description FROM tasks WHERE user_id = ?",
        (ctx.author.id,)
    ).fetchall()

    db.close()

    if len(sonuclar) == 0:
        await ctx.send("Henüz görevin yok.")
        return

    mesaj = "**Görevlerin:**\n"

    for gorev in sonuclar:
        mesaj += str(gorev[0]) + " - " + gorev[1] + "\n"

    await ctx.send(mesaj)


@task.command(name="delete")
async def task_delete(ctx, gorev_id: int):

    db = sqlite3.connect("bot_data.db")

    db.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (gorev_id, ctx.author.id)
    )

    db.commit()
    db.close()

    await ctx.send("Görev silindi.")


# ---------------- NOTLAR ----------------

@bot.command(name="note")
async def note(ctx, *, yazi):

    db = sqlite3.connect("bot_data.db")

    db.execute(
        "INSERT INTO notes (user_id, content) VALUES (?, ?)",
        (ctx.author.id, yazi)
    )

    db.commit()
    db.close()

    await ctx.send("Not kaydedildi!")


@bot.command(name="notes")
async def notes(ctx):

    db = sqlite3.connect("bot_data.db")

    sonuclar = db.execute(
        "SELECT id, content FROM notes WHERE user_id = ?",
        (ctx.author.id,)
    ).fetchall()

    db.close()

    if len(sonuclar) == 0:
        await ctx.send("Henüz notun yok.")
        return

    mesaj = "**Notların:**\n"

    for notum in sonuclar:
        mesaj += str(notum[0]) + " - " + notum[1] + "\n"

    await ctx.send(mesaj)


@bot.command(name="note_delete")
async def note_delete(ctx, not_id: int):

    db = sqlite3.connect("bot_data.db")

    db.execute(
        "DELETE FROM notes WHERE id = ? AND user_id = ?",
        (not_id, ctx.author.id)
    )

    db.commit()
    db.close()

    await ctx.send("Not silindi.")


# ---------------- HESAP MAKİNESİ ----------------

@bot.command(name="calc", aliases=["hesapla"])
async def calc(ctx, sayi1: float, islem, sayi2: float):

    if islem == "+":
        sonuc = sayi1 + sayi2

    elif islem == "-":
        sonuc = sayi1 - sayi2

    elif islem == "*":
        sonuc = sayi1 * sayi2

    elif islem == "/":
        if sayi2 == 0:
            await ctx.send("Sıfıra bölme yapılamaz.")
            return

        sonuc = sayi1 / sayi2

    else:
        await ctx.send("Geçersiz işlem. + - * / kullan.")
        return

    await ctx.send("Sonuç: " + str(sonuc))


# ---------------- RASTGELE SAYI ----------------

@bot.command(name="random")
async def random_number(ctx, minimum: int, maximum: int):

    if minimum > maximum:
        await ctx.send("İlk sayı ikinci sayıdan büyük olamaz.")
        return

    sayi = random.randint(minimum, maximum)

    await ctx.send("🎲 Rastgele sayı: " + str(sayi))


# ---------------- KULLANICI BİLGİSİ ----------------

@bot.command(name="userinfo")
async def userinfo(ctx):

    uye = ctx.author

    embed = discord.Embed(
        title="Kullanıcı Bilgileri",
        color=discord.Color.green()
    )

    embed.add_field(name="Kullanıcı", value=str(uye))
    embed.add_field(name="ID", value=str(uye.id))

    embed.set_thumbnail(url=uye.display_avatar.url)

    await ctx.send(embed=embed)


# ---------------- SUNUCU BİLGİSİ ----------------

@bot.command(name="serverinfo")
async def serverinfo(ctx):

    sunucu = ctx.guild

    embed = discord.Embed(
        title="Sunucu Bilgileri",
        color=discord.Color.gold()
    )

    embed.add_field(name="Sunucu", value=sunucu.name)
    embed.add_field(name="Üye sayısı", value=str(sunucu.member_count))
    embed.add_field(name="Sunucu ID", value=str(sunucu.id))

    await ctx.send(embed=embed)


# ---------------- PING ----------------

@bot.command(name="ping")
async def ping(ctx):

    gecikme = round(bot.latency * 1000)

    await ctx.send("Pong! " + str(gecikme) + " ms")


# ---------------- BAŞLAT ----------------

@bot.command(name="start")
async def start(ctx):

    await ctx.send("Bot aktif! Komutlar için !help yaz.")


# ---------------- YARDIM ----------------

@bot.command(name="help", aliases=["yardim", "yardım"])
async def help_command(ctx):

    embed = discord.Embed(
        title="Bot Komutları",
        color=discord.Color.blurple()
    )

    embed.add_field(
        name="Harita",
        value="`!harita Uşak`",
        inline=False
    )

    embed.add_field(
        name="Hava Durumu",
        value="`!hava Uşak`",
        inline=False
    )

    embed.add_field(
        name="Görevler",
        value="`!task add Ödev yap`\n"
              "`!task list`\n"
              "`!task delete ID`",
        inline=False
    )

    embed.add_field(
        name="Notlar",
        value="`!note Notum`\n"
              "`!notes`\n"
              "`!note_delete ID`",
        inline=False
    )

    embed.add_field(
        name="Hesap Makinesi",
        value="`!calc 10 + 5`",
        inline=False
    )

    embed.add_field(
        name="Diğer",
        value="`!random 1 100`\n"
              "`!userinfo`\n"
              "`!serverinfo`\n"
              "`!ping`\n"
              "`!start`",
        inline=False
    )

    await ctx.send(embed=embed)


# ---------------- HATA KONTROLÜ ----------------

@bot.event
async def on_command_error(ctx, error):

    if isinstance(error, commands.CommandNotFound):
        return

    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("Eksik bilgi girdin. !help yaz.")

    elif isinstance(error, commands.BadArgument):
        await ctx.send("Girdiğin bilgiler hatalı.")

    else:
        print("Hata:", error)
        await ctx.send("Bir hata oluştu. Terminali kontrol et.")


# ---------------- BOTU ÇALIŞTIR ----------------

if __name__ == "__main__":

    veritabani_olustur()

    if TOKEN == "BURAYA_BOT_TOKENINI_YAZ":
        print("")

    else:
        bot.run(TOKEN)
