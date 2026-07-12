# 🤖 自动发卡机器人

一个功能完整的Telegram自动发卡机器人，支持微信支付宝自动售卡。

## ✨ 功能特性

- ✅ 自动发卡系统
- ✅ 微信支付/支付宝支付集成
- ✅ 订单管理和追踪
- ✅ 管理员面板
- ✅ 用户统计和分析
- ✅ 卡密库存管理
- ✅ 支付回调验证
- ✅ 交易日志记录

## 🚀 快速开始

### 前置要求

- Python 3.9+
- Telegram Bot Token
- 微信商户账户（可选）
- 支付宝商户账户（可选）

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/derekjie/telegram-card-bot.git
cd telegram-card-bot
```

2. **创建虚拟环境**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\\Scripts\\activate     # Windows
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的信息
```

5. **初始化数据库**
```bash
python -c "from database import Database; Database()"
```

6. **运行bot**
```bash
python bot.py
```

## 📋 配置说明

### 获取 Telegram Bot Token

1. 在Telegram中找到 [@BotFather](https://t.me/BotFather)
2. 发送 `/newbot` 命令
3. 按照提示创建机器人
4. 复制获得的Token到 `.env` 文件

### 微信支付配置

1. 申请微信商户账户
2. 获取商户ID和API密钥
3. 下载API证书文件
4. 将证书放在 `certs/` 目录
5. 配置 `.env` 文件

### 支付宝配置

1. 申请支付宝商户账户
2. 获取App ID和密钥
3. 配置 `.env` 文件

## 🎮 使用方法

### 用户操作

1. 在Telegram中找到你的bot
2. 点击 `/start`
3. 选择购买金额
4. 选择支付方式
5. 扫描二维码支付
6. 支付成功后自动收到卡密

### 管理员操作

管理员可以：
- 添加/删除卡密
- 查看销售统计
- 查看订单记录
- 管理用户
- 查看交易日志

管理员命令：
```
/admin - 打开管理员面板
/addcard <卡密> <价格> - 添加单个卡密
```

## 📁 项目结构

```
telegram-card-bot/
├── bot.py                 # 主bot逻辑
├── config.py              # 配置文件
├── database.py            # 数据库模块
├── card_manager.py        # 卡密管理
├── payment.py             # 支付处理
├── requirements.txt       # 依赖包
├── .env.example           # 环境变量示例
├── README.md              # 本文件
└── data/
    └── cards.db          # SQLite数据库
```

## 🔐 安全建议

⚠️ **重要**：

1. **永远不要**泄露你的Bot Token和支付密钥
2. 使用 `.env` 文件管理敏感信息
3. 定期备份数据库
4. 启用Webhook验证
5. 定期检查交易日志

## 📊 数据库结构

### cards 表
- id: 卡密ID
- card_key: 卡密内容
- price: 价格
- sold: 是否已售
- sold_to_user_id: 售卖给用户ID
- sold_time: 售卖时间
- created_at: 创建时间

### orders 表
- id: 订单ID
- order_id: 订单号
- user_id: 用户ID
- amount: 金额
- card_key: 卡密
- payment_method: 支付方式
- status: 订单状态 (pending/paid/expired)
- created_at: 创建时间

### users 表
- id: 用户ID
- user_id: Telegram用户ID
- total_spent: 总消费
- total_purchases: 购买次数
- created_at: 注册时间

## 🆘 故障排除

### Bot不响应

1. 检查Token是否正确
2. 检查网络连接
3. 查看日志文件

### 数据库错误

1. 检查数据库文件权限
2. 运行 `python -c "from database import Database; Database()"` 重新初始化
3. 检查磁盘空间

## 📝 更新日志

### v1.0.0
- ✅ 初始版本发布
- ✅ 支持微信/支付宝支付
- ✅ 管理员面板
- ✅ 完整的订单管理

## 📞 联系方式

- 问题反馈：[GitHub Issues](https://github.com/derekjie/telegram-card-bot/issues)
- 功能建议：欢迎提交 Pull Request

## 📄 许可证

MIT License - 详见 LICENSE 文件

## ⚡ 免责声明

本项目仅供学习交流使用。使用者需遵守当地法律法规，对使用本项目产生的任何后果负责。

---

**⭐ 如果觉得有帮助，请给个Star吧！**