import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Administrator
from app.site import admin_layout_context, resolve_request_language

password_hasher = PasswordHasher()

RESET_SECRET = os.environ.get("CMS_SESSION_SECRET", "dev-local-cms-secret-change-in-prod")
reset_serializer = URLSafeTimedSerializer(RESET_SECRET, salt="admin-password-reset")
RESET_TOKEN_MAX_AGE_SECONDS = 15 * 60

MAX_FAILED_ATTEMPTS = 3
LOCKOUT_WINDOW = timedelta(minutes=30)
_failed_login_attempts: dict[str, list[datetime]] = {}

AUTH_TEXT = {
    "pl": {
        "login_title": "Logowanie do panelu CMS",
        "email": "Adres e-mail",
        "password": "Hasło",
        "login_button": "Zaloguj się",
        "forgot_password": "Nie pamiętasz hasła? Zresetuj hasło",
        "invalid_credentials": "Nieprawidłowy adres e-mail lub hasło.",
        "too_many_attempts": "Zbyt wiele nieudanych prób logowania. Spróbuj ponownie za 30 minut.",
        "account_inactive": "Konto administratora jest nieaktywne.",
        "logged_out": "Wylogowano z panelu CMS.",
        "password_reset_title": "Resetowanie hasła",
        "reset_email_hint": "Podaj adres e-mail konta administratora. W wersji lokalnej przejdziesz bezpośrednio do formularza ustawienia nowego hasła.",
        "reset_continue_button": "Przejdź dalej (demo)",
        "new_password": "Nowe hasło (min. 8 znaków)",
        "confirm_password": "Powtórz nowe hasło",
        "reset_button": "Ustaw nowe hasło",
        "back_to_login": "Wróć do logowania",
        "password_reset_success": "Hasło zostało zresetowane. Możesz się teraz zalogować.",
        "invalid_reset_token": "Link do resetowania hasła jest nieprawidłowy lub wygasł.",
        "change_password_title": "Zmiana hasła",
        "current_password": "Aktualne hasło",
        "change_button": "Zmień hasło",
        "password_changed": "Hasło zostało zmienione. Zaloguj się ponownie.",
        "wrong_current_password": "Aktualne hasło jest nieprawidłowe.",
        "password_too_short": "Nowe hasło musi mieć co najmniej 8 znaków.",
        "passwords_mismatch": "Nowe hasła nie są identyczne.",
        "email_not_found": "Nie znaleziono konta administratora o podanym adresie e-mail.",
        "wrong_origin": "Formularz musi pochodzić z tej witryny.",
    },
    "en": {
        "login_title": "CMS Panel Sign In",
        "email": "Email address",
        "password": "Password",
        "login_button": "Sign In",
        "forgot_password": "Forgot password? Reset password",
        "invalid_credentials": "Invalid email address or password.",
        "too_many_attempts": "Too many failed login attempts. Try again in 30 minutes.",
        "account_inactive": "Administrator account is inactive.",
        "logged_out": "You have been signed out.",
        "password_reset_title": "Reset password",
        "reset_email_hint": "Enter the administrator email address. In the local demo, you will proceed directly to setting a new password.",
        "reset_continue_button": "Continue (demo)",
        "new_password": "New password (min. 8 characters)",
        "confirm_password": "Confirm new password",
        "reset_button": "Set new password",
        "back_to_login": "Back to sign in",
        "password_reset_success": "Password has been reset. You can sign in now.",
        "invalid_reset_token": "The password reset link is invalid or has expired.",
        "change_password_title": "Change password",
        "current_password": "Current password",
        "change_button": "Change password",
        "password_changed": "Password changed. Please sign in again.",
        "wrong_current_password": "Current password is incorrect.",
        "password_too_short": "New password must be at least 8 characters long.",
        "passwords_mismatch": "New passwords do not match.",
        "email_not_found": "No administrator account found with this email.",
        "wrong_origin": "The form must come from this site.",
    },
}


def auth_lang(request: Request) -> str:
    return resolve_request_language(request)


def hash_password(plain_password: str) -> str:
    return password_hasher.hash(plain_password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    try:
        return password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False
    
    
def _create_reset_token(admin: Administrator) -> str:
    return reset_serializer.dumps(
        {
            "admin_id": admin.administrator_id,
            "session_version": admin.session_version
        }
    )
    

def _resolve_reset_token(session: Session, token: str) -> Administrator | None:
    try:
        data = reset_serializer.loads(token, max_age=RESET_TOKEN_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired):
        return None
    admin_id = data.get("admin_id")
    session_version = data.get("session_version")
    if admin_id is None or session_version is None:
        return None
    admin = session.get(Administrator, admin_id)
    if admin is None or not admin.is_active or admin.session_version != session_version:
        return None
    return admin

    
def _attempt_key(request: Request, email: str) -> str:
    client_host = request.client.host if request.client else "unknown"
    return f"{client_host}:{email.lower()}"


def _is_locked_out(key: str) -> bool:
    now = datetime.now(timezone.utc)
    recent = [ts for ts in _failed_login_attempts.get(key, []) if now - ts < LOCKOUT_WINDOW]
    _failed_login_attempts[key] = recent
    return len(recent) >= MAX_FAILED_ATTEMPTS


def _record_failed_attempt(key: str) -> None:
    _failed_login_attempts.setdefault(key, []).append(datetime.now(timezone.utc))
    

def _clear_failed_attempts(key: str) -> None:
    _failed_login_attempts.pop(key, None)
    

def get_current_admin(request: Request, session: Session) -> Administrator | None:
    admin_id = request.session.get("admin_id")
    session_version = request.session.get("session_version")
    if admin_id is None or session_version is None:
        return None
    admin = session.get(Administrator, admin_id)
    if admin is None or not admin.is_active or admin.session_version != session_version:
        request.session.clear()
        return None
    return admin


def is_admin_authenticated(request: Request) -> bool:
    admin_id = request.session.get("admin_id")
    session_version = request.session.get("session_version")
    if admin_id is None or session_version is None:
        return False
    db_engine = getattr(request.app.state, "db_engine", None)
    if db_engine is None:
        return False
    try: 
        with Session(db_engine) as session:
            admin = session.get(Administrator, admin_id)
            return bool(admin and admin.is_active and admin.session_version == session_version)
    except OperationalError:
        return False
    

def require_admin(
    request: Request,
    session: Annotated[Session, Depends(get_session)]
) -> Administrator:
    lang = auth_lang(request)
    form_origin = request.headers.get("origin")
    site_origin = f"{request.url.scheme}://{request.url.netloc}"
    if request.method == "POST" and form_origin is not None and form_origin != site_origin:
        raise HTTPException(403, AUTH_TEXT.get(lang, AUTH_TEXT["en"])["wrong_origin"])
    
    admin = get_current_admin(request, session)
    if admin is None:
        login_url = str(request.url_for("admin_login").include_query_params(lang=lang))
        raise HTTPException(status_code=303, headers={"Location": login_url})
    return admin


router = APIRouter(prefix="/admin", default_response_class=HTMLResponse)
DatabaseSession = Annotated[Session, Depends(get_session)]


def _render_auth_page(
    request: Request,
    template: str,
    title_key: str,
    *,
    status_code: int = 200,
    **view_data
):
    lang = auth_lang(request)
    text = AUTH_TEXT.get(lang, AUTH_TEXT["en"])
    return request.app.state.templates.TemplateResponse(
        request=request,
        name=f"admin/{template}.html",
        context={
            **admin_layout_context(request, lang),
            "admin_section": "auth",
            "auth_text": text,
            "title": text[title_key],
            **view_data
        },
        status_code=status_code
    )
    

@router.get("/login", name="admin_login")
def login_page(request: Request, session: DatabaseSession, status: str = ""):
    lang = auth_lang(request)
    if get_current_admin(request, session) is not None:
        return RedirectResponse(
            request.url_for("admin_games").include_query_params(lang=lang),
            status_code=303
        )
    text = AUTH_TEXT.get(lang, AUTH_TEXT["en"])
    message = text.get(status) if status in {"logged_out", "password_reset_success", "password_changed"} else None
    return _render_auth_page(request, "login", "login_title", message=message, email="")


@router.post("/login", name="admin_login_submit")
async def login_submit(request: Request, session: DatabaseSession):
    lang = auth_lang(request)
    text = AUTH_TEXT.get(lang, AUTH_TEXT["en"])
    form = await request.form()
    email = str(form.get("email", "")).strip().lower()
    password = str(form.get("password", ""))
    key = _attempt_key(request, email)
    
    if _is_locked_out(key):
        return _render_auth_page(
            request, "login", "login_title", status_code=429, error=text["too_many_attempts"], email=email
        )
        
    admin = session.scalar(select(Administrator).where(Administrator.email == email))
    if admin is None or not verify_password(admin.password_hash, password):
        _record_failed_attempt(key)
        return _render_auth_page(
            request, "login", "login_title", status_code=401, error=text["invalid_credentials"], email=email
        )
        
    if not admin.is_active:
        return _render_auth_page(
            request, "login", "login_title", status_code=403, error=text["account_inactive"], email=email
        )
        
    _clear_failed_attempts(key)
    request.session["admin_id"] = admin.administrator_id
    request.session["session_version"] = admin.session_version
    return RedirectResponse(
        request.url_for("admin_games").include_query_params(lang=lang),
        status_code=303
    )
    
    
@router.post("/logout", name="admin_logout")
def logout(request: Request, session: DatabaseSession):
    lang = auth_lang(request)
    admin = get_current_admin(request, session)
    if admin is not None:
        admin.session_version += 1
        session.commit()
    request.session.clear()
    return RedirectResponse(
        request.url_for("admin_login").include_query_params(lang=lang, status="logged_out"),
        status_code=303,
    )
    
    
@router.get("/reset-password", name="admin_reset_password")
def reset_password_page(request: Request):
    return _render_auth_page(request, "reset_password", "password_reset_title", email="")


@router.post("/reset-password", name="admin_reset_password_submit")
async def reset_password_submit(request: Request, session: DatabaseSession):
    lang = auth_lang(request)
    text = AUTH_TEXT.get(lang, AUTH_TEXT["en"])
    form = await request.form()
    email = str(form.get("email", "")).strip().lower()
    
    admin = session.scalar(select(Administrator).where(Administrator.email == email))
    
    if admin is None:
        return _render_auth_page(
            request, "reset_password", "password_reset_title", status_code=404, error=text["email_not_found"], email=email
        )
        
    if not admin.is_active:
        return _render_auth_page(
            request, "reset_password", "password_reset_title", status_code=403, error=text["account_inactive"], email=email
        )
    
    token = _create_reset_token(admin)
            
    return RedirectResponse(
        request.url_for("admin_reset_password_confirm", token=token).include_query_params(lang=lang),
        status_code=303
    )


@router.get("/reset-password/{token}", name="admin_reset_password_confirm")
def reset_password_confirm_page(request: Request, session: DatabaseSession, token: str):
    lang = auth_lang(request)
    text = AUTH_TEXT.get(lang, AUTH_TEXT["en"])
    admin = _resolve_reset_token(session, token)
    if admin is None:
        return _render_auth_page(
            request, "reset_password", "password_reset_title", status_code=400, error=text["invalid_reset_token"], email=""
        )
    return _render_auth_page(
        request, "reset_password_confirm", "password_reset_title", token=token, email=admin.email
    )    
    
    
@router.post("/reset-password/{token}", name="admin_reset_password_confirm_submit")
async def reset_password_confirm_submit(request: Request, session: DatabaseSession, token: str):
    lang = auth_lang(request)
    text = AUTH_TEXT.get(lang, AUTH_TEXT["en"])
    admin = _resolve_reset_token(session, token)
    if admin is None:
        return _render_auth_page(
            request, "reset_password", "password_reset_title", status_code=400, error=text["invalid_reset_token"], email=""
        )
    
    form = await request.form()
    new_password = str(form.get("new_password", ""))
    confirm_password = str(form.get("confirm_password", ""))
    
    if len(new_password) < 8:
        return _render_auth_page(
            request, "reset_password_confirm", "password_reset_title", status_code=422, error=text["password_too_short"], token=token, email=admin.email
        )
    if new_password != confirm_password:
        return _render_auth_page(
            request, "reset_password_confirm", "password_reset_title", status_code=422, error=text["passwords_mismatch"], token=token, email=admin.email
        )
        
    admin.password_hash = hash_password(new_password)
    admin.session_version += 1
    session.commit()
    request.session.clear()
    return RedirectResponse(
        request.url_for("admin_login").include_query_params(lang=lang, status="password_reset_success"),
        status_code=303
    )
        
    
@router.get("/change-password", name="admin_change_password")
def change_password_page(request: Request, _admin: Annotated[Administrator, Depends(require_admin)]):
    return _render_auth_page(request, "change_password", "change_password_title")


@router.post("/change-password", name="admin_change_password_submit")
async def change_password_submit(
    request: Request,
    session: DatabaseSession,
    admin: Annotated[Administrator, Depends(require_admin)]
):
    lang = auth_lang(request)
    text = AUTH_TEXT.get(lang, AUTH_TEXT["en"])
    form = await request.form()
    current_password = str(form.get("current_password", ""))
    new_password = str(form.get("new_password", ""))
    confirm_password = str(form.get("confirm_password", ""))
    
    if not verify_password(admin.password_hash, current_password):
        return _render_auth_page(
            request, "change_password", "change_password_title", status_code=422, error=text["wrong_current_password"]
        )
    if len(new_password) < 8:
        return _render_auth_page(
            request, "change_password", "change_password_title", status_code=422, error=text["password_too_short"]
        )
    if new_password != confirm_password:
        return _render_auth_page(
            request, "change_password", "change_password_title", status_code=422, error=text["passwords_mismatch"]
        )
        
    admin.password_hash = hash_password(new_password)
    admin.session_version += 1
    session.commit()
    request.session.clear()
    return RedirectResponse(
        request.url_for("admin_login").include_query_params(lang=lang, status="password_changed"),
        status_code=303
    )
