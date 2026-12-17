import os

from database.connection import SessionLocal
from models.user import User
from utils.security import hash_password, verify_password


def setup_admin_accounts():
    raw_emails = os.getenv("SAFEHER_ADMIN_EMAILS", "").strip()

    if not raw_emails:
        return

    emails = [
        email.strip().lower()
        for email in raw_emails.split(",")
    ]

    if len(emails) != 4 or len(set(emails)) != 4 or not all(emails):
        raise RuntimeError("Exactly four unique admin emails required")

    names = [
        "Kusuma",
        "Bhagyalakshmi",
        "Bhavana",
        "Deepti"
    ]

    passwords = [
        os.getenv(f"SAFEHER_ADMIN_PASSWORD_{i}", "")
        for i in range(1, 5)
    ]

    if any(len(password) < 16 for password in passwords):
        raise RuntimeError("Admin passwords must contain at least 16 characters")

    if len(set(passwords)) != 4:
        raise RuntimeError("Admin passwords must be unique")

    with SessionLocal() as db:

        for name, email, password in zip(
            names, emails, passwords
        ):
            account = db.query(User).filter(
                User.email == email
            ).first()

            if account is not None and account.role != "admin":
                raise RuntimeError(
                    "Admin email conflicts with an existing user"
                )

            if account is None:
                account = User(
                    full_name=name,
                    email=email,
                    hashed_password=hash_password(password),
                    role="admin"
                )
                db.add(account)

            elif not verify_password(
                password, account.hashed_password
            ):
                account.hashed_password = hash_password(password)

        db.query(User).filter(
            User.role == "admin",
            ~User.email.in_(emails)
        ).update(
            {"role": "user"},
            synchronize_session=False
        )

        db.commit()
