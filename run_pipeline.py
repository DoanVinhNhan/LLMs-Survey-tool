import json
import os
import time
import concurrent.futures
from tqdm import tqdm
from src.processing.pdf_processor import PDFProcessor
from src.analysis.gemini_analyzer import GeminiAnalyzer

# Khởi tạo global processor để các luồng dùng chung
# Lưu ý: Các class này cần thread-safe (thường request và gemini client đều safe)
processor = PDFProcessor()
analyzer = GeminiAnalyzer()

def process_single_paper(paper):
    """Hàm xử lý cho 1 bài báo (để chạy trong thread)"""
    paper_id = paper.get('id')
    pdf_url = paper.get('pdf_url')
    
    # 1. Check nhanh: Nếu đã có kết quả phân tích JSON rồi thì bỏ qua ngay
    analysis_path = os.path.join("data/05_analysis_json", f"{paper_id}_analysis.json")
    if os.path.exists(analysis_path):
        return "skipped"

    # 2. Tải & Extract Text (I/O Bound)
    # Check nếu đã có text rồi thì load luôn cho nhanh
    text_path = os.path.join("data/04_extracted_text", f"{paper_id}.txt")
    if os.path.exists(text_path):
        with open(text_path, 'r', encoding='utf-8') as f:
            text_content = f.read()
    else:
        # Nếu chưa có text thì mới tải PDF
        pdf_path = processor.download_pdf(pdf_url, paper_id)
        if not pdf_path:
            return "download_failed"
        
        text_content = processor.extract_text_from_pdf(pdf_path, paper_id)
    
    if not text_content or len(text_content) < 500:
        return "text_empty"

    # 3. Gọi Gemini Phân tích (Network Bound)
    try:
        analysis_result = analyzer.analyze_paper(text_content, paper)
        if analysis_result:
            analyzer.save_result(analysis_result)
            return "success"
        else:
            return "analysis_failed"
    except Exception as e:
        # Tenacity trong analyzer đã handle retry, nếu ra đến đây là lỗi nặng
        return f"error: {str(e)}"

def main():
    INPUT_FILE = "./data/02_raw_metadata/master_merged_input.json"

    if not os.path.exists(INPUT_FILE):
        print(f"❌ Không tìm thấy file input: {INPUT_FILE}")
        return

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        papers = json.load(f)

    print(f"🔥 Found {len(papers)} papers. Starting High-Speed Parallel Pipeline...")

    # CẤU HÌNH TỐC ĐỘ
    # Bạn có 150 RPM. Giả sử mỗi request mất trung bình 5-10s để Gemini trả lời.
    # 20 workers là con số an toàn để đạt ~100-120 RPM mà không bị overload.
    MAX_WORKERS = 20
    
    success_count = 0
    skipped_count = 0
    error_count = 0

    # Sử dụng ThreadPoolExecutor để chạy song song
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit tất cả các job vào pool
        # Tạo dictionary để map future với paper_id (để debug nếu cần)
        future_to_paper = {executor.submit(process_single_paper, paper): paper['id'] for paper in papers}
        
        # Sử dụng tqdm để theo dõi tiến độ khi các luồng hoàn thành (as_completed)
        for future in tqdm(concurrent.futures.as_completed(future_to_paper), total=len(papers), desc="Analyzing"):
            paper_id = future_to_paper[future]
            try:
                status = future.result()
                if status == "success":
                    success_count += 1
                elif status == "skipped":
                    skipped_count += 1
                else:
                    error_count += 1
            except Exception as exc:
                print(f"Paper {paper_id} generated an exception: {exc}")
                error_count += 1

    print(f"\n✅ Pipeline completed!")
    print(f"   - Success: {success_count}")
    print(f"   - Skipped (Already done): {skipped_count}")
    print(f"   - Errors/Empty: {error_count}")

if __name__ == "__main__":
    main()