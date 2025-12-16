import arxiv
import json
import os
import time
from datetime import datetime
from tqdm import tqdm

class ArxivHarvester:
    def __init__(self, taxonomy_path="data/01_taxonomy"):
        self.taxonomy_path = taxonomy_path
        self.output_dir = "data/02_raw_metadata"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Tìm file taxonomy mới nhất
        files = sorted(os.listdir(taxonomy_path), reverse=True)
        if not files:
            raise FileNotFoundError("❌ Không tìm thấy file Taxonomy nào trong data/01_taxonomy")
        
        self.taxonomy_file = os.path.join(taxonomy_path, files[0])
        print(f"📂 Loading taxonomy from: {self.taxonomy_file}")
        
        with open(self.taxonomy_file, 'r', encoding='utf-8') as f:
            self.taxonomy = json.load(f)

    def build_query(self, topic_entry):
        """
        Xây dựng query string chuẩn cho thư viện arxiv
        Ví dụ: (ti:BitNet OR ti:"1-bit") AND (cat:cs.CL OR cat:cs.LG)
        """
        keywords = topic_entry.get("keywords", [])
        categories = topic_entry.get("arxiv_categories", ["cs.CL", "cs.LG"])
        
        # Chiến thuật: Tìm keyword trong Title (ti) hoặc Abstract (abs)
        # Để đảm bảo độ chính xác, ưu tiên tìm trong Title trước cho các keyword mạnh
        keyword_part = " OR ".join([f'all:"{kw}"' for kw in keywords])
        
        # Giới hạn category để tránh rác từ Vật lý/Toán học
        cat_part = " OR ".join([f'cat:{cat}' for cat in categories])
        
        # Query cuối cùng
        full_query = f"({keyword_part}) AND ({cat_part})"
        return full_query

    def harvest(self, max_results_per_topic=50):
        all_papers = {} # Dùng dict để tự động khử trùng lặp theo ID
        
        client = arxiv.Client(
            page_size=100,
            delay_seconds=3.0, # Rate limit lịch sự
            num_retries=3
        )

        queries = self.taxonomy["search_queries"]
        print(f"🚀 Bắt đầu quét {len(queries)} chủ đề từ arXiv...")

        for entry in tqdm(queries, desc="Scanning Topics"):
            topic_name = entry["topic"]
            query_str = self.build_query(entry)
            
            # Chỉ lấy bài từ 2024-2025
            # Lưu ý: API arxiv không filter date trực tiếp trong query string tốt, 
            # nên ta lọc thủ công sau khi fetch.
            
            search = arxiv.Search(
                query=query_str,
                max_results=max_results_per_topic,
                sort_by=arxiv.SortCriterion.SubmittedDate,
                sort_order=arxiv.SortOrder.Descending
            )

            results = list(client.results(search))
            
            count_new = 0
            for r in results:
                # Lọc năm 2024 - 2025
                if r.published.year < 2024:
                    continue
                
                paper_id = r.entry_id.split('/')[-1] # Lấy ID version (e.g., 2401.12345v1)
                
                if paper_id not in all_papers:
                    all_papers[paper_id] = {
                        "id": paper_id,
                        "title": r.title,
                        "published_date": r.published.strftime("%Y-%m-%d"),
                        "authors": [a.name for a in r.authors],
                        "summary": r.summary.replace("\n", " "),
                        "pdf_url": r.pdf_url,
                        "primary_category": r.primary_category,
                        "categories": r.categories,
                        "matched_topics": [topic_name] # Ghi nhận bài này thuộc topic nào
                    }
                    count_new += 1
                else:
                    # Nếu bài đã tồn tại, bổ sung thêm topic vào danh sách
                    if topic_name not in all_papers[paper_id]["matched_topics"]:
                        all_papers[paper_id]["matched_topics"].append(topic_name)
            
            # print(f"  - '{topic_name}': found {count_new} relevant papers (2024-2025)")

        # Lưu kết quả
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(self.output_dir, f"arxiv_papers_{timestamp}.json")
        
        results_list = list(all_papers.values())
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results_list, f, indent=4)
            
        print(f"\n✅ Thu thập xong! Tổng số bài unique: {len(results_list)}")
        print(f"📂 Dữ liệu đã lưu tại: {output_file}")
        return output_file

if __name__ == "__main__":
    harvester = ArxivHarvester()
    harvester.harvest(max_results_per_topic=30) 
    # Mẹo: Để 30 bài/topic x 30 topic = ~900 bài (sau lọc trùng còn khoảng 200-300 bài chất lượng)