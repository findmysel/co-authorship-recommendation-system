import os
from dotenv import load_dotenv


load_dotenv()


class Settings:
	# App
	APP_NAME: str = os.getenv("APP_NAME", "Co-authorship & Recommendation System")
	ENV: str = os.getenv("ENV", "dev")
	SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-change-me")
	ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

	# CORS
	CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")

	# Postgres
	# Database (SQLite)
	SQLITE_URL: str = "sqlite:///./sql_app.db"

	# Neo4j
	NEO4J_URI: str = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
	NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
	NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "neo4j")


settings = Settings()


