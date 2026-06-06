from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from ..db.postgres import get_db
from ..models.post import Post
from ..models.user import Base
from ..schemas.forum import PostCreate, PostOut


router = APIRouter(prefix="/forum", tags=["forum"])


@router.get("/posts", response_model=list[PostOut])
def list_posts(
    db: Session = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    Base.metadata.create_all(bind=db.get_bind())
    items = db.query(Post).order_by(Post.id.desc()).offset(offset).limit(limit).all()
    return items


@router.post("/posts", response_model=PostOut, status_code=status.HTTP_201_CREATED)
def create_post(payload: PostCreate, db: Session = Depends(get_db)):
	Base.metadata.create_all(bind=db.get_bind())
	post = Post(title=payload.title, content=payload.content)
	db.add(post)
	db.commit()
	db.refresh(post)
	return post


@router.get("/posts/{post_id}", response_model=PostOut)
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    db.delete(post)
    db.commit()
    return



