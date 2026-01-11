# CokeCounter
# Cuz I am an addict.
# Help

import mysql.connector as mysql
from datetime import datetime, timedelta
from dataclasses import dataclass

@dataclass
class Coke:
    coke_type: str  # enum("Reg", "Diet", "Zero")
    quantity: int   # enum(250, 300, 330) (ml)
    coke_price: int # enum(20, 40, 70)

db = mysql.connect(
    host="localhost",
    user="cokeUser",
    password="cokePassword69420",
    database="coke_counter"
)
cursor = db.cursor()

# ==================== ADD COKE ====================

def add_coke(coke: Coke):
    sql = "INSERT INTO coke_consumption (coke_type, quantity, coke_price) VALUES (%s, %s, %s)"
    val = (coke.coke_type, coke.quantity, coke.coke_price)
    cursor.execute(sql, val)
    db.commit()
    print(f"{cursor.rowcount} record inserted.")

# ==================== GENERAL STATS ====================

def get_stats(start_date=None, end_date=None, coke_type=None):

    """
    Generic function to get stats with optional filters
    Returns: (count, total_quantity, total_spent)
    """

    conditions = []
    params = []
    
    if start_date:
        conditions.append("timestamp >= %s")
        params.append(start_date)
    
    if end_date:
        conditions.append("timestamp < %s")
        params.append(end_date)
    
    if coke_type:
        conditions.append("coke_type = %s")
        params.append(coke_type)
    
    where_clause = " AND ".join(conditions) if conditions else "1=1"
    
    sql = f"""
        SELECT 
            COUNT(*) as count,
            SUM(quantity) as total_quantity,
            SUM(coke_price) as total_spent
        FROM coke_consumption
        WHERE {where_clause}
    """
    
    cursor.execute(sql, tuple(params))
    result = cursor.fetchone()
    
    return {
        'count': result[0] if result[0] else 0,
        'total_quantity': result[1] if result[1] else 0,
        'total_spent': result[2] if result[2] else 0
    }

# ==================== BREAKDOWN BY TYPE ====================

def get_breakdown(start_date=None, end_date=None):
    """Get breakdown by coke type for a given period"""
    breakdown = {}
    for coke_type in ['Reg', 'Diet', 'Zero']:
        breakdown[coke_type] = get_stats(start_date, end_date, coke_type)
    return breakdown

# ==================== WEEKLY REPORT ====================

def get_weekly_report():
    """Get stats for the past 7 days"""
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = today - timedelta(days=7)
    
    print("\n" + "="*50)
    print("WEEKLY REPORT (Last 7 Days)")
    print("="*50)
    
    overall = get_stats(week_ago, None)
    print(f"\nOverall:")
    print(f"  Total Cokes: {overall['count']}")
    print(f"  Total Quantity: {overall['total_quantity']} ml")
    print(f"  Total Spent: ₹{overall['total_spent']}")
    
    print(f"\nBreakdown by Type:")
    breakdown = get_breakdown(week_ago, None)
    for coke_type, stats in breakdown.items():
        print(f"  {coke_type}: {stats['count']} cokes, {stats['total_quantity']} ml, ₹{stats['total_spent']}")
    
    print("="*50 + "\n")
    return overall, breakdown

# ==================== MONTHLY REPORT ====================

def get_monthly_report():
    """Get stats for the current calendar month"""
    today = datetime.now()
    month_start = datetime(today.year, today.month, 1)
    
    print("\n" + "="*50)
    print(f"MONTHLY REPORT ({today.strftime('%B %Y')})")
    print("="*50)
    
    overall = get_stats(month_start, None)
    print(f"\nOverall:")
    print(f"  Total Cokes: {overall['count']}")
    print(f"  Total Quantity: {overall['total_quantity']} ml")
    print(f"  Total Spent: ₹{overall['total_spent']}")
    
    print(f"\nBreakdown by Type:")
    breakdown = get_breakdown(month_start, None)
    for coke_type, stats in breakdown.items():
        print(f"  {coke_type}: {stats['count']} cokes, {stats['total_quantity']} ml, ₹{stats['total_spent']}")
    
    print("="*50 + "\n")
    return overall, breakdown

# ==================== ANNUAL REPORT ====================

def get_annual_report():
    """Get stats for the current calendar year"""
    today = datetime.now()
    year_start = datetime(today.year, 1, 1)
    
    print("\n" + "="*50)
    print(f"ANNUAL REPORT ({today.year})")
    print("="*50)
    
    overall = get_stats(year_start, None)
    print(f"\nOverall:")
    print(f"  Total Cokes: {overall['count']}")
    print(f"  Total Quantity: {overall['total_quantity']} ml ({overall['total_quantity']/1000:.2f} liters)")
    print(f"  Total Spent: ₹{overall['total_spent']}")
    
    print(f"\nBreakdown by Type:")
    breakdown = get_breakdown(year_start, None)
    for coke_type, stats in breakdown.items():
        print(f"  {coke_type}: {stats['count']} cokes, {stats['total_quantity']} ml, ₹{stats['total_spent']}")
    
    # Monthly breakdown for the year
    print(f"\nMonthly Breakdown:")
    for month in range(1, today.month + 1):
        month_start = datetime(today.year, month, 1)
        if month == 12:
            month_end = datetime(today.year + 1, 1, 1)
        else:
            month_end = datetime(today.year, month + 1, 1)
        
        month_stats = get_stats(month_start, month_end)
        month_name = month_start.strftime('%B')
        print(f"  {month_name}: {month_stats['count']} cokes, ₹{month_stats['total_spent']}")
    
    print("="*50 + "\n")
    return overall, breakdown

# ==================== ALL-TIME STATS ====================

def get_alltime_stats():
    """Get all-time statistics"""
    print("\n" + "="*50)
    print("ALL-TIME STATISTICS")
    print("="*50)
    
    overall = get_stats()
    print(f"\nOverall:")
    print(f"  Total Cokes: {overall['count']}")
    print(f"  Total Quantity: {overall['total_quantity']} ml ({overall['total_quantity']/1000:.2f} liters)")
    print(f"  Total Spent: ₹{overall['total_spent']}")
    
    print(f"\nBreakdown by Type:")
    breakdown = get_breakdown()
    for coke_type, stats in breakdown.items():
        print(f"  {coke_type}: {stats['count']} cokes, {stats['total_quantity']} ml, ₹{stats['total_spent']}")
    
    print("="*50 + "\n")
    return overall, breakdown
