import json
import os
import glob
from datetime import datetime

def merge_json_files():
    # Thư mục chứa các file json metadata
    input_dir = "./data/02_raw_metadata"
    # Tên file đầu ra
    output_file = os.path.join(input_dir, "master_merged_input.json")
    
    all_papers = {}
    
    # Tìm tất cả file JSON trong thư mục (trừ file master cũ nếu có)
    json_files = glob.glob(os.path.join(input_dir, "*.json"))
    print(f"📂 Found {len(json_files)} JSON files to merge:")
    
    for file in json_files:
        if "master_merged_input.json" in file: 
            continue # Bỏ qua chính nó để tránh loop
            
        print(f"   - Processing: {os.path.basename(file)}")
        try:
            with open(file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    for paper in data:
                        p_id = paper.get('id')
                        
                        # Logic gộp thông minh:
                        # 1. Nếu bài chưa có -> Thêm mới
                        if p_id not in all_papers:
                            all_papers[p_id] = paper
                        else:
                            # 2. Nếu bài đã có, nhưng nguồn mới là 'Awesome' -> Update source (vì Awesome uy tín hơn)
                            if paper.get('source') == 'Awesome-Efficient-LLM':
                                all_papers[p_id]['source'] = 'Awesome-Efficient-LLM'
                                # Cập nhật thêm categories nếu file cũ thiếu
                                if 'categories' in paper and not all_papers[p_id].get('categories'):
                                    all_papers[p_id]['categories'] = paper['categories']

        except Exception as e:
            print(f"⚠️ Error reading {file}: {e}")

    # Chuyển về list và sắp xếp theo ngày xuất bản (Mới nhất lên đầu)
    final_list = list(all_papers.values())
    
    # Hàm sort an toàn (tránh lỗi nếu không có date)
    final_list.sort(key=lambda x: x.get('published_date', '1970-01-01'), reverse=True)
    
    # Lưu file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(final_list, f, indent=4)
        
    print(f"\n✅ MERGE COMPLETE!")
    print(f"   - Total unique papers: {len(final_list)}")
    print(f"   - Output file: {output_file}")

if __name__ == "__main__":
    merge_json_files()