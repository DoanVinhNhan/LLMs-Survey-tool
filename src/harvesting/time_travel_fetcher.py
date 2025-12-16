import arxiv
import json
import os
from datetime import datetime
from tqdm import tqdm

class TimeTravelFetcher:
    def __init__(self):
        self.output_dir = "data/02_raw_metadata"
        os.makedirs(self.output_dir, exist_ok=True)
        
    def harvest_2024(self):
        # Định nghĩa các khoảng thời gian (Quarters) của năm 2024
        # Format: YYYYMMDDHHMM
        periods = [
            ("202401010000", "202403312359", "Q1_2024"),
            ("202404010000", "202406302359", "Q2_2024"),
            ("202407010000", "202409302359", "Q3_2024"),
            ("202410010000", "202412312359", "Q4_2024")
        ]
        
        # Từ khóa quan trọng (Rút gọn để query không quá dài)
        base_query = '(cat:cs.CL OR cat:cs.LG) AND (abs:"LLM" OR abs:"Large Language Model") AND (abs:"efficiency" OR abs:"energy" OR abs:"compression" OR abs:"quantization")'
        
        client = arxiv.Client(page_size=100, delay_seconds=3.0, num_retries=3)
        all_results = []

        print("🚀 Starting Time-Travel Harvest for Year 2024...")
        
        for start_date, end_date, label in periods:
            # Query theo date range
            query = f"{base_query} AND submittedDate:[{start_date} TO {end_date}]"
            
            print(f"   Scanning {label}...")
            search = arxiv.Search(
                query=query,
                max_results=100, # Lấy 100 bài top mỗi quý -> Tổng 400 bài 2024
                sort_by=arxiv.SortCriterion.Relevance # Lấy bài liên quan nhất trong quý đó
            )
            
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
                    "source": f"TimeTravel_{label}"
                }
                all_results.append(paper)

        # Lưu kết quả
        timestamp = datetime.now().strftime("%Y%m%d")
        output_file = os.path.join(self.output_dir, f"history_2024_papers_{timestamp}.json")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=4)
            
        print(f"\n✅ Total 2024 papers fetched: {len(all_results)}")
        print(f"📂 Saved to: {output_file}")

if __name__ == "__main__":
    fetcher = TimeTravelFetcher()
    fetcher.harvest_2024()