import json
import os
import re
from telebot import TeleBot, types

# ================= 配置区 =================
# 已填入你提供的 kaufarrange_bot Token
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

def find_best_deal(item_name):
    """为单个商品寻找最划算的交易"""
    all_data = load_data()
    query = item_name.lower().strip()
    if not query:
        return None
    
    # 关键字匹配：包括商品名或品牌
    matches = [
        item for item in all_data 
        if query in item.get('product_name', '').lower() or 
           (item.get('brand') and query in item.get('brand', '').lower())
    ]
    
    if not matches:
        return None
    
    # 返回价格最低的一项
    return min(matches, key=lambda x: x.get('price', 999))

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    welcome_text = (
        "🤖 **欢迎使用 KaufArrange 智能清单模式!**\n"
        "--------------------------\n"
        "你可以随意输入清单，我会智能识别商品：\n\n"
        "✅ **支持多单词：** `Pak Choi`, `Bio Milk` (直接输入即可)\n"
        "✅ **支持清单：** `牛奶 鸡蛋 黄油` (空格或逗号分隔)\n\n"
        "我会为你自动计算最省钱的方案！"
    )
    bot.reply_to(message, welcome_text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    chat_id = message.chat.id
    text = message.text.strip()
    
    # --- 核心修复：优先进行整体匹配 ---
    # 如果整个输入字符串能匹配到一个商品（如 "Pak Choi"），则作为单品处理
    if find_best_deal(text):
        process_single_item(chat_id, text)
        return

    # 智能拆分逻辑：换行 > 逗号 > 空格
    if '\n' in text:
        items = [i.strip() for i in text.split('\n') if i.strip()]
    elif ',' in text or '，' in text:
        items = [i.strip() for i in re.split(r'[,，]', text) if i.strip()]
    else:
        items = [i.strip() for i in text.split(' ') if i.strip()]

    if len(items) == 1:
        process_single_item(chat_id, items[0])
    else:
        process_shopping_list(chat_id, items)

def process_single_item(chat_id, item_name):
    """单品搜索逻辑"""
    best = find_best_deal(item_name)
    if not best:
        bot.send_message(chat_id, f"😕 抱歉，本周没找到 '{item_name}' 的特价。")
        return
    
    market_icon = "🔵" if "Lidl" in best.get('supermarket', '') else "🔴"
    response = (
        f"✅ **找到最划算的 {item_name}：**\n"
        f"{market_icon} 【{best['supermarket']}】\n"
        f"📦 {best['product_name']}\n"
        f"💰 价格: `{best['price']}€`"
    )
    bot.send_message(chat_id, response, parse_mode="Markdown")

def process_shopping_list(chat_id, items):
    """清单比价与方案生成逻辑"""
    status_msg = bot.send_message(chat_id, f"📊 正在分析清单...")
    
    aldi_list = []
    lidl_list = []
    not_found = []
    total_price = 0.0
    
    # 去重逻辑，防止由于拆分问题导致的重复计算
    seen_products = set()
    
    for item in items:
        best = find_best_deal(item)
        if best:
            # 为商品创建唯一 ID 以避免重复
            product_id = f"{best['supermarket']}_{best['product_name']}_{best['price']}"
            if product_id in seen_products:
                continue
            
            seen_products.add(product_id)
            total_price += best['price']
            if "Aldi" in best['supermarket']:
                aldi_list.append(best)
            else:
                lidl_list.append(best)
        else:
            not_found.append(item)
            
    report = "📝 **KaufArrange 智能省钱方案：**\n\n"
    
    if aldi_list:
        report += "🔴 **去 Aldi 买这些：**\n"
        for item in aldi_list:
            report += f"• {item['product_name']} ({item['price']}€)\n"
        report += "\n"
        
    if lidl_list:
        report += "🔵 **去 Lidl 买这些：**\n"
        for item in lidl_list:
            report += f"• {item['product_name']} ({item['price']}€)\n"
        report += "\n"
        
    if not_found:
        report += "❓ **未找到特价：**\n"
        report += f"_{', '.join(not_found)}_\n\n"
        
    report += "--------------------------\n"
    report += f"🛒 **预计总支出： {total_price:.2f}€**\n"
    report += "🎉 跟着这个清单走，省钱又省心！"
    
    bot.edit_message_text(report, chat_id, status_msg.message_id, parse_mode="Markdown")

if __name__ == "__main__":
    print("🚀 KaufArrange Bot V3.1 已启动（逻辑修复版）...")
    bot.infinity_polling()