import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Config
API_ID = int(os.getenv('API_ID'))
API_HASH = os.getenv('API_HASH')
PHONE_NUMBER = os.getenv('PHONE_NUMBER')
TARGET_GROUP = os.getenv('TARGET_GROUP')
LOGIN_PASSWORD = os.getenv('LOGIN_PASSWORD')

# Database Config
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///durian_prices.db')

# Common durian varieties (for recognition)
DURIAN_VARIETIES = [
    'Mao Shan Wang', 'MSW', 'D197',
    'Golden Phoenix', 'Jin Feng', 'D198',
    'Red Prawn', 'Ang Hei', 'D175',
    'XO', 'D160',
    'Black Pearl', 'D168',
    'Black Thorn', 'D200',
    'Green Bamboo', 'Qing Zhu', 'D163',
    'D24', 'Sultan',
    'D101', 'Red Yolk',
    'Tekka', 'D176'
]