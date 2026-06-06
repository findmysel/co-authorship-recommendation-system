from sqlalchemy import Column, Integer, String, Text, DateTime, func
from .user import Base


class Post(Base):
	__tablename__ = "posts"

	id = Column(Integer, primary_key=True, index=True)
	title = Column(String(255), nullable=False)
	content = Column(Text, nullable=False)
	author_id = Column(Integer, nullable=True)
	created_at = Column(DateTime(timezone=True), server_default=func.now())



