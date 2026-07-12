import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# 基础配置
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
ADMIN_IDS = list(map(int, os.getenv('ADMIN_IDS', '').split(',')))
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///data/cards.db')

# 微信支付配置
WECHAT_CONFIG = {
    'merchant_id': os.getenv('WECHAT_MERCHANT_ID'),
    'api_key': os.getenv('WECHAT_API_KEY'),
    'cert_path': os.getenv('WECHAT_CERT_PATH'),
    'key_path': os.getenv('WECHAT_KEY_PATH'),
}

# 支付宝配置
ALIPAY_CONFIG = {
    'appid': os.getenv('ALIPAY_APPID'),
    'private_key': os.getenv('ALIPAY_PRIVATE_KEY'),
    'public_key': os.getenv('ALIPAY_PUBLIC_KEY'),
}

# 服务器配置
SERVER_HOST = os.getenv('SERVER_HOST', '0.0.0.0')
SERVER_PORT = int(os.getenv('SERVER_PORT', 8443))
WEBHOOK_URL = os.getenv('WEBHOOK_URL', 'https://your-domain.com')

# 商品价格配置 (单位: 元)
PRICES = {
    '10': 10.00,
    '50': 50.00,
    '100': 100.00,
    '500': 500.00,
}

# 创建数据目录
Path('data').mkdir(exist_ok=True)
Path('logs').mkdir(exist_ok=True)
Path('certs').mkdir(exist_ok=True)