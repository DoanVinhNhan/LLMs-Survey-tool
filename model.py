import google.generativeai as genai
import os

# Đảm bảo bạn đã set API KEY. Nếu chưa set trong biến môi trường thì bỏ comment dòng dưới:
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

print("--- DANH SÁCH MODEL KHẢ DỤNG TRÊN MÁY BẠN ---")

try:
    for m in genai.list_models():
        # Lọc để chỉ hiện các model có khả năng tạo nội dung (chat/text)
        if 'generateContent' in m.supported_generation_methods:
            print(f"- {m.name}")
except Exception as e:
    print(f"Lỗi khi lấy danh sách: {e}")