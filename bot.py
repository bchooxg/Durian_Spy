from telethon import TelegramClient, events
from telethon.errors import SessionPasswordNeededError

import config
from price_parser import DurianPriceParser
from database import add_price, aggregate_candles
import asyncio


class DurianTrackerBot:
    def __init__(self):
        self.client = TelegramClient(
            'durian_session',
            config.API_ID,
            config.API_HASH

        )
        self.parser = DurianPriceParser()

    async def start(self):
        """Start the userbot"""
        try:
            # Try normal start first (Telethon will prompt for code interactively if needed)
            await self.client.start(phone=config.PHONE_NUMBER)
        except SessionPasswordNeededError:
            # Two\-step verification (password) required
            pwd = getattr(config, 'LOGIN_PASSWORD', None) or getattr(config, 'TWOFA_PASSWORD', None)
            if not pwd:
                print("❌ Two-step password required but no password set in config.LOGIN_PASSWORD or config.TWOFA_PASSWORD")
                return
            # Provide the password to start
            await self.client.start(phone=config.PHONE_NUMBER, password=pwd)
        except Exception as e:
            print(f"❌ Error starting client: {e}")
            return

        print("✅ Bot started successfully!")

        # Get target group info
        try:
            group = await self.client.get_entity(config.TARGET_GROUP)
            print(f"📍 Monitoring group: {group.title}")
        except Exception as e:
            print(f"❌ Error accessing group: {e}")
            return

        # Register message handler
        @self.client.on(events.NewMessage(chats=config.TARGET_GROUP))
        async def handle_message(event):
            await self.process_message(event)

        print("👂 Listening for messages...")
        await self.client.run_until_disconnected()

    async def process_message(self, event):
        """Process incoming message for price data"""
        try:
            text = event.message.text
            if not text:
                return

            # Parse prices
            results = self.parser.parse_message(text)

            if results:
                print(f"\n💰 Found {len(results)} price(s):")
                for variety, price in results:
                    print(f"   {variety}: ${price}/kg")

                    # Save to database
                    success = add_price(
                        variety=variety,
                        price=price,
                        unit='kg',
                        message_text=text[:200],
                        message_id=event.message.id
                    )

                    if success:
                        print(f"   ✓ Saved to database")

                        # Aggregate into candles
                        aggregate_candles(variety, '1H')
                        aggregate_candles(variety, '1D')

        except Exception as e:
            print(f"❌ Error processing message: {e}")

    def stop(self):
        """Stop the bot"""
        self.client.disconnect()


async def main():
    bot = DurianTrackerBot()
    try:
        await bot.start()
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
        bot.stop()


if __name__ == '__main__':
    asyncio.run(main())