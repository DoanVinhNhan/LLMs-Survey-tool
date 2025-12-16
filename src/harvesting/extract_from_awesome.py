import os
import re
import arxiv
import json
from datetime import datetime

class AwesomeExtractor:
    def __init__(self):
        # Đường dẫn cụ thể tới folder Awesome-Efficient-LLM dựa trên tree bạn gửi
        self.target_dir = "./data/Awesome-Efficient-LLM"
        self.output_dir = "./data/02_raw_metadata"
        os.makedirs(self.output_dir, exist_ok=True)

    def extract_arxiv_ids(self):
        arxiv_ids = set()
        
        # Regex cải tiến:
        # 1. Bắt buộc có arxiv.org
        # 2. Chấp nhận cả http/https hoặc không
        # 3. Bắt cả /abs/ và /pdf/
        # 4. Lấy ID dạng 2401.12345 hoặc 2401.12345v1
        pattern = r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})(?:v\d+)?"
        
        print(f"🔍 Scanning directory: '{self.target_dir}'...")
        
        if not os.path.exists(self.target_dir):
            print(f"❌ Error: Directory '{self.target_dir}' not found.")
            print("   Make sure you are running this script from the project root.")
            return []

        count_files = 0
        for root, dirs, files in os.walk(self.target_dir):
            for file in files:
                if file.endswith(".md"):
                    count_files += 1
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            # Tìm tất cả link khớp regex
                            ids = re.findall(pattern, content)
                            if ids:
                                # print(f"  - {file}: Found {len(ids)} IDs")
                                arxiv_ids.update(ids)
                    except Exception as e:
                        print(f"⚠️ Error reading {file}: {e}")
        
        print(f"✅ Scanned {count_files} Markdown files.")
        print(f"✅ Found {len(arxiv_ids)} unique arXiv IDs.")
        return list(arxiv_ids)

    def fetch_metadata(self, arxiv_ids):
        if not arxiv_ids:
            print("⚠️ No IDs found to fetch.")
            return

        client = arxiv.Client(page_size=100, delay_seconds=3.0, num_retries=3)
        
        # Lọc bớt ID cũ (chỉ lấy bài đầu số 23, 24, 25... tức là từ năm 2023 trở lại đây)
        # ID arxiv format YYMM.NNNNN. 23xx = 2023, 24xx = 2024.
        recent_ids = [aid for aid in arxiv_ids if aid.startswith(("23", "24", "25"))]
        print(f"🔍 Filtered {len(arxiv_ids)} -> {len(recent_ids)} recent papers (2023-2025).")
        
        chunk_size = 100
        all_papers = []
        
        print(f"🚀 Fetching metadata for {len(recent_ids)} papers...")
        
        for i in range(0, len(recent_ids), chunk_size):
            chunk = recent_ids[i:i + chunk_size]
            try:
                search = arxiv.Search(id_list=chunk)
                results = list(client.results(search))
                
                for r in results:
                    paper = {
                        "id": r.entry_id.split('/')[-1],
                        "title": r.title,
                        "published_date": r.published.strftime("%Y-%m-%d"),
                        "authors": [a.name for a in r.authors],
                        "summary": r.summary.replace("\n", " "),
                        "pdf_url": r.pdf_url,
                        "primary_category": r.primary_category,
                        "categories": r.categories,
                        "source": "Awesome-Efficient-LLM"
                    }
                    all_papers.append(paper)
                print(f"   -> Batch {i//chunk_size + 1}: Fetched {len(results)} papers")
            except Exception as e:
                print(f"⚠️ Error batch {i}: {e}")

        # Lưu file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(self.output_dir, f"awesome_papers_fetched_{timestamp}.json")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_papers, f, indent=4)
        print(f"\n✅ Saved to: {output_file}")

if __name__ == "__main__":
    extractor = AwesomeExtractor()
    ids = extractor.extract_arxiv_ids()
    extractor.fetch_metadata(ids)