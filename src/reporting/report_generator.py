import os
import json
import re
import sqlite3
import pandas as pd
from datetime import datetime

class ReportGenerator:
    def __init__(self):
        self.input_dir = "./data/05_analysis_json"
        self.output_dir = "./data/07_final2_report"
        os.makedirs(self.output_dir, exist_ok=True)

    def extract_date_from_id(self, paper_id):
        """
        Trích xuất ngày tháng từ arXiv ID (Format: YYMM.NNNNN)
        Ví dụ: 2401.12345 -> 2024-01-01
               2512.09999 -> 2025-12-01
        """
        try:
            # Regex bắt 4 số đầu tiên của ID (YYMM)
            match = re.match(r'^(\d{2})(\d{2})', str(paper_id))
            if match:
                year = f"20{match.group(1)}"
                month = match.group(2)
                # Kiểm tra tháng hợp lệ (01-12)
                if 1 <= int(month) <= 12:
                    return f"{year}-{month}-01"
            
            # Fallback nếu không phải ID chuẩn (ví dụ bài cũ)
            return "2024-01-01" 
        except:
            return "2024-01-01"

    def load_analyzed_data(self):
        all_records = []
        if not os.path.exists(self.input_dir):
            print(f"❌ Directory not found: {self.input_dir}")
            return pd.DataFrame()

        files = [f for f in os.listdir(self.input_dir) if f.endswith('.json')]
        print(f"📊 Found {len(files)} analyzed papers. Extracting dates from IDs...")
        
        for filename in files:
            filepath = os.path.join(self.input_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    # Lấy ID
                    p_id = data.get("paper_id", filename.replace("_analysis.json", ""))
                    
                    # --- KỸ THUẬT PARSE NGÀY TỪ ID ---
                    pub_date = self.extract_date_from_id(p_id)
                    # ---------------------------------

                    flat_record = {
                        "ID": p_id,
                        "Title": data.get("title_cleaned", data.get("title")),
                        "Published_Date": pub_date,  # <--- Cột này giờ đã có dữ liệu chuẩn
                        "Category": data.get("taxonomy", {}).get("primary_category", "Uncategorized"),
                        "Method_Name": data.get("taxonomy", {}).get("method_name"),
                        "Innovation": data.get("taxonomy", {}).get("innovation_highlight"),
                        
                        "Training_HW": data.get("hardware_context", {}).get("training_device", "Not Specified"),
                        "Inference_HW": data.get("hardware_context", {}).get("inference_device", "Not Specified"),
                        
                        "Energy_Reported": 1 if data.get("quantitative_analysis", {}).get("energy_metric", {}).get("reported") else 0,
                        "Energy_Value": data.get("quantitative_analysis", {}).get("energy_metric", {}).get("improvement_value"),
                        
                        "Speed_Reported": 1 if data.get("quantitative_analysis", {}).get("speed_metric", {}).get("reported") else 0,
                        "Speed_Value": data.get("quantitative_analysis", {}).get("speed_metric", {}).get("improvement_value"),
                        
                        "Score": data.get("critical_review", {}).get("sustainability_score", 0),
                        "Verdict": data.get("critical_review", {}).get("survey_inclusion_verdict", "Exclude")
                    }
                    all_records.append(flat_record)
            except Exception as e:
                print(f"⚠️ Error reading {filename}: {e}")
                
        return pd.DataFrame(all_records)

    def export_all_formats(self, df):
        timestamp = datetime.now().strftime("%Y%m%d")
        
        # 1. Export SQLite (Quan trọng nhất để query)
        db_path = os.path.join(self.output_dir, "survey_database.db")
        conn = sqlite3.connect(db_path)
        df.to_sql('papers', conn, if_exists='replace', index=False)
        conn.close()
        print(f"✅ [DB] Saved to: {db_path} (Table: 'papers') - Dates extracted from IDs!")
        
        # 2. Export Excel
        try:
            excel_path = os.path.join(self.output_dir, f"survey_data_{timestamp}.xlsx")
            df.to_excel(excel_path, index=False)
            print(f"✅ [Excel] Saved to: {excel_path}")
        except:
            pass

        # 3. Export CSV
        csv_path = os.path.join(self.output_dir, f"survey_data_{timestamp}.csv")
        df.to_csv(csv_path, index=False)
        print(f"✅ [CSV] Saved to: {csv_path}")

if __name__ == "__main__":
    reporter = ReportGenerator()
    df = reporter.load_analyzed_data()
    
    if not df.empty:
        # In thử vài dòng để kiểm tra ngày tháng
        print("\n🔍 Preview Data (Date Check):")
        print(df[['ID', 'Published_Date']].head(5))
        
        reporter.export_all_formats(df)
    else:
        print("❌ No data found.")