"""
JD Configuration — Pre-extracted features from job_description.docx

This module encodes the structured understanding of the Redrob Senior AI Engineer
job description. Rather than parsing the JD at runtime, we pre-extract the key
signals, requirements, and anti-patterns to enable fast, deterministic scoring.

The JD is for: Senior AI Engineer — Founding Team at Redrob AI (Series A)
"""

# ============================================================================
# Role identity
# ============================================================================
JOB_TITLE = "Senior AI Engineer"
COMPANY = "Redrob AI"
EXPERIENCE_RANGE = (5, 9)  # years — ideal band
EXPERIENCE_SOFT_MIN = 4    # will consider with strong signals
EXPERIENCE_SOFT_MAX = 12   # will consider with strong signals

# ============================================================================
# Location preferences  
# ============================================================================
PREFERRED_LOCATIONS = [
    "pune", "noida", "hyderabad", "mumbai", "delhi", "ncr",
    "delhi ncr", "gurgaon", "gurugram", "new delhi", "bengaluru",
    "bangalore", "chennai"
]
PREFERRED_COUNTRIES = ["india"]
WORK_MODE = "hybrid"  # hybrid-flexible
WILLING_TO_RELOCATE_BONUS = True

# Notice period preferences (days)
NOTICE_IDEAL_MAX = 30
NOTICE_ACCEPTABLE_MAX = 60
NOTICE_PENALTY_THRESHOLD = 90

# ============================================================================
# MUST-HAVE skills (production experience required)
# The JD explicitly lists these as non-negotiable
# ============================================================================
MUST_HAVE_SKILLS = [
    # Embeddings & retrieval
    "sentence-transformers", "sentence transformers", "embeddings",
    "openai embeddings", "bge", "e5", "embedding", "text embeddings",
    "semantic search", "dense retrieval", "neural retrieval",
    
    # Vector databases / hybrid search
    "pinecone", "weaviate", "qdrant", "milvus", "opensearch",
    "elasticsearch", "faiss", "vector database", "vector search",
    "hybrid search", "vector db",
    
    # Python (strong)
    "python",
    
    # Ranking evaluation
    "ndcg", "mrr", "map", "ranking evaluation", "a/b testing",
    "information retrieval", "search evaluation", "ranking systems",
    "learning to rank", "evaluation framework",
]

# ============================================================================
# NICE-TO-HAVE skills (bonus but not required)
# ============================================================================
NICE_TO_HAVE_SKILLS = [
    # LLM fine-tuning
    "lora", "qlora", "peft", "fine-tuning", "fine tuning",
    "fine-tuning llms", "llm fine-tuning", "model fine-tuning",
    
    # Learning to rank
    "xgboost", "lightgbm", "learning-to-rank", "learning to rank",
    "l2r", "lambdamart", "ranknet",
    
    # HR-tech / marketplace
    "hr-tech", "recruiting", "talent", "marketplace", "matching",
    "recommendation system", "recommender",
    
    # Distributed systems
    "distributed systems", "kubernetes", "docker", "microservices",
    "large-scale", "inference optimization", "mlops",
    
    # Open source
    "open source", "open-source", "github",
]

# ============================================================================
# Core AI/ML skill categories — semantic groups
# These represent the REAL skills the JD wants, grouped by domain
# ============================================================================
CORE_SKILL_GROUPS = {
    "nlp_retrieval": {
        "weight": 1.0,  # Highest priority
        "keywords": [
            "nlp", "natural language processing", "information retrieval",
            "text mining", "text classification", "named entity recognition",
            "ner", "sentiment analysis", "text generation", "transformers",
            "bert", "gpt", "llm", "large language model", "rag",
            "retrieval augmented generation", "semantic search",
            "bm25", "tf-idf", "search", "retrieval", "ranking",
            "re-ranking", "reranking",
        ],
    },
    "ml_engineering": {
        "weight": 0.9,
        "keywords": [
            "machine learning", "ml", "deep learning", "neural networks",
            "pytorch", "tensorflow", "scikit-learn", "sklearn",
            "model training", "model deployment", "mlops", "ml pipeline",
            "feature engineering", "model evaluation", "hyperparameter tuning",
            "supervised learning", "classification", "regression",
        ],
    },
    "embeddings_vectors": {
        "weight": 1.0,  # Explicitly required
        "keywords": [
            "embeddings", "sentence-transformers", "sentence transformers",
            "word2vec", "word embeddings", "vector", "vector database",
            "pinecone", "weaviate", "qdrant", "milvus", "faiss",
            "opensearch", "elasticsearch", "similarity search",
            "approximate nearest neighbor", "ann", "hnsw",
        ],
    },
    "llm_finetuning": {
        "weight": 0.7,  # Nice to have
        "keywords": [
            "fine-tuning", "fine tuning", "lora", "qlora", "peft",
            "instruction tuning", "rlhf", "dpo", "prompt engineering",
            "langchain", "llamaindex", "huggingface", "hugging face",
        ],
    },
    "data_engineering": {
        "weight": 0.5,  # Supportive
        "keywords": [
            "data pipeline", "etl", "airflow", "spark", "pyspark",
            "kafka", "data warehouse", "sql", "nosql", "mongodb",
            "redis", "data modeling", "dbt", "snowflake", "bigquery",
        ],
    },
    "software_engineering": {
        "weight": 0.6,
        "keywords": [
            "python", "api", "rest", "fastapi", "flask", "django",
            "git", "ci/cd", "testing", "unit testing", "code review",
            "system design", "microservices", "docker", "kubernetes",
            "aws", "gcp", "azure", "cloud",
        ],
    },
}

# ============================================================================
# RELEVANT title patterns — titles that suggest actual fit
# Ordered by relevance (higher index = more relevant)
# ============================================================================
HIGHLY_RELEVANT_TITLES = [
    "ai engineer", "ml engineer", "machine learning engineer",
    "senior ai engineer", "senior ml engineer",
    "senior machine learning engineer", "lead ai engineer",
    "lead ml engineer", "principal ai engineer",
    "nlp engineer", "search engineer", "ranking engineer",
    "retrieval engineer", "recommendation engineer",
    "applied scientist", "research engineer",
    "data scientist", "senior data scientist",
    "ml architect", "ai architect",
]

MODERATELY_RELEVANT_TITLES = [
    "data engineer", "backend engineer", "software engineer",
    "senior software engineer", "full stack engineer",
    "platform engineer", "infrastructure engineer",
    "devops engineer", "senior data engineer",
    "analytics engineer", "frontend engineer",
    "cloud engineer", "java developer", ".net developer",
    "qa engineer", "sre",
]

IRRELEVANT_TITLES = [
    "marketing manager", "hr manager", "operations manager",
    "accountant", "sales executive", "content writer",
    "graphic designer", "customer support", "business analyst",
    "project manager", "civil engineer", "mechanical engineer",
    "product manager", "ui designer", "ux designer",
]

# ============================================================================
# CONSULTING company penalty
# JD explicitly says: "People who have ONLY worked at consulting firms
# (TCS, Infosys, Wipro, Accenture, Cognizant, Capgemini, etc.) — we've 
# had bad fit experiences."
# ============================================================================
CONSULTING_COMPANIES = {
    "tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini",
    "deloitte", "kpmg", "ey", "pwc", "hcl", "tech mahindra",
    "mindtree", "mphasis", "l&t infotech", "ltimindtree",
    "hexaware", "persistent", "cyient", "zensar",
}

# ============================================================================
# Industry relevance
# ============================================================================
HIGHLY_RELEVANT_INDUSTRIES = {
    "artificial intelligence", "machine learning", "ai/ml",
    "software", "technology", "saas", "internet", "fintech",
    "e-commerce", "hr-tech", "recruiting", "talent",
}

MODERATELY_RELEVANT_INDUSTRIES = {
    "it services", "data analytics", "cloud computing",
    "cybersecurity", "edtech", "healthtech",
}

# ============================================================================
# Education relevance
# ============================================================================
RELEVANT_FIELDS = {
    "computer science", "cs", "artificial intelligence", "machine learning",
    "data science", "information technology", "it", "mathematics",
    "statistics", "computational linguistics", "nlp",
    "electrical engineering", "electronics", "ece",
    "software engineering",
}

TIER_SCORES = {
    "tier_1": 1.0,
    "tier_2": 0.75,
    "tier_3": 0.5,
    "tier_4": 0.25,
    "unknown": 0.3,
}

DEGREE_SCORES = {
    "ph.d": 1.0, "phd": 1.0,
    "m.tech": 0.9, "m.e.": 0.85, "m.s.": 0.85, "m.sc": 0.8,
    "mba": 0.5,
    "b.tech": 0.7, "b.e.": 0.65, "b.sc": 0.6,
}

# ============================================================================
# Semantic JD summary for embedding comparison
# This is the "meaning" of the JD compressed into key sentences
# ============================================================================
JD_SUMMARY_FOR_EMBEDDING = """
Senior AI Engineer at a Series A AI-native talent intelligence platform.
Building ranking, retrieval, and matching systems for recruiting.
Production experience with embeddings-based retrieval, vector databases, 
and hybrid search infrastructure. Strong Python. Evaluation frameworks 
for ranking systems including NDCG, MRR, MAP. Experience shipping 
end-to-end ranking, search, or recommendation systems to real users.
Applied ML/AI roles at product companies, not pure services.
Semantic search, dense retrieval, re-ranking, NLP/IR expertise.
"""

JD_KEY_PHRASES = [
    "embeddings-based retrieval systems deployed to real users",
    "vector databases or hybrid search infrastructure",
    "evaluation frameworks for ranking systems NDCG MRR MAP",
    "shipped ranking search recommendation system at scale",
    "applied ML AI at product companies not services",
    "semantic search dense retrieval re-ranking NLP",
    "Python code quality production engineering",
    "recruiter talent matching intelligence platform",
]
