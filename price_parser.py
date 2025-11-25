from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import config

Base = declarative_base()


class DurianPriceParser(Base):
    __tablename__ = 'durian_prices'

    id = Column(Integer, primary_key=True)
    variety = Column(String, nullable=False, index=True)
    price = Column(Float, nullable=False)
    unit = Column(String, default='kg')  # kg, piece, etc.
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    message_text = Column(String)
    message_id = Column(Integer)

    # Composite index for efficient time-series queries
    __table_args__ = (
        Index('idx_variety_timestamp', 'variety', 'timestamp'),
    )


class PriceCandle(Base):
    """Pre-aggregated OHLC data for faster charting"""
    __tablename__ = 'price_candles'

    id = Column(Integer, primary_key=True)
    variety = Column(String, nullable=False, index=True)
    timeframe = Column(String, nullable=False)  # '1H', '1D', '1W'
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Integer, default=1)  # number of price points
    timestamp = Column(DateTime, nullable=False, index=True)

    __table_args__ = (
        Index('idx_candle_lookup', 'variety', 'timeframe', 'timestamp'),
    )


# Database setup
engine = create_engine(config.DATABASE_URL)
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)


def get_session():
    return Session()


def add_price(variety, price, unit='kg', message_text=None, message_id=None):
    """Add a new price entry to database"""
    session = get_session()
    try:
        price_entry = DurianPrice(
            variety=variety,
            price=price,
            unit=unit,
            message_text=message_text,
            message_id=message_id
        )
        session.add(price_entry)
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        print(f"Database error: {e}")
        return False
    finally:
        session.close()


def get_ohlc_data(variety, start_date=None, end_date=None, timeframe='1D'):
    """Get OHLC candlestick data for a variety"""
    session = get_session()
    try:
        query = session.query(PriceCandle).filter(
            PriceCandle.variety == variety,
            PriceCandle.timeframe == timeframe
        )

        if start_date:
            query = query.filter(PriceCandle.timestamp >= start_date)
        if end_date:
            query = query.filter(PriceCandle.timestamp <= end_date)

        return query.order_by(PriceCandle.timestamp).all()
    finally:
        session.close()


def aggregate_candles(variety, timeframe='1D'):
    """Aggregate raw prices into OHLC candles"""
    session = get_session()
    try:
        from sqlalchemy import func
        from datetime import datetime, timedelta

        # Time bucket mapping
        bucket_map = {
            '5M': 5, '15M': 15, '30M': 30,
            '1H': 60, '4H': 240, '1D': 1440
        }

        minutes = bucket_map.get(timeframe, 1440)

        # Query raw prices
        prices = session.query(DurianPrice).filter(
            DurianPrice.variety == variety
        ).order_by(DurianPrice.timestamp).all()

        if not prices:
            return

        # Group into time buckets
        candles = []
        current_bucket = []
        bucket_start = prices[0].timestamp

        for price in prices:
            time_diff = (price.timestamp - bucket_start).total_seconds() / 60

            if time_diff >= minutes:
                if current_bucket:
                    candles.append(create_candle(variety, current_bucket, timeframe, bucket_start))
                current_bucket = [price]
                bucket_start = price.timestamp
            else:
                current_bucket.append(price)

        # Add last bucket
        if current_bucket:
            candles.append(create_candle(variety, current_bucket, timeframe, bucket_start))

        # Save candles
        for candle in candles:
            session.merge(candle)
        session.commit()

    finally:
        session.close()


def create_candle(variety, prices, timeframe, timestamp):
    """Create OHLC candle from price list"""
    return PriceCandle(
        variety=variety,
        timeframe=timeframe,
        open=prices[0].price,
        high=max(p.price for p in prices),
        low=min(p.price for p in prices),
        close=prices[-1].price,
        volume=len(prices),
        timestamp=timestamp
    )