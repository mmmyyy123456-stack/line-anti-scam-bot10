from flask import Flask, request, abort
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import Configuration, ApiClient, MessagingApi, ReplyMessageRequest, TextMessage
from linebot.v3.webhooks import MessageEvent, TextMessageContent
from transformers import BertTokenizer, BertForSequenceClassification
import torch

app = Flask(__name__)

# LINE 金鑰
CHANNEL_ACCESS_TOKEN = '6eQOgN2Q+O0o6uw9B8WjenAEYHWCT0DkAeRrd2Wv4Xvpel1Qt5eeuwvRXtu03qRp6dJ9GubV1a8fDIpYqLFC3UJVAbdiSuckaWpCmTmnjJfQ6S1hWZOa9LRPJgjFeDviivZXO67DgeaKJObzYI4kGQdB04t89/1O/w1cDnyilFU='
CHANNEL_SECRET = '0d9280f367f9b40e955d0e594e62965a'

# 載入 BERT 模型（請確認路徑正確）
tokenizer = BertTokenizer.from_pretrained('./bert_model')
model = BertForSequenceClassification.from_pretrained('./bert_model')
model.eval()  # 設定為評估模式

configuration = Configuration(access_token=CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(CHANNEL_SECRET)

def predict(text):
    """回傳 '詐騙' 或 '正常'"""
    inputs = tokenizer(text, return_tensors='pt', truncation=True, max_length=128, padding=True)
    with torch.no_grad():
        outputs = model(**inputs)
    pred = torch.argmax(outputs.logits, dim=1).item()
    return '詐騙' if pred == 1 else '正常'

@app.route("/callback", methods=['POST'])
def callback():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return 'OK'

@handler.add(MessageEvent, message=TextMessageContent)
def handle_message(event):
    user_message = event.message.text
    result = predict(user_message)
    
    if result == '詐騙':
        reply_text = f"【高風險】這封簡訊可能是詐騙，請小心！\n內容：{user_message}"
    else:
        reply_text = f"【正常】這看起來是正常訊息。\n內容：{user_message}"
    
    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=reply_text)]
            )
        )

if __name__ == "__main__":
    app.run(port=5000)