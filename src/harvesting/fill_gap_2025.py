import arxiv
import json
import os
from datetime import datetime

class GapFiller2025:
    def __init__(self):
        self.output_dir = "data/02_raw_metadata"
        os.makedirs(self.output_dir, exist_ok=True)
        
    def harvest_2025_gap(self):
        # Chia nhỏ khoảng thời gian bị thiếu (Tháng 1 đến Tháng 10 năm 2025)
        # Format: YYYYMMDDHHMM
        # Chúng ta chia làm 3 đợt quét lớn để lấy đủ dữ liệu
        periods = [
            ("202501010000", "202503312359", "Q1_2025"),
            ("202504010000", "202506302359", "Q2_2025"),
            ("202507010000", "202509302359", "Q3_2025"),
            ("202510010000", "202510312359", "Oct_2025") 
        ]
        
        # Query rộng để bắt các bài quan trọng nhất trong giai đoạn này
        # Lọc các bài thuộc Computer Science (CS) và có keyword về LLM + Efficiency
        base_query = '(cat:cs.CL OR cat:cs.LG OR cat:cs.AR) AND (abs:"LLM" OR abs:"Large Language Model") AND (abs:"efficiency" OR abs:"energy" OR abs:"compression" OR abs:"quantization" OR abs:"speculative decoding")'
        
        client = arxiv.Client(page_size=100, delay_seconds=3.0, num_retries=3)
        all_results = []

        print("🚀 Starting Gap Filling for 2025 (Jan - Oct)...")
        
        for start_date, end_date, label in periods:
            query = f"{base_query} AND submittedDate:[{start_date} TO {end_date}]"
            print(f"   Scanning {label}...")
            
            # Lấy 100 bài quan trọng nhất (theo độ liên quan) cho mỗi quý
            # Tổng cộng sẽ thêm được khoảng 400 bài rải đều
            search = arxiv.Search(
                query=query,
                max_results=100, 
                sort_by=arxiv.SortCriterion.Relevance 
            )
            
            try:
                results = list(client.results(search))
                print(f"   -> Found {len(results)} papers in {label}")
                
                for r in results:
                    paper = {
                        "id": r.entry_id.split('/')[-1],
                        "title": r.title,
                        "published_date": r.published.strftime("%Y-%m-%d"),
                        "authors": [a.name for a in r.authors],
                        "summary": r.summary.replace("\n", " "),
                        "pdf_url": r.pdf_url,
                        "primary_category": r.primary_category,
                        "source": f"GapFill_{label}"
                    }
                    all_results.append(paper)
            except Exception as e:
                print(f"⚠️ Error fetching {label}: {e}")

        # Lưu file riêng
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(self.output_dir, f"gap_2025_papers_{timestamp}.json")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=4)
            
        print(f"\n✅ Fetched {len(all_results)} papers to fill the 2025 gap.")
        print(f"📂 Saved to: {output_file}")

if __name__ == "__main__":
    filler = GapFiller2025()
    filler.harvest_2025_gap()