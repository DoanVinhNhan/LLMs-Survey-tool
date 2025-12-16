import os
import requests
import fitz  # PyMuPDF
import re
import time
from tqdm import tqdm

class PDFProcessor:
    def __init__(self):
        self.pdf_dir = "data/03_pdfs"
        self.text_dir = "data/04_extracted_text"
        os.makedirs(self.pdf_dir, exist_ok=True)
        os.makedirs(self.text_dir, exist_ok=True)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Research/1.0"
        }

    def download_pdf(self, url, paper_id):
        """Tải PDF từ arXiv hoặc URL khác"""
        pdf_path = os.path.join(self.pdf_dir, f"{paper_id}.pdf")
        
        # Nếu file đã tồn tại thì bỏ qua
        if os.path.exists(pdf_path):
            return pdf_path

        try:
            # Arxiv PDF URL fix (chuyển /abs/ thành /pdf/)
            if "arxiv.org/abs" in url:
                url = url.replace("abs", "pdf")
            if "arxiv.org" in url and not url.endswith(".pdf"):
                url += ".pdf"

            response = requests.get(url, headers=self.headers, timeout=30)
            if response.status_code == 200:
                with open(pdf_path, 'wb') as f:
                    f.write(response.content)
                time.sleep(1) # Rate limit nhẹ
                return pdf_path
            else:
                print(f"⚠️ Cannot download {paper_id}: Status {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ Error downloading {paper_id}: {e}")
            return None

    def extract_text_from_pdf(self, pdf_path, paper_id):
        """Chuyển PDF thành text, loại bỏ References để tiết kiệm token"""
        text_path = os.path.join(self.text_dir, f"{paper_id}.txt")
        
        # Nếu đã có text thì trả về nội dung luôn
        if os.path.exists(text_path):
            with open(text_path, 'r', encoding='utf-8') as f:
                return f.read()

        try:
            doc = fitz.open(pdf_path)
            full_text = ""
            for page in doc:
                full_text += page.get_text()
            
            # Cắt bỏ phần References (Thường bắt đầu bằng "References" hoặc "Bibliography")
            # Tìm vị trí cuối cùng của từ khóa để tránh cắt nhầm trong nội dung
            # Đơn giản hóa: Cắt từ "References" lớn nằm ở cuối
            match = re.search(r'\nReferences\n', full_text, re.IGNORECASE)
            if match:
                full_text = full_text[:match.start()]
            
            # Save text
            with open(text_path, 'w', encoding='utf-8') as f:
                f.write(full_text)
                
            return full_text
        except Exception as e:
            print(f"❌ Error parsing PDF {paper_id}: {e}")
            return None