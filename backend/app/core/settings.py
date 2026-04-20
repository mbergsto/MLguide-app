# App settings loaded from environment variables.

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    graphdb_base_url: str = "http://127.0.0.1:7200"
    graphdb_repo_id: str = "ML-Ontology"
    database_url: str
    embedding_model_name: str = "sentence-transformers/all-mpnet-base-v2"
    cross_encoder_model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    ranking_abstract_weight: float = 0.7
    ranking_title_weight: float = 0.3
    ranking_similarity_top_k: int = 50
    ranking_similarity_embed_rank_weight: float = 0.5
    ranking_similarity_cross_rank_weight: float = 0.5
    ranking_cross_encoder_max_doc_chars: int = 6000
    ranking_cross_encoder_cache_ttl_seconds: int = 600
    ranking_cross_encoder_cache_max_entries: int = 256
    ranking_feedback_weight: float = 0.15
    ranking_feedback_prior_strength: float = 5.0
    ranking_feedback_prior_mean: float = 3.0
    ranking_feedback_neutral_rating: float = 3.0

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",   # Ignore extra fields in the .env file
    )

settings = Settings()
