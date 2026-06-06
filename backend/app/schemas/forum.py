from pydantic import BaseModel


class PostCreate(BaseModel):
	title: str
	content: str


class PostOut(BaseModel):
	id: int
	title: str
	content: str
	author_id: int | None = None

	class Config:
		orm_mode = True



