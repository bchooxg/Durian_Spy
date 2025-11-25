from telethon import TelegramClient, events
import config
from price_parser import DurianPriceParser
from database import add_price, aggregate_candles
import asyncio


class DurianVisualizer:
    def __init__(self):
        self.client = TelegramClient(
            'durian_session',
            config.API_ID,
            config.API_HASH
        )
        self.parser = DurianPriceParser()

    async def start(self):
        """Start the userbot"""
        await self.client.start(phone=config.PHONE_NUMBER)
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
    bot = DurianVisualizer()
    try:
        await bot.start()
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
        bot.stop()


if __name__ == '__main__':
    asyncio.run(main())