import os
import io
import json
import time
import fitz  # PyMuPDF
from PIL import Image
from google import genai
from google.genai import types

# ================= 配置区 =================
API_KEY = "AIzaSyBSDbsE8vfEevBxtWha5lGFEa0NTHKh04Q".strip()
INPUT_PDF = "aldi_test.pdf"       # 待处理的PDF文件名
SUPERMARKET_NAME = "Aldi"        # 该海报所属超市
OUTPUT_JSON = "weekly_offers.json" # 最终数据库文件名
MODEL_NAME = "gemini-2.0-flash"  # 建议用2.0，免费额度相对宽松
# ==========================================

# 初始化客户端
client = genai.Client(api_key=API_KEY)

def clean_json_response(text):
    """提取AI返回内容中的JSON部分"""
    text = text.strip()
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]
    return text.strip()

def extract_offers_from_image(img_bytes):
    """发送压缩图片给AI进行识别"""
    prompt = f"""
    你是一个德国超市促销海报数据提取专家。
    要求：
    1. 仅提取【人类食品和饮料】（Lebensmittel und Getränke）。
    2. 严格跳过：衣服、工具、电器、玩具、厨具、清洁用品、洗发水、牙膏、宠物食品。
    3. 每个商品必须包含字段: product_name, brand, price (浮点数), unit_size, grundpreis (如 1.22€/kg)。
    4. 额外添加一个字段 "supermarket": "{SUPERMARKET_NAME}"。
    5. 返回格式必须是纯 JSON 数组。
    """
    
    try:
        # 使用 Pillow 处理字节流
        img = Image.open(io.BytesIO(img_bytes))
        
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[prompt, img],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            )
        )
        
        raw_json = clean_json_response(response.text)
        return json.loads(raw_json)
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg:
            print(f"\n[!!!] 触发额度限制 (429)。提示：{error_msg}")
            return "RATE_LIMIT"
        print(f"\n[!] 识别异常: {e}")
        return []

def main():
    if not os.path.exists(INPUT_PDF):
        print(f"找不到文件: {INPUT_PDF}")
        return

    # 1. 加载或初始化进度
    all_data = []
    processed_pages = 0
    
    if os.path.exists(OUTPUT_JSON):
        try:
            with open(OUTPUT_JSON, 'r', encoding='utf-8') as f:
                all_data = json.load(f)
            # 我们通过一个简单的临时文件记录处理到了第几页
            if os.path.exists("checkpoint.txt"):
                with open("checkpoint.txt", "r") as c:
                    processed_pages = int(c.read().strip())
                print(f"♻️  检测到进度：已完成 {processed_pages} 页，继续处理...")
        except:
            print("读取旧数据失败，将重新开始。")

    # 2. 打开PDF
    doc = fitz.open(INPUT_PDF)
    total_pages = len(doc)

    # 3. 循环处理每一页
    for i in range(processed_pages, total_pages):
        print(f"\n🚀 正在处理第 {i+1} / {total_pages} 页...")
        
        page = doc.load_page(i)
        
        # --- 图像优化手术 ---
        # 144 DPI 是平衡点；colorspace=fitz.csRGB 确保颜色正常
        pix = page.get_pixmap(dpi=144)
        img_buffer = io.BytesIO()
        img_pil = Image.open(io.BytesIO(pix.tobytes("jpeg")))
        
        # 强制压缩质量为 65，大幅减少上传流量，防止网速卡顿
        img_pil.save(img_buffer, format="JPEG", quality=65, optimize=True)
        compressed_bytes = img_buffer.getvalue()
        print(f"   📦 图片已压缩至: {len(compressed_bytes)/1024:.1f} KB")

        # 4. 调用 AI
        page_results = extract_offers_from_image(compressed_bytes)

        if page_results == "RATE_LIMIT":
            print("🛑 额度已耗尽。程序将安全退出，你可以明天运行，它会从这一页自动继续。")
            break
        
        if page_results:
            all_data.extend(page_results)
            print(f"   ✅ 成功提取 {len(page_results)} 个商品。")
        else:
            print("   ⚠️ 本页未发现食品或识别跳过。")

        # 5. 实时存档 (每页一存)
        with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, indent=4, ensure_ascii=False)
        
        # 更新断点
        with open("checkpoint.txt", "w") as c:
            c.write(str(i + 1))

        # 6. 安全冷却 (避免瞬间请求过快)
        time.sleep(5)

    print(f"\n✨ 任务完成！共提取 {len(all_data)} 个商品。数据已存入 {OUTPUT_JSON}")

if __name__ == "__main__":
    main()