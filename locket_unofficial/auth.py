import uuid
from typing import Optional, Dict, Any
import requests

from .config import Config
from .errors import AuthError
from .http import make_session


class Auth:
    VERIFY_PASSWORD_URL = "https://www.googleapis.com/identitytoolkit/v3/relyingparty/verifyPassword"
    BASE_API = "https://api.locketcamera.com"

    def __init__(self, email: str, password: str, config: Optional[Config] = None, session: Optional[requests.Session] = None):
        self.config = config or Config()
        self.email = email
        self.password = password
        self.device_id = str(uuid.uuid4()).upper()
        self._token: Optional[str] = None
        self.session = session or make_session()

        if not self.config.firebase_api_key:
            raise AuthError("FIREBASE_API_KEY missing in env/.env")

    def create_token(self) -> str:
        params = {"key": self.config.firebase_api_key}
        headers = {"Content-Type": "application/json"}
        data: Dict[str, Any] = {
            "email": self.email,
            "password": self.password,
            "returnSecureToken": True,
        }
        resp = self.session.post(self.VERIFY_PASSWORD_URL, params=params, json=data, headers=headers, timeout=(5, 20))
        if not resp.ok:
            raise AuthError(f"Login failed: {resp.status_code}", status_code=resp.status_code, payload=resp.text)
        token = resp.json().get("idToken")
        if not token:
            raise AuthError("Login succeeded but idToken missing")
        self._token = token
        return token

    def get_token(self) -> str:
        return self._token or self.create_token()


def _public_headers(cfg: Config) -> Dict[str, str]:
    """
    Headers cho endpoint tạo tài khoản (không có Authorization).
    Nếu có App Check, tự động đính kèm.
    """
    h = {
        "Accept": "*/*",
        "Accept-Language": "en-GB,en;q=0.9",
        "Connection": "keep-alive",
        "Content-Type": "application/json",
        "X-Client-Version": cfg.client_version,
        "X-Firebase-GMPID": cfg.x_firebase_gmpid,
        "X-Ios-Bundle-Identifier": cfg.bundle_id,
    }
    if cfg.x_firebase_appcheck:
        h["X-Firebase-AppCheck"] = cfg.x_firebase_appcheck
    return h


def create_account_with_email_password(
    *,
    email: str,
    password: str,
    client_token: str,
    client_email_verif: bool = True,
    platform: str = "ios",
    config: Optional[Config] = None,
    session: Optional[requests.Session] = None,
) -> Dict[str, Any]:
    """
    Endpoint: https://api.locketcamera.com/createAccountWithEmailPassword
    Không yêu cầu Authorization; có thể yêu cầu App Check tùy phía server.
    """
    cfg = config or Config()
    sess = session or make_session()
    url = f"{Auth.BASE_API}/createAccountWithEmailPassword"
    payload = {
        "data": {
            "password": password,
            "client_token": client_token,
            "client_email_verif": client_email_verif,
            "email": email,
            "platform": platform,
        }
    }
    resp = sess.post(url, headers=_public_headers(cfg), json=payload, timeout=(cfg.timeout_connect, cfg.timeout_read))
    if not resp.ok:
        raise AuthError("createAccountWithEmailPassword failed", status_code=resp.status_code, payload=resp.text)
    return resp.json()
