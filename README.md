🛒 KaufArrange - 达姆施塔特超市省钱助手



KaufArrange 是一个基于 Telegram 的智能购物助手，旨在通过 AI 技术帮助用户对比德国超市（如 Aldi, Lidl）的每周特价海报，并自动制定最省钱的购物清单方案。



🌟 核心功能



AI 海报识别：利用 Google Gemini 2.0/1.5 Flash 模型，自动解析 40+ 页的超市 PDF 海报，提取食品特价数据。



智能清单搜索：支持单品查询或多行清单比价。



购物路径优化：自动将清单拆分为“去 Aldi 买”和“去 Lidl 买”，并估算总价。



模糊匹配：支持 Pak Choi 等多单词商品的智能识别。



🛠️ 技术栈



语言: Python 3.10+



AI 引擎: Google Gemini API (google-genai)



PDF 处理: PyMuPDF (fitz)



机器人框架: pyTelegramBotAPI



数据存储: JSON (支持断点续传)



🚀 快速开始



1\. 安装依赖



pip install pyTelegramBotAPI google-genai PyMuPDF Pillow





2\. 数据采集



将超市海报命名为 aldi\_test.pdf 放入根目录，并运行：



python process\_pdf\_v4.py





程序会自动生成 weekly\_offers.json。如果触发额度限制，程序会自动保存进度，明天继续运行即可。



3\. 启动 Bot



确保 weekly\_offers.json 已生成，然后运行：



python telegram\_bot\_v3.py





在 Telegram 中搜索并调起你的 Bot 即可开始使用。



📅 开发计划 (Roadmap)



\[x] 多行清单识别逻辑



\[x] 多单词商品匹配优化 (V3.1)



\[x] 多 API Key 轮换机制 (V4.0)



\[ ] 增加更多超市支持 (Rewe, Edeka)



\[ ] 图像识别：直接给 Bot 发送购物小票进行比价



本项目仅供学习与个人省钱使用。

