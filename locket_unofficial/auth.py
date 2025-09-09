import uuid
from typing import Optional, Dict, Any
import requests

from .config import Config
from .errors import AuthError
from .http import make_session


class Auth:
    """
    Đăng nhập Firebase Auth (Identity Toolkit) để lấy idToken.
    - Key bị restrict theo iOS app => phải gửi header `X-Ios-Bundle-Identifier`.
    - Thử lần lượt v1 rồi v3 để tương thích nhiều dự án.
    """
    # Cả 2 endpoint của Identity Toolkit
    V1_SIGNIN_URL = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword"
    V3_VERIFY_URL = "https://www.googleapis.com/identitytoolkit/v3/relyingparty/verifyPassword"

    BASE_API = "https://api.locketcamera.com"

    def __init__(
        self,
        email: str,
        password: str,
        config: Optional[Config] = None,
        session: Optional[requests.Session] = None,
    ):
        self.config = config or Config()
        self.email = email
        self.password = password
        self.device_id = str(uuid.uuid4()).upper()
        self._token: Optional[str] = None
        self.session = session or make_session()

        if not self.config.firebase_api_key:
            raise AuthError("FIREBASE_API_KEY missing in env/.env")

    def create_token(self) -> str:
        """
        Đăng nhập qua REST (Identity Toolkit). Bắt buộc:
        - FIREBASE_API_KEY phải bắt đầu bằng 'AIza'
        - BUNDLE_ID phải có (để qua iOS key restriction)
        """
        key = (self.config.firebase_api_key or "").strip()
        if not key.startswith("AIza"):
            raise AuthError("FIREBASE_API_KEY looks wrong (expected to start with 'AIza').")

        bundle = (self.config.bundle_id or "").strip()
        if not bundle:
            raise AuthError("BUNDLE_ID is empty. Set BUNDLE_ID in your .env (e.g. com.locket.Locket).")

        headers = {
            "Content-Type": "application/json",
            # Quan trọng để né API_KEY_IOS_APP_BLOCKED:
            "X-Ios-Bundle-Identifier": bundle,
            # Không bắt buộc nhưng giúp “giống” client iOS hơn:
            "X-Client-Version": self.config.client_version,
            "X-Firebase-GMPID": self.config.x_firebase_gmpid,
        }
        data: Dict[str, Any] = {"email": self.email, "password": self.password, "returnSecureToken": True}

        last_err = None
        # Thử v1 trước, sau đó v3
        for url in (self.V1_SIGNIN_URL, self.V3_VERIFY_URL):
            resp = self.session.post(
                url,
                params={"key": key},
                json=data,
                headers=headers,
                timeout=(5, 20),
            )
            if resp.ok:
                token = resp.json().get("idToken")
                if token:
                    self._token = token
                    return token
                last_err = f"Missing idToken in response ({url})"
            else:
                last_err = f"{resp.status_code} {resp.text[:400]}"

        raise AuthError(f"Login failed. Last error: {last_err}")

    def get_token(self) -> str:
        return self._token or self.create_token()


def _public_headers(cfg: Config) -> Dict[str, str]:
    """
    Headers cho endpoint public (không Authorization).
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
    resp = sess.post(
        url,
        headers=_public_headers(cfg),
        json=payload,
        timeout=(cfg.timeout_connect, cfg.timeout_read),
    )
    if not resp.ok:
        raise AuthError(
            "createAccountWithEmailPassword failed",
            status_code=resp.status_code,
            payload=resp.text,
        )
    return resp.json()
