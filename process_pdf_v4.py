import os
import io
import json
import time
import fitz  # PyMuPDF
from PIL import Image
from google import genai
from google.genai import types

# ================= 配置区 =================
# 建议多准备 1-2 个来自不同 Google 账号的 Key
API_KEYS = [
    "AIzaSyButSrpBDbgsXiedvW8gyeY7XycWt_6fhE", 
]

INPUT_PDF = "aldi_test.pdf"       
SUPERMARKET_NAME = "Aldi"        
OUTPUT_JSON = "weekly_offers.json" 
# 换回 2.0-flash，因为你的环境能识别它
MODEL_NAME = "gemini-2.0-flash"  
# ==========================================

class OfferExtractor:
    def __init__(self, keys):
        self.keys = keys
        self.current_key_index = 0
        self.setup_client()

    def setup_client(self):
        key = self.keys[self.current_key_index]
        self.client = genai.Client(api_key=key)
        print(f"🔑 当前使用密钥索引: {self.current_key_index}")

    def switch_key(self):
        if self.current_key_index < len(self.keys) - 1:
            self.current_key_index += 1
            self.setup_client()
            return True
        return False

    def clean_json_response(self, text):
        text = text.strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        return text.strip()

    def extract(self, img_bytes, retry_count=0):
        prompt = f"""
        Extract FOOD and BEVERAGE items from this German supermarket flyer.
        Output MUST be a JSON array of objects with: 
        product_name, brand, price (float), unit_size, grundpreis.
        Add "supermarket": "{SUPERMARKET_NAME}" to each.
        Exclude non-food items.
        """
        
        try:
            img = Image.open(io.BytesIO(img_bytes))
            response = self.client.models.generate_content(
                model=MODEL_NAME,
                contents=[prompt, img],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                )
            )
            raw_json = self.clean_json_response(response.text)
            return json.loads(raw_json)
        except Exception as e:
            err_str = str(e)
            if "429" in err_str:
                # 如果是频率限制，等待 70 秒（跨过一分钟周期）
                print(f"⏳ 触发频率限制 (429)，正在进行第 {retry_count+1} 次重试，请等待 70 秒...")
                time.sleep(70)
                if retry_count < 3:
                    return self.extract(img_bytes, retry_count + 1)
                
                print("⚠️ 尝试多次后依然限额，尝试切换密钥...")
                if self.switch_key():
                    return self.extract(img_bytes)
                else:
                    return "QUOTA_EXHAUSTED"
            print(f"❌ 识别异常: {e}")
            return []

def main():
    extractor = OfferExtractor(API_KEYS)
    
    all_data = []
    start_page = 0
    
    if os.path.exists(OUTPUT_JSON):
        try:
            with open(OUTPUT_JSON, 'r', encoding='utf-8') as f:
                all_data = json.load(f)
            if os.path.exists("checkpoint.txt"):
                with open("checkpoint.txt", "r") as c:
                    start_page = int(c.read().strip())
                print(f"♻️  从第 {start_page + 1} 页继续 (已有 {len(all_data)} 条数据)...")
        except: pass

    if not os.path.exists(INPUT_PDF):
        print(f"找不到 PDF 文件: {INPUT_PDF}")
        return
        
    doc = fitz.open(INPUT_PDF)
    total = len(doc)

    for i in range(start_page, total):
        print(f"\n🚀 处理中: {i+1}/{total}")
        page = doc.load_page(i)
        
        # --- 极限压缩策略：100 DPI + 50 质量 ---
        # 只要字迹能看清，越小的图片消耗配额越少
        pix = page.get_pixmap(dpi=100) 
        img_buffer = io.BytesIO()
        Image.open(io.BytesIO(pix.tobytes("jpeg"))).save(img_buffer, format="JPEG", quality=50)
        
        result = extractor.extract(img_buffer.getvalue())

        if result == "QUOTA_EXHAUSTED":
            print("🛑 额度彻底耗尽。已保存当前进度。请明天再试或增加更多密钥。")
            break
        
        if isinstance(result, list):
            all_data.extend(result)
            with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
                json.dump(all_data, f, indent=4, ensure_ascii=False)
            with open("checkpoint.txt", "w") as c:
                c.write(str(i + 1))
            print(f"   ✅ 提取成功 ({len(result)} 个条目)")
        
        # --- 强制冷却：12 秒一页 ---
        # 这样一分钟最多 5 页，不容易触发 Google 的封禁
        print("   💤 冷却中...")
        time.sleep(12)

    print(f"\n✨ 运行结束。当前总数据量: {len(all_data)}")

if __name__ == "__main__":
    main()