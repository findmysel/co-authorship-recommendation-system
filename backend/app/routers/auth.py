from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from ..config import settings
from ..db.postgres import get_db
from ..models.user import Base, User
from ..schemas.auth import LoginRequest, RegisterRequest, TokenResponse


router = APIRouter(prefix="/auth", tags=["auth"])
import bcrypt
ALGORITHM = "HS256"

# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
# Replace passlib with direct bcrypt for Python 3.13 compatibility
def get_password_hash(password: str) -> str:
	# bcrypt needs bytes
	pwd_bytes = password.encode('utf-8')
	salt = bcrypt.gensalt()
	hashed = bcrypt.hashpw(pwd_bytes, salt)
	return hashed.decode('utf-8')


def verify_password(password: str, password_hash: str) -> bool:
	try:
		return bcrypt.checkpw(
			password.encode('utf-8'),
			password_hash.encode('utf-8')
		)
	except Exception as e:
		print(f"Password verification error: {e}")
		return False


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
	to_encode = data.copy()
	expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
	to_encode.update({"exp": expire})
	return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)


import traceback

@router.post("/register", response_model=TokenResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
	try:
		# Create tables if not exist (simple bootstrap for MVP)
		Base.metadata.create_all(bind=db.get_bind())

		existing = db.query(User).filter(User.email == payload.email).first()
		if existing:
			print(f"Register failed: Email {payload.email} already exists")
			raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

		user = User(
			email=payload.email,
			full_name=payload.full_name,
			password_hash=get_password_hash(payload.password),
		)
		db.add(user)
		db.commit()
		db.refresh(user)

		access_token = create_access_token({"sub": str(user.id)})
		return TokenResponse(access_token=access_token)
	except HTTPException as e:
		raise e
	except Exception as e:
		print("--- REGISTER UNEXPECTED ERROR ---")
		traceback.print_exc()
		raise HTTPException(status_code=500, detail=str(e))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
	try:
		user = db.query(User).filter(User.email == payload.email).first()
		if not user:
			print(f"Login failed: User {payload.email} not found")
			raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
		
		if not verify_password(payload.password, user.password_hash):
			print(f"Login failed: Wrong password for {payload.email}")
			raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

		print(f"Login success: {payload.email}, generating token...")
		token = create_access_token({"sub": str(user.id)})
		return TokenResponse(access_token=token)
	except HTTPException as e:
		raise e
	except Exception as e:
		print("--- LOGIN UNEXPECTED ERROR ---")
		traceback.print_exc()
		raise HTTPException(status_code=500, detail=str(e))



