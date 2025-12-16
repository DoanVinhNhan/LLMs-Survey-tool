import os
import json
import time
import google.generativeai as genai
from dotenv import load_dotenv
from google.api_core import retry

load_dotenv()

class GeminiAnalyzer:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("API Key not found!")
        
        genai.configure(api_key=api_key)
        
        # Dùng Flash cho tốc độ và context window lớn (1M tokens)
        self.model = genai.GenerativeModel(
            model_name='gemini-2.0-flash', 
            generation_config={"response_mime_type": "application/json"}
        )
        
        self.output_dir = "data/05_analysis_json"
        os.makedirs(self.output_dir, exist_ok=True)

    @retry.Retry(predicate=retry.if_exception_type((Exception,)), deadline=60)
    def analyze_paper(self, text_content, metadata):
        """Gửi nội dung bài báo cho Gemini phân tích"""
        
        paper_id = metadata.get('id', 'unknown')
        
        # Prompt kỹ thuật cao (Chain-of-Thought implicit)
# PROMPT NÂNG CẤP V2
        prompt = f"""
        You are a Senior Technical Reviewer for top-tier AI conferences (NeurIPS, ICLR, ACL).
        You are currently conducting a systematic survey titled: **"Optimizing LLMs for Sustainability: A Comprehensive Review of Energy Efficiency Methods"**.
        
        Your goal is to critically analyze the provided research paper and extract precise, structured data regarding its contribution to Green AI.

        ### INPUT DATA:
        - **Paper Title**: {metadata.get('title')}
        - **Authors**: {metadata.get('authors')}
        - **Year**: {metadata.get('published_date')}
        
        ### FULL TEXT CONTENT (Truncated):
        {text_content[:100000]} 

        ### ANALYSIS INSTRUCTIONS:
        1.  **Relevance Check**: Determine if this paper STRICTLY contributes to LLM Efficiency or Sustainability. (e.g., General LLM reasoning papers without efficiency metrics are NOT relevant).
        2.  **Categorization**: You must classify the method into ONE primary category from the allowlist provided in the schema.
        3.  **Critical Metric Extraction**: Look for *empirical* evidence. Distinguish between *Theoretical Savings* (e.g., "reduced parameters by 50%") and *Real-world Savings* (e.g., "reduced latency by 200ms on A100").
        4.  **Hardware Precision**: Identify the exact hardware used for training vs. inference.
        5.  **Sustainability Scoring**: Score based on this rubric:
            - **9-10**: Measures actual Energy/Power (Joules, Watts, CO2 emissions) on hardware.
            - **7-8**: Measures Latency/Throughput improvement on real hardware.
            - **5-6**: Reports theoretical reductions (FLOPs, MACs, Parameter count) only.
            - **1-4**: No clear efficiency metrics or irrelevant.

        ### OUTPUT FORMAT (JSON ONLY):
        Return a single valid JSON object. Do not include markdown code blocks.
        {{
            "paper_id": "{paper_id}",
            "is_relevant": true,  // Set to false if not related to Efficiency/Sustainability
            "title_cleaned": "String",
            "taxonomy": {{
                "primary_category": "String (Choose strictly from: [Quantization, Pruning, Knowledge Distillation, Efficient Architecture, System Optimization, Hardware/FPGA, Efficient Training, Data Efficiency])",
                "method_name": "String (e.g., 'BitNet b1.58', 'AWQ', 'FlashAttention-3')",
                "innovation_highlight": "String (Concise 2-sentence summary of the technical novelty)"
            }},
            "hardware_context": {{
                "training_device": "String (e.g., '8x NVIDIA A100 80GB', 'TPU v4' or 'Not Specified')",
                "inference_device": "String (e.g., 'Raspberry Pi 4', 'NVIDIA T4', 'Apple M2' or 'Not Specified')"
            }},
            "quantitative_analysis": {{
                "energy_metric": {{
                    "reported": true/false,
                    "unit": "String (e.g., 'Joules/token', 'Watts', 'kWh', 'CO2eq' or 'N/A')",
                    "improvement_value": "String (e.g., '40% reduction vs LLaMA-2', '120J per query' or 'N/A')"
                }},
                "speed_metric": {{
                    "reported": true/false,
                    "metric_type": "String (e.g., 'Latency', 'Throughput (tok/s)', 'Wall-clock time')",
                    "improvement_value": "String (e.g., '2.5x speedup', '45 tokens/sec')"
                }},
                "memory_metric": {{
                    "reported": true/false,
                    "improvement_value": "String (e.g., 'Model size reduced from 14GB to 4GB', 'Peak memory -30%')"
                }},
                "accuracy_tradeoff": "String (e.g., '0.5% drop in MMLU', 'No significant degradation', 'Slightly better than baseline')"
            }},
            "critical_review": {{
                "sustainability_score": Integer (1-10 based on rubric),
                "main_limitation": "String (Critical flaw or what the authors admitted as future work)",
                "survey_inclusion_verdict": "String (e.g., 'Must Include', 'Maybe', 'Exclude' - based on quality)"
            }}
        }}
        """

        try:
            response = self.model.generate_content(prompt)
            return json.loads(response.text)
        except Exception as e:
            print(f"❌ Analysis failed for {paper_id}: {e}")
            return None

    def save_result(self, data):
        if not data: return
        file_path = os.path.join(self.output_dir, f"{data['paper_id']}_analysis.json")
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)