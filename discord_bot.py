# Discord Bot for CokeCounter with Message Queuing
# Run this on your laptop - processes all messages sent while offline

import discord
from discord.ext import commands
import mysql.connector as mysql
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
import os

from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

# Database setup
def get_db_connection():
    return mysql.connect(
        host="localhost",
        user="cokeUser",
        password="cokePassword69420",
        database="coke_counter"
    )

@dataclass
class Coke:
    coke_type: str
    quantity: int
    coke_price: int

def add_coke(coke: Coke, timestamp=None):
    db = get_db_connection()
    cursor = db.cursor()
    
    if timestamp:
        sql = "INSERT INTO coke_consumption (coke_type, quantity, coke_price, timestamp) VALUES (%s, %s, %s, %s)"
        val = (coke.coke_type, coke.quantity, coke.coke_price, timestamp)
    else:
        sql = "INSERT INTO coke_consumption (coke_type, quantity, coke_price) VALUES (%s, %s, %s)"
        val = (coke.coke_type, coke.quantity, coke.coke_price)
    
    cursor.execute(sql, val)
    db.commit()
    cursor.close()
    db.close()

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Store last processed message ID
MESSAGE_TRACKER_FILE = 'last_message_id.txt'
CHANNEL_ID = None  # Will be set to the channel where bot is used

def get_last_processed_message_id():
    if os.path.exists(MESSAGE_TRACKER_FILE):
        with open(MESSAGE_TRACKER_FILE, 'r') as f:
            return int(f.read().strip())
    return None

def save_last_processed_message_id(message_id):
    with open(MESSAGE_TRACKER_FILE, 'w') as f:
        f.write(str(message_id))

@bot.event
async def on_ready():
    print(f'🤖 {bot.user} is online and ready!')
    print(f'Connected to {len(bot.guilds)} server(s)')
    
    # Process any queued messages from when bot was offline
    await process_queued_messages()

async def process_queued_messages():
    """Process all messages sent while the bot was offline"""
    global CHANNEL_ID
    
    last_id = get_last_processed_message_id()
    
    for guild in bot.guilds:
        for channel in guild.text_channels:
            try:
                # Check messages in this channel
                messages = []
                async for message in channel.history(limit=100, after=discord.Object(id=last_id) if last_id else None):
                    if message.author.bot:
                        continue
                    if message.content.startswith('!coke '):
                        messages.append(message)
                
                # Process oldest first
                messages.reverse()
                
                for message in messages:
                    await process_coke_message(message, queued=True)
                    save_last_processed_message_id(message.id)
                    CHANNEL_ID = channel.id
                    
            except discord.errors.Forbidden:
                continue
    
    if messages:
        print(f"✅ Processed {len(messages)} queued messages")

async def process_coke_message(message, queued=False):
    """Process a coke addition message"""
    try:
        parts = message.content.split()
        if len(parts) != 4:  # !coke type quantity price
            if not queued:
                await message.channel.send(f"❌ Format: `!coke <type> <ml> <price>`\nExample: `!coke reg 300 40`")
            return
        
        coke_type = parts[1]
        quantity = int(parts[2])
        price = int(parts[3])
        
        coke_type_map = {
            'reg': 'Reg',
            'regular': 'Reg',
            'diet': 'Diet',
            'zero': 'Zero'
        }
        
        coke_type_clean = coke_type_map.get(coke_type.lower())
        
        if not coke_type_clean:
            if not queued:
                await message.channel.send("❌ Type must be: reg, diet, or zero")
            return
        
        coke = Coke(coke_type=coke_type_clean, quantity=quantity, coke_price=price)
        # Use the message timestamp as the coke consumption timestamp
        add_coke(coke, timestamp=message.created_at)
        
        emoji = "🔄" if queued else "✅"
        await message.add_reaction(emoji)
        
        if not queued:
            await message.channel.send(
                f"✅ Added: {coke_type_clean} Coke\n"
                f"   {quantity}ml for ₹{price}\n"
                f"   Time: {message.created_at.strftime('%Y-%m-%d %H:%M:%S')}"
            )
        
    except ValueError:
        if not queued:
            await message.channel.send("❌ Quantity and price must be numbers!")
    except Exception as e:
        if not queued:
            await message.channel.send(f"❌ Error: {str(e)}")

@bot.event
async def on_message(message):
    global CHANNEL_ID
    
    if message.author.bot:
        return
    
    # Track the channel being used
    if message.content.startswith('!'):
        CHANNEL_ID = message.channel.id
    
    # Process !coke commands with timestamp
    if message.content.startswith('!coke '):
        await process_coke_message(message, queued=False)
        save_last_processed_message_id(message.id)
    
    # Process other commands
    await bot.process_commands(message)

@bot.command(name='today')
async def stats_today(ctx):
    """Get today's coke stats"""
    db = get_db_connection()
    cursor = db.cursor()
    
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    cursor.execute(
        "SELECT COUNT(*), SUM(quantity), SUM(coke_price) FROM coke_consumption WHERE timestamp >= %s",
        (today,)
    )
    result = cursor.fetchone()
    
    count = result[0] or 0
    total_ml = result[1] or 0
    total_spent = result[2] or 0
    
    embed = discord.Embed(title="📊 Today's Stats", color=0xff0000)
    embed.add_field(name="Cokes", value=str(count), inline=True)
    embed.add_field(name="Volume", value=f"{total_ml}ml", inline=True)
    embed.add_field(name="Spent", value=f"₹{total_spent}", inline=True)
    
    await ctx.send(embed=embed)
    cursor.close()
    db.close()

@bot.command(name='week')
async def stats_week(ctx):
    """Get weekly coke stats (last 7 days)"""
    db = get_db_connection()
    cursor = db.cursor()
    
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = today - timedelta(days=7)
    
    cursor.execute(
        "SELECT COUNT(*), SUM(quantity), SUM(coke_price) FROM coke_consumption WHERE timestamp >= %s",
        (week_ago,)
    )
    result = cursor.fetchone()
    
    count = result[0] or 0
    total_ml = result[1] or 0
    total_spent = result[2] or 0
    
    embed = discord.Embed(title="📊 Weekly Stats (Last 7 Days)", color=0x00ff00)
    embed.add_field(name="Cokes", value=str(count), inline=True)
    embed.add_field(name="Volume", value=f"{total_ml}ml ({total_ml/1000:.2f}L)", inline=True)
    embed.add_field(name="Spent", value=f"₹{total_spent}", inline=True)
    
    await ctx.send(embed=embed)
    cursor.close()
    db.close()

@bot.command(name='month')
async def stats_month(ctx):
    """Get monthly coke stats (current month)"""
    db = get_db_connection()
    cursor = db.cursor()
    
    today = datetime.now()
    month_start = datetime(today.year, today.month, 1)
    
    cursor.execute(
        "SELECT COUNT(*), SUM(quantity), SUM(coke_price) FROM coke_consumption WHERE timestamp >= %s",
        (month_start,)
    )
    result = cursor.fetchone()
    
    count = result[0] or 0
    total_ml = result[1] or 0
    total_spent = result[2] or 0
    
    embed = discord.Embed(
        title=f"📊 Monthly Stats ({today.strftime('%B %Y')})", 
        color=0x0099ff
    )
    embed.add_field(name="Cokes", value=str(count), inline=True)
    embed.add_field(name="Volume", value=f"{total_ml}ml ({total_ml/1000:.2f}L)", inline=True)
    embed.add_field(name="Spent", value=f"₹{total_spent}", inline=True)
    
    await ctx.send(embed=embed)
    cursor.close()
    db.close()

@bot.command(name='breakdown')
async def breakdown(ctx, period: str = 'month'):
    """Get breakdown by coke type. Usage: !breakdown [week/month/year/all]"""
    db = get_db_connection()
    cursor = db.cursor()
    
    today = datetime.now()
    
    # Determine time period
    if period.lower() == 'week':
        start_date = today.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=7)
        title = "📊 Breakdown (Last 7 Days)"
        color = 0x00ff00
    elif period.lower() == 'month':
        start_date = datetime(today.year, today.month, 1)
        title = f"📊 Breakdown ({today.strftime('%B %Y')})"
        color = 0xff6600
    elif period.lower() == 'year':
        start_date = datetime(today.year, 1, 1)
        title = f"📊 Breakdown ({today.year})"
        color = 0x0099ff
    elif period.lower() == 'all':
        start_date = None
        title = "📊 All-Time Breakdown"
        color = 0xff00ff
    else:
        await ctx.send("❌ Usage: `!breakdown [week/month/year/all]`")
        cursor.close()
        db.close()
        return
    
    embed = discord.Embed(title=title, color=color)
    
    for coke_type in ['Reg', 'Diet', 'Zero']:
        if start_date:
            cursor.execute(
                """SELECT COUNT(*), SUM(quantity), SUM(coke_price) 
                   FROM coke_consumption 
                   WHERE timestamp >= %s AND coke_type = %s""",
                (start_date, coke_type)
            )
        else:
            cursor.execute(
                """SELECT COUNT(*), SUM(quantity), SUM(coke_price) 
                   FROM coke_consumption 
                   WHERE coke_type = %s""",
                (coke_type,)
            )
        result = cursor.fetchone()
        count = result[0] or 0
        total_ml = result[1] or 0
        total_spent = result[2] or 0
        
        embed.add_field(
            name=f"{coke_type} Coke",
            value=f"{count} cokes • {total_ml}ml ({total_ml/1000:.2f}L) • ₹{total_spent}",
            inline=False
        )
    
    await ctx.send(embed=embed)
    cursor.close()
    db.close()

@bot.command(name='year')
async def stats_year(ctx):
    """Get annual coke stats (current year)"""
    db = get_db_connection()
    cursor = db.cursor()
    
    today = datetime.now()
    year_start = datetime(today.year, 1, 1)
    
    cursor.execute(
        "SELECT COUNT(*), SUM(quantity), SUM(coke_price) FROM coke_consumption WHERE timestamp >= %s",
        (year_start,)
    )
    result = cursor.fetchone()
    
    count = result[0] or 0
    total_ml = result[1] or 0
    total_spent = result[2] or 0
    
    embed = discord.Embed(
        title=f"📊 Annual Stats ({today.year})", 
        color=0x9900ff
    )
    embed.add_field(name="Cokes", value=str(count), inline=True)
    embed.add_field(name="Volume", value=f"{total_ml}ml ({total_ml/1000:.2f}L)", inline=True)
    embed.add_field(name="Spent", value=f"₹{total_spent}", inline=True)
    
    # Monthly breakdown
    monthly_data = []
    for month in range(1, today.month + 1):
        month_start = datetime(today.year, month, 1)
        if month == 12:
            month_end = datetime(today.year + 1, 1, 1)
        else:
            month_end = datetime(today.year, month + 1, 1)
        
        cursor.execute(
            "SELECT COUNT(*), SUM(coke_price) FROM coke_consumption WHERE timestamp >= %s AND timestamp < %s",
            (month_start, month_end)
        )
        month_result = cursor.fetchone()
        month_count = month_result[0] or 0
        month_spent = month_result[1] or 0
        
        month_name = month_start.strftime('%b')
        monthly_data.append(f"{month_name}: {month_count} cokes, ₹{month_spent}")
    
    if monthly_data:
        embed.add_field(name="Monthly Breakdown", value="\n".join(monthly_data), inline=False)
    
    await ctx.send(embed=embed)
    cursor.close()
    db.close()

@bot.command(name='all')
async def stats_all(ctx):
    """Get all-time statistics"""
    db = get_db_connection()
    cursor = db.cursor()
    
    cursor.execute("SELECT COUNT(*), SUM(quantity), SUM(coke_price) FROM coke_consumption")
    result = cursor.fetchone()
    
    count = result[0] or 0
    total_ml = result[1] or 0
    total_spent = result[2] or 0
    
    # Get first and last entry dates
    cursor.execute("SELECT MIN(timestamp), MAX(timestamp) FROM coke_consumption")
    dates = cursor.fetchone()
    first_date = dates[0].strftime('%Y-%m-%d') if dates[0] else 'N/A'
    last_date = dates[1].strftime('%Y-%m-%d') if dates[1] else 'N/A'
    
    embed = discord.Embed(
        title="📊 All-Time Statistics", 
        color=0xff0000
    )
    embed.add_field(name="Total Cokes", value=str(count), inline=True)
    embed.add_field(name="Total Volume", value=f"{total_ml}ml ({total_ml/1000:.2f}L)", inline=True)
    embed.add_field(name="Total Spent", value=f"₹{total_spent}", inline=True)
    embed.add_field(name="First Entry", value=first_date, inline=True)
    embed.add_field(name="Last Entry", value=last_date, inline=True)
    
    if count > 0:
        avg_per_day = count / max(1, (datetime.now() - dates[0]).days) if dates[0] else 0
        embed.add_field(name="Avg per Day", value=f"{avg_per_day:.2f}", inline=True)
    
    await ctx.send(embed=embed)
    cursor.close()
    db.close()

@bot.command(name='help_coke')
async def help_coke(ctx):
    """Show all available commands"""
    embed = discord.Embed(
        title="🥤 CokeCounter Bot Commands",
        description="Track your coke addiction! Messages sent while bot is offline will be processed when it comes back online.",
        color=0xff0000
    )
    
    embed.add_field(
        name="📝 Add Coke",
        value="`!coke <type> <ml> <price>`\nExample: `!coke reg 300 40`\nTypes: reg, diet, zero",
        inline=False
    )
    
    embed.add_field(
        name="📊 View Stats",
        value=(
            "`!today` - Today's stats\n"
            "`!week` - Last 7 days\n"
            "`!month` - Current month\n"
            "`!year` - Current year with monthly breakdown\n"
            "`!all` - All-time statistics"
        ),
        inline=False
    )
    
    embed.add_field(
        name="🔍 Breakdown by Type",
        value=(
            "`!breakdown` - Current month (default)\n"
            "`!breakdown week` - Last 7 days\n"
            "`!breakdown month` - Current month\n"
            "`!breakdown year` - Current year\n"
            "`!breakdown all` - All-time"
        ),
        inline=False
    )
    
    await ctx.send(embed=embed)

# Run the bot
if __name__ == "__main__":
    bot.run(TOKEN)