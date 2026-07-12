import logging
import uuid
import os
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from config import TELEGRAM_BOT_TOKEN, ADMIN_IDS, PRICES, DATABASE_URL, WECHAT_CONFIG, ALIPAY_CONFIG
from database import Database
from card_manager import CardManager
from payment import WeChatPay, AliPay

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 初始化数据库
db_path = DATABASE_URL.replace('sqlite:///', '')
db = Database(db_path)
card_manager = CardManager(db)

class TelegramCardBot:
    def __init__(self):
        self.app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        self.setup_handlers()
    
    def setup_handlers(self):
        """设置处理器"""
        # 普通用户命令
        self.app.add_handler(CommandHandler("start", self.start))
        self.app.add_handler(CommandHandler("buy", self.buy_menu))
        self.app.add_handler(CommandHandler("orders", self.my_orders))
        self.app.add_handler(CommandHandler("help", self.help_command))
        
        # 管理员命令
        self.app.add_handler(CommandHandler("admin", self.admin_menu))
        
        # 回调查询
        self.app.add_handler(CallbackQueryHandler(self.button_click))
        
        # 消息处理
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """开始命令"""
        user = update.effective_user
        db.add_or_update_user(user.id, user.username, user.first_name, user.last_name)
        
        keyboard = [
            [InlineKeyboardButton("💳 购买卡密", callback_data='buy')],
            [InlineKeyboardButton("📋 我的订单", callback_data='orders')],
            [InlineKeyboardButton("❓ 帮助", callback_data='help')]
        ]
        
        if user.id in ADMIN_IDS:
            keyboard.append([InlineKeyboardButton("⚙️ 管理面板", callback_data='admin_panel')])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            f"👋 欢迎 {user.first_name}!\n\n"
            "🎮 自动发卡机器人\n\n"
            "我们提供各种卡密，购买后即时发送。",
            reply_markup=reply_markup
        )
    
    async def buy_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """购买菜单"""
        query = update.callback_query
        
        keyboard = []
        for price_key, price_value in PRICES.items():
            keyboard.append([InlineKeyboardButton(f"¥{price_value}", callback_data=f'buy_{price_key}')])
        
        keyboard.append([InlineKeyboardButton("◀️ 返回", callback_data='back_main')])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if query:
            await query.edit_message_text(
                "💳 选择购买金额：",
                reply_markup=reply_markup
            )
        else:
            await update.message.reply_text(
                "💳 选择购买金额：",
                reply_markup=reply_markup
            )
    
    async def button_click(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """处理按钮点击"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        data = query.data
        
        # 购买流程
        if data == 'buy':
            await self.buy_menu(update, context)
        
        elif data.startswith('buy_'):
            price_key = data.split('_')[1]
            price = PRICES[price_key]
            
            # 获取卡密
            card = card_manager.get_card_for_purchase(price)
            if not card:
                await query.edit_message_text("❌ 该价格卡密已售罄，请选择其他价格")
                return
            
            # 生成订单
            order_id = str(uuid.uuid4())
            db.create_order(
                order_id=order_id,
                user_id=user_id,
                username=query.from_user.username,
                amount=price,
                payment_method='pending'
            )
            
            # 支付方式选择
            keyboard = [
                [InlineKeyboardButton("💰 微信支付", callback_data=f'pay_wechat_{order_id}')],
                [InlineKeyboardButton("🐝 支付宝", callback_data=f'pay_alipay_{order_id}')],
                [InlineKeyboardButton("◀️ 返回", callback_data='back_buy')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                f"📦 订单详情\n"
                f"━━━━━━━━━━━\n"
                f"订单ID: `{order_id[:12]}`\n"
                f"金额: ¥{price}\n"
                f"━━━━━━━━━━━\n\n"
                f"选择支付方式：",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            context.user_data['current_order'] = {'order_id': order_id, 'card': card, 'price': price}
        
        elif data.startswith('pay_wechat_'):
            order_id = data.split('_')[-1]
            order = db.get_order(order_id)
            if order:
                await self.process_wechat_payment(query, order)
        
        elif data.startswith('pay_alipay_'):
            order_id = data.split('_')[-1]
            order = db.get_order(order_id)
            if order:
                await self.process_alipay_payment(query, order)
        
        # 订单
        elif data == 'orders':
            await self.my_orders(update, context)
        
        # 帮助
        elif data == 'help':
            await query.edit_message_text(
                "❓ 帮助信息\n\n"
                "1️⃣ 点击「购买卡密」选择金额\n"
                "2️⃣ 选择支付方式\n"
                "3️⃣ 完成支付后，卡密将自动发送\n\n"
                "❓ 有问题？\n"
                "联系管理员: @admin",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ 返回", callback_data='back_main')]])
            )
        
        # 管理员
        elif data == 'admin_panel':
            if user_id in ADMIN_IDS:
                await self.admin_menu(update, context)
        
        elif data == 'admin_cards':
            if user_id in ADMIN_IDS:
                await self.admin_cards_menu(update, context)
        
        elif data == 'admin_stats':
            if user_id in ADMIN_IDS:
                await self.admin_stats(update, context)
        
        # 返回
        elif data == 'back_main':
            await self.start(update, context)
        
        elif data == 'back_buy':
            await self.buy_menu(update, context)
    
    async def process_wechat_payment(self, query, order: dict):
        """处理微信支付"""
        try:
            await query.edit_message_text(
                f"📱 微信支付\n\n"
                f"金额: ¥{order['amount']}\n"
                f"订单ID: `{order['order_id'][:12]}`\n\n"
                f"⚠️ 演示模式 - 请联系管理员配置真实支付"
            )
        except Exception as e:
            logger.error(f"WeChat payment error: {e}")
            await query.edit_message_text("❌ 支付处理失败，请重试")
    
    async def process_alipay_payment(self, query, order: dict):
        """处理支付宝支付"""
        try:
            await query.edit_message_text(
                f"📱 支付宝支付\n\n"
                f"金额: ¥{order['amount']}\n"
                f"订单ID: `{order['order_id'][:12]}`\n\n"
                f"⚠️ 演示模式 - 请联系管理员配置真实支付"
            )
        except Exception as e:
            logger.error(f"AliPay payment error: {e}")
            await query.edit_message_text("❌ 支付处理失败，请重试")
    
    async def my_orders(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """我的订单"""
        query = update.callback_query
        user_id = query.from_user.id if query else update.effective_user.id
        
        orders = db.get_user_orders(user_id)
        
        if not orders:
            text = "📋 您还没有订单"
        else:
            text = "📋 我的订单\n━━━━━━━━━━━\n"
            for order in orders:
                status_emoji = {
                    'pending': '⏳',
                    'paid': '✅',
                    'expired': '❌'
                }.get(order['status'], '❓')
                
                text += f"{status_emoji} 订单: {order['order_id'][:8]}\n"
                text += f"   金额: ¥{order['amount']}\n"
                text += f"   状态: {order['status']}\n"
                if order['card_key']:
                    text += f"   卡密: {order['card_key']}\n"
                text += f"   时间: {order['created_at'][:10]}\n\n"
        
        keyboard = [[InlineKeyboardButton("◀️ 返回", callback_data='back_main')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if query:
            await query.edit_message_text(text, reply_markup=reply_markup)
        else:
            await update.message.reply_text(text, reply_markup=reply_markup)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """帮助命令"""
        text = (
            "❓ 帮助信息\n\n"
            "🎮 如何购买？\n"
            "1. 点击「购买卡密」\n"
            "2. 选择金额\n"
            "3. 选择支付方式\n"
            "4. 完成支付后自动发送卡密\n\n"
            "⏱️ 订单有效期：30分钟\n"
            "❓ 问题反馈：@admin\n"
        )
        
        keyboard = [[InlineKeyboardButton("◀️ 返回", callback_data='back_main')]]
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def admin_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """管理员菜单"""
        query = update.callback_query
        user_id = query.from_user.id if query else update.effective_user.id
        
        if user_id not in ADMIN_IDS:
            if query:
                await query.answer("❌ 无权限", show_alert=True)
            else:
                await update.message.reply_text("❌ 无权限")
            return
        
        keyboard = [
            [InlineKeyboardButton("🎫 卡密管理", callback_data='admin_cards')],
            [InlineKeyboardButton("📊 统计信息", callback_data='admin_stats')],
            [InlineKeyboardButton("◀️ 返回", callback_data='back_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "⚙️ 管理员面板"
        
        if query:
            await query.edit_message_text(text, reply_markup=reply_markup)
        else:
            await update.message.reply_text(text, reply_markup=reply_markup)
    
    async def admin_cards_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """管理卡密"""
        query = update.callback_query
        user_id = query.from_user.id
        
        if user_id not in ADMIN_IDS:
            await query.answer("❌ 无权限", show_alert=True)
            return
        
        status = card_manager.get_status()
        
        text = (
            "🎫 卡密管理\n"
            "━━━━━━━━━━━\n"
            f"总卡密: {status['total']}\n"
            f"已售: {status['sold']}\n"
            f"可用: {status['available']}\n"
            "━━━━━━━━━━━\n\n"
            "选择操作："
        )
        
        keyboard = [
            [InlineKeyboardButton("➕ 添加卡密", callback_data='admin_add_card')],
            [InlineKeyboardButton("📋 查看卡密", callback_data='admin_view_cards')],
            [InlineKeyboardButton("◀️ 返回", callback_data='admin_panel')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def admin_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """统计信息"""
        query = update.callback_query
        user_id = query.from_user.id
        
        if user_id not in ADMIN_IDS:
            await query.answer("❌ 无权限", show_alert=True)
            return
        
        stats = db.get_statistics()
        
        text = (
            "📊 统计信息\n"
            "━━━━━━━━━━━\n"
            f"订单数: {stats['total_orders']}\n"
            f"总收入: ¥{stats['total_revenue']:.2f}\n"
            f"用户数: {stats['total_users']}\n"
            f"卡密数: {stats['total_cards']}\n"
            f"已售: {stats['sold_cards']}\n"
            "━━━━━━━━━━━\n"
        )
        
        keyboard = [[InlineKeyboardButton("◀️ 返回", callback_data='admin_panel')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """处理文本消息"""
        user_id = update.effective_user.id
        text = update.message.text
        
        if user_id not in ADMIN_IDS:
            await update.message.reply_text("抱歉，我不明白你的意思。\n\n使用 /start 查看菜单")
            return
        
        # 管理员可以直接添加卡密
        if text.startswith('/addcard '):
            parts = text.split(' ', 2)
            if len(parts) >= 3:
                try:
                    card_key = parts[1]
                    price = float(parts[2])
                    success, msg = card_manager.add_card(card_key, price)
                    await update.message.reply_text(msg)
                    if success:
                        db.add_admin_log(user_id, 'add_card', f"卡密: {card_key}, 价格: ¥{price}")
                except ValueError:
                    await update.message.reply_text("❌ 格式错误，请使用: /addcard <卡密> <价格>")
    
    def run(self):
        """运行bot"""
        logger.info("Bot started...")
        self.app.run_polling()

if __name__ == '__main__':
    bot = TelegramCardBot()
    bot.run()