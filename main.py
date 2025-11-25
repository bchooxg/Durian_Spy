#!/usr/bin/env python3
"""
Durian Price Tracker - Main Entry Point
Run this to start the bot or view charts
"""

import sys
import asyncio
from bot import DurianTrackerBot
from visualizer import DurianVisualizer
from database import get_session, DurianPrice
from sqlalchemy import func


def show_menu():
    print("\n" + "=" * 50)
    print("🍈 DURIAN PRICE TRACKER")
    print("=" * 50)
    print("1. Start price monitoring bot")
    print("2. View price chart (interactive)")
    print("3. View price summary")
    print("4. List all tracked varieties")
    print("5. Exit")
    print("=" * 50)


def list_varieties():
    """Show all varieties in database"""
    session = get_session()
    try:
        varieties = session.query(
            DurianPrice.variety,
            func.count(DurianPrice.id).label('count'),
            func.max(DurianPrice.timestamp).label('last_update')
        ).group_by(DurianPrice.variety).all()

        if not varieties:
            print("\n❌ No data yet. Start the bot first!")
            return

        print(f"\n📊 Tracked Varieties ({len(varieties)}):")
        for v, count, last in varieties:
            print(f"   • {v}: {count} prices, last updated {last}")
    finally:
        session.close()


async def run_bot():
    """Start the monitoring bot"""
    print("\n🤖 Starting durian price tracker...")
    print("⚠️  Press Ctrl+C to stop\n")

    bot = DurianTrackerBot()
    try:
        await bot.start()
    except KeyboardInterrupt:
        print("\n👋 Stopping bot...")
        bot.stop()


def view_chart():
    """Show interactive chart"""
    variety = input("\nEnter durian variety (e.g., Mao Shan Wang): ").strip()
    days = int(input("Enter number of days (default 7): ") or "7")
    timeframe = input("Enter timeframe (1H/1D, default 1D): ").strip() or "1D"

    print(f"\n📊 Generating chart for {variety}...")
    viz = DurianVisualizer()
    fig = viz.create_interactive_chart(variety, days, timeframe)

    if fig:
        fig.show()
        print("✅ Chart opened in browser")
    else:
        print("❌ No data found")


def view_summary():
    """Show price summary"""
    variety = input("\nEnter durian variety: ").strip()
    days = int(input("Enter number of days (default 7): ") or "7")

    viz = DurianVisualizer()
    summary = viz.get_price_summary(variety, days)

    if summary:
        print(f"\n📊 Price Summary for {summary['variety']} ({summary['period']}):")
        print(f"   Current:  ${summary['current']:.2f}/kg")
        print(f"   High:     ${summary['high']:.2f}/kg")
        print(f"   Low:      ${summary['low']:.2f}/kg")
        print(f"   Average:  ${summary['average']:.2f}/kg")

        change_symbol = "📈" if summary['change'] > 0 else "📉"
        print(f"   Change:   {change_symbol} ${summary['change']:+.2f}/kg")
        print(f"   Data:     {summary['data_points']} points")
    else:
        print("\n❌ No data found")


def main():
    """Main program loop"""
    while True:
        show_menu()
        choice = input("\nEnter choice (1-5): ").strip()

        if choice == '1':
            asyncio.run(run_bot())
        elif choice == '2':
            view_chart()
        elif choice == '3':
            view_summary()
        elif choice == '4':
            list_varieties()
        elif choice == '5':
            print("\n👋 Goodbye!")
            sys.exit(0)
        else:
            print("\n❌ Invalid choice")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Exiting...")
        sys.exit(0)