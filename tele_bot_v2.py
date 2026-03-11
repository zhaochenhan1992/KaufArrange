import json
import os
from telebot import TeleBot, types

# ================= 配置区 =================
# 填入 @BotFather 给 kaufarrange_bot 发发的 API Token
BOT_TOKEN = "8633104448:AAEHRRLO7ZsurQHclMmheiaSw8izjJmHKe4"
# 指向爬虫脚本生成的数据库文件
DATA_FILE = "weekly_offers.json"
# ==========================================

bot = TeleBot(BOT_TOKEN)

def load_data():
    """从 JSON 文件加载最新的特价数据"""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"读取数据失败: {e}")
        return []

def search_deals(query):
    """在数据库中搜索关键词并排序"""
    all_data = load_data()
    if not all_data:
        return None
    
    # 模糊匹配：搜索商品名或品牌中包含用户输入的词
    query = query.lower().strip()
    results = [
        item for item in all_data 
        if query in item.get('product_name', '').lower() or 
           (item.get('brand') and query in item.get('brand', '').lower())
    ]
    
    if not results:
        return []
    
    # 按价格从低到高排序
    results.sort(key=lambda x: x.get('price', 999))
    return results

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    welcome_text = (
        "🤖 **欢迎使用 KaufArrange Bot!**\n"
        "--------------------------\n"
        "我是你的达姆施塔特专属省钱助手。我会帮你对比本周 Aldi 和 Lidl 的特价清单。\n\n"
        "💡 **如何使用：**\n"
        "直接发送你想买的食物（例如：Milk, Butter, Bio Eggs）\n\n"
        "我会为你找到全城最划算的优惠！👇"
    )
    bot.reply_to(message, welcome_text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: True)
def handle_search(message):
    user_query = message.text
    chat_id = message.chat.id
    
    # 发送搜索状态
    searching_msg = bot.send_message(chat_id, f"🔍 正在检索 KaufArrange 数据库... '{user_query}'")
    
    results = search_deals(user_query)
    
    if results is None:
        bot.edit_message_text("❌ 数据库尚未建立。请等待爬虫任务完成！", chat_id, searching_msg.message_id)
        return
    
    if not results:
        bot.edit_message_text(f"😕 抱歉，本周清单中没有找到关于 '{user_query}' 的特价。换个词试试？", chat_id, searching_msg.message_id)
        return
    
    # 构造回复消息
    response = f"✅ **KaufArrange 为你找到以下优惠：**\n"
    response += f"*(按价格由低到高排序)*\n\n"
    
    # 展示前 5 个结果
    for item in results[:5]:
        market_icon = "🔵" if "Lidl" in item.get('supermarket', '') else "🔴"
        response += (
            f"{market_icon} **【{item['supermarket']}】**\n"
            f"📦 **{item['product_name']}**\n"
            f"🏷️ 品牌: {item.get('brand') if item.get('brand') else 'N/A'}\n"
            f"💰 价格: `{item['price']}€` ({item['unit_size']})\n"
            f"📏 单价: {item.get('grundpreis', 'N/A')}\n"
            f"--------------------------\n"
        )
    
    bot.edit_message_text(response, chat_id, searching_msg.message_id, parse_mode="Markdown")

if __name__ == "__main__":
    print("🚀 KaufArrange Bot (@kaufarrange_bot) 正在运行中...")
    bot.infinity_polling()