import os
import json
import google.generativeai as genai
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

class TaxonomyGenerator:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model_name = "gemini-2.5-pro"
        if not self.api_key:
            raise ValueError("❌ GEMINI_API_KEY not found in .env file")
        
        genai.configure(api_key=self.api_key)
        # Sử dụng model Pro để có khả năng reasoning tốt nhất cho Taxonomy
        self.model = genai.GenerativeModel(self.model_name)
        
        # Output directory
        self.output_dir = "data/01_taxonomy"
        os.makedirs(self.output_dir, exist_ok=True)

    def _get_seed_context(self):
        """
        Trích xuất các thuật ngữ cốt lõi từ phân tích Awesome-LLM & Paper trends.
        Đây là 'Knowledge Injection' giúp Gemini không bị 'hallucination'.
        """
        return """
        Core Categories & Trending Techniques (2024-2025):
        1. Model Compression:
           - Quantization: 1-bit LLMs (BitNet b1.58), 2-bit quantization, AWQ, GPTQ, SpQR.
           - Pruning: Structured Pruning (LLM-Pruner), Unstructured Sparsity (Wanda), Contextual Sparsity (Deja Vu).
           - Knowledge Distillation: White-box vs Black-box KD, Step-by-step distillation.
        
        2. Efficient Architectures (Non-Transformer):
           - State Space Models (SSMs): Mamba, Mamba-2, Hymba (Hybrid Heads), RWKV.
           - Linear Attention: RWKV, RetNet.
           - Mixture-of-Experts (MoE): Sparse MoE, Mixtral, Qwen-MoE, Expert Offloading.
        
        3. Efficient Inference (System Level):
           - Speculative Decoding: Medusa, EAGLE, Lookahead decoding.
           - KV Cache Optimization: PagedAttention (vLLM), KV Cache Quantization/Compression (H2O).
           - Attention Optimization: FlashAttention-3, Ring Attention (for long context).
        
        4. Hardware & Sustainability:
           - Metrics: Energy consumption (Joules/token), Carbon footprint, FLOPs efficiency.
           - Edge Deployment: LLM on Mobile/Edge (MobileLLM), NPU optimization.
        """

    def generate_search_queries(self):
        """
        Gọi Gemini để tạo ra danh sách search queries tối ưu.
        """
        print("🚀 Generating taxonomy and search queries with Gemini...")
        
        seed_context = self._get_seed_context()
        current_year = datetime.now().year

        prompt = f"""
        You are an AI Research Scientist specializing in "Green AI" and "Sustainable LLMs".
        Your goal is to prepare a comprehensive search strategy for a Survey Paper titled:
        "Optimizing LLMs for Sustainability: A Comprehensive Review of Energy Efficiency Methods (2024-2025)".

        Target Venues: NeurIPS 2024, ICLR 2025, ACL 2024/2025, NAACL 2025, ICML 2024.

        Use the provided SEED CONTEXT below to understand the technical depth required.
        
        SEED CONTEXT:
        {seed_context}

        TASK:
        Generate a structured JSON containing diverse and specific search queries to find the most relevant papers.
        The queries should cover different aspects: architectural changes, quantization, system optimizations, and benchmarking.

        OUTPUT FORMAT (JSON):
        {{
            "taxonomy_version": "1.0",
            "search_queries": [
                {{
                    "topic": "Topic Name (e.g., 1-bit Architectures)",
                    "rationale": "Why this is relevant for sustainability?",
                    "google_scholar_queries": [
                        "exact search phrase 1",
                        "exact search phrase 2"

                    ],
                    "arxiv_categories": ["cs.CL", "cs.LG"],
                    "keywords": ["keyword1", "keyword2"]
                }},
                ... (generate 30-35 distinct topics)
            ]
        }}

        REQUIREMENTS:
        1. Queries must focus on ENERGY EFFICIENCY, LOW RESOURCE, and SUSTAINABILITY.
        2. Include specific years (2024, 2025) in some queries.
        3. Include specific "hot" terms like 'Mamba', 'BitNet', 'Speculative Decoding'.
        4. Do NOT output markdown code blocks (```json), just the raw JSON string.
        """

        try:
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.2, # Low temperature for consistent/structured output
                    response_mime_type="application/json"
                )
            )
            
            taxonomy_data = json.loads(response.text)
            
            # Save to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"taxonomy_{timestamp}.json"
            filepath = os.path.join(self.output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(taxonomy_data, f, indent=4)
                
            print(f"✅ Taxonomy generated and saved to: {filepath}")
            return taxonomy_data

        except Exception as e:
            print(f"❌ Error generating taxonomy: {e}")
            return None

if __name__ == "__main__":
    generator = TaxonomyGenerator()
    generator.generate_search_queries()