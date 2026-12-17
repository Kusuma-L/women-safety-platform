import os
import base64

from utils.dependencies import get_current_user
from models.trip import RiderDeclaration, ProfilePhoto
from pydantic import BaseModel, Field
from routes.trips import decoded_image

from schemas.user import UserLogin, Token
from utils.security import verify_password, create_access_token

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.connection import get_db
from models.user import User
from schemas.user import UserCreate, UserResponse
from utils.security import hash_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):

    email = user.email.strip().lower()

    admin_emails = {
        item.strip().lower()
        for item in os.getenv("SAFEHER_ADMIN_EMAILS", "").split(",")
        if item.strip()
    }

    if email in admin_emails:
        raise HTTPException(
            status_code=403,
            detail="This email is reserved for administrator access"
        )

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
        full_name=user.full_name,
        email=email,
        hashed_password=hash_password(user.password),
        phone=user.phone,
        role="user"
    )

    db.add(new_user)

    try:
        db.flush()
        if user.self_declared_woman:
            db.add(RiderDeclaration(id=new_user.id))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    db.refresh(new_user)

    return new_user


@router.post("/login", response_model=Token)
def login(user: UserLogin, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(
        User.email == user.email.lower()
    ).first()

    if not existing_user or not verify_password(
        user.password, existing_user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        data={"sub": str(existing_user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.get("/me")
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return profile_data(current_user, db)


def profile_data(user, db):
    return dict(
        UserResponse.model_validate(user).model_dump(),
        self_declared_woman=bool(
            db.get(RiderDeclaration, user.id)
        )
    )


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    phone: str | None = Field(
        default=None,
        pattern=r"^[0-9]{10}$"
    )


class Photo(BaseModel):
    image: str = Field(max_length=2_666_668)


@router.patch("/me")
def edit_profile(
    body: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user.full_name, user.phone = body.full_name, body.phone
    db.commit()
    return profile_data(user, db)


@router.get("/me/photo")
def photo(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.get(ProfilePhoto, user.id)

    return {
        "image": base64.b64encode(item.image).decode()
        if item else None
    }


@router.put("/me/photo")
def set_photo(
    body: Photo,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db.merge(
        ProfilePhoto(
            id=user.id,
            image=decoded_image(body.image)
        )
    )
    db.commit()
    return {"ok": True}
