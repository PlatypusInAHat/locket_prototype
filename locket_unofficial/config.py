import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    firebase_api_key: str = os.getenv("FIREBASE_API_KEY", "").strip()
    x_firebase_gmpid: str = os.getenv("X_FIREBASE_GMPID", "").strip()
    bundle_id: str = os.getenv("BUNDLE_ID", "com.locket.Locket").strip()
    client_version: str = os.getenv("CLIENT_VERSION", "iOS/FirebaseSDK/10.23.1/FirebaseCore-iOS").strip()
    x_firebase_appcheck: Optional[str] = os.getenv("X_FIREBASE_APPCHECK") or None

    # Optional credentials
    email: Optional[str] = os.getenv("EMAIL") or None
    password: Optional[str] = os.getenv("PASSWORD") or None

    # HTTP
    timeout_connect: float = float(os.getenv("TIMEOUT_CONNECT", "5"))
    timeout_read: float = float(os.getenv("TIMEOUT_READ", "20"))
