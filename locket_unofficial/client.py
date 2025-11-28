from typing import Optional, Dict, Any, List
import requests

from .config import Config
from .errors import ApiError
from .http import make_session
from .logger import get_logger

logger = get_logger(__name__)


class LocketClient:
    """
    Client for interacting with Locket Camera API.
    
    This class provides methods to perform authenticated API requests to the Locket
    Camera service, including fetching moments, managing user profile, and sending messages.
    
    Features:
    - Automatic session management and pooling
    - Context manager support for proper cleanup
    - Built-in error handling and logging
    - Support for Firebase App Check
    
    Example:
        >>> with LocketClient(token) as client:
        ...     moments = client.get_latest_moment_v2()
    
    Args:
        id_token (str): Firebase authentication token
        config (Config, optional): Configuration object. Defaults to Config()
        session (requests.Session, optional): HTTP session. Creates new if not provided
    """

    def __init__(self, id_token: str, config: Optional[Config] = None, session: Optional[requests.Session] = None):
        """Initialize client with authentication token."""
        self.config = config or Config()
        self.id_token = id_token
        self._session: Optional[requests.Session] = None
        self.session = session or make_session()
        self._owns_session = session is None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        """Close the session if we created it."""
        if self._owns_session and self.session:
            self.session.close()
            self.session = None

    # -----------------------------
    # Internal helpers
    # -----------------------------
    def _headers(self) -> Dict[str, str]:
        h = {
            "Accept": "*/*",
            "Accept-Language": "en-GB,en;q=0.9",
            "Authorization": f"Bearer {self.id_token}",
            "Connection": "keep-alive",
            "Content-Type": "application/json",
            "X-Client-Version": self.config.client_version,
            "X-Firebase-GMPID": self.config.x_firebase_gmpid,
            "X-Ios-Bundle-Identifier": self.config.bundle_id,
        }
        # App Check (nếu có)
        if self.config.x_firebase_appcheck:
            h["X-Firebase-AppCheck"] = self.config.x_firebase_appcheck
        return h

    def _post(self, url: str, payload: Dict[str, Any], *, require_app_check: bool = False) -> Dict[str, Any]:
        """
        Helper POST chung; có thể yêu cầu App Check
        """
        headers = self._headers()
        if require_app_check and "X-Firebase-AppCheck" not in headers:
            raise ApiError(
                "This endpoint requires X-Firebase-AppCheck. "
                "Set X_FIREBASE_APPCHECK in your .env"
            )
        try:
            logger.debug(f"POST {url} with payload keys: {list(payload.get('data', {}).keys())}")
            resp = self.session.post(
                url,
                headers=headers,
                json=payload,
                timeout=(self.config.timeout_connect, self.config.timeout_read),
            )
            if not resp.ok:
                logger.error(f"POST {url} failed with status {resp.status_code}")
                raise ApiError(
                    f"POST {url} failed with status {resp.status_code}",
                    status_code=resp.status_code,
                    payload=resp.text[:1000]  # Limit response text to 1000 chars
                )
            logger.debug(f"POST {url} success")
            return resp.json()
        except requests.Timeout as e:
            logger.error(f"POST {url} timeout: {e}")
            raise ApiError(f"POST {url} timeout", payload=str(e))
        except requests.RequestException as e:
            logger.error(f"POST {url} request failed: {e}")
            raise ApiError(f"POST {url} request failed", payload=str(e))

    # -----------------------------
    # Existing endpoints (giữ lại)
    # -----------------------------
    def get_user_by_username(self, username: str) -> Dict[str, Any]:
        url = f"{self.BASE_API}/getUserByUsername"
        payload = {"data": {"username": username}}
        return self._post(url, payload)

    def change_account_name(self, new_name: str) -> Dict[str, Any]:
        """Giữ backward-compat cho luồng cũ (trường new_name). Có thể bị server từ chối nếu yêu cầu App Check."""
        url = f"{self.BASE_API}/changeProfileInfo"
        payload = {"data": {"new_name": new_name}}
        # endpoint này thường yêu cầu App Check
        return self._post(url, payload, require_app_check=True)

    def get_account_info(self) -> Dict[str, Any]:
        params = {"key": self.config.firebase_api_key}
        payload = {"idToken": self.id_token}
        resp = self.session.post(
            self.GET_ACCOUNT_INFO_URL,
            params=params,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=(self.config.timeout_connect, self.config.timeout_read),
        )
        if not resp.ok:
            raise ApiError("get_account_info failed", status_code=resp.status_code, payload=resp.text)
        return resp.json()

    def get_latest_moment(self, limit: int = 1) -> Dict[str, Any]:
        """Bản rút gọn (đã có từ trước)."""
        url = f"{self.BASE_API}/getLatestMomentV2"
        payload = {
            "data": {
                "limit": limit,
                "include_likes": True,
                "should_count_missed_moments": True,
            }
        }
        return self._post(url, payload)

    # -----------------------------
    # New endpoints theo mô tả của bạn
    # -----------------------------

    # 1) getLatestMomentV2 (payload chi tiết)
    def get_latest_moment_v2(
        self,
        *,
        excluded_users: Optional[List[str]] = None,
        sync_token: Optional[str] = None,
        fetch_streak: bool = False,
        should_count_missed_moments: bool = True
    ) -> Dict[str, Any]:
        """
        Fetch the latest moment from friends/connections.
        
        This endpoint does not require Firebase App Check.
        
        Args:
            excluded_users (List[str], optional): User IDs to exclude from results
            sync_token (str, optional): Token for pagination/sync
            fetch_streak (bool): Whether to include streak information
            should_count_missed_moments (bool): Count missed moments. Defaults to True
            
        Returns:
            dict: Latest moment data including photos, streaks, etc.
        """
        url = f"{self.BASE_API}/getLatestMomentV2"
        payload = {
            "data": {
                "excluded_users": excluded_users or [],
                "sync_token": sync_token,
                "fetch_streak": fetch_streak,
                "should_count_missed_moments": should_count_missed_moments,
            }
        }
        # loại bỏ key None để payload sạch
        if payload["data"]["sync_token"] is None:
            del payload["data"]["sync_token"]
        return self._post(url, payload)

    # 2) changeProfileInfo (yêu cầu App Check)
    def change_profile_info(
        self,
        *,
        badge: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update user profile information.
        
        This endpoint requires Firebase App Check token.
        At least one field must be provided.
        
        Args:
            badge (str, optional): Badge type to set
            first_name (str, optional): User's first name
            last_name (str, optional): User's last name
            
        Returns:
            dict: Updated profile information
            
        Raises:
            ApiError: If no fields provided or App Check token missing
        """
        url = f"{self.BASE_API}/changeProfileInfo"
        data: Dict[str, Any] = {}
        if badge is not None:
            data["badge"] = badge
        if first_name is not None:
            data["first_name"] = first_name
        if last_name is not None:
            data["last_name"] = last_name
        if not data:
            raise ApiError("change_profile_info: no fields provided (badge/first_name/last_name)")
        payload = {"data": data}
        return self._post(url, payload, require_app_check=True)

    # 3) updateEmailAddress
    def update_email_address(self, email: str) -> Dict[str, Any]:
        """
        Update the user's email address.
        
        Args:
            email (str): New email address
            
        Returns:
            dict: Confirmation response
        """
        url = f"{self.BASE_API}/updateEmailAddress"
        payload = {"data": {"email": email}}
        return self._post(url, payload)

    def send_verification_code(
        self,
        phone: str,
        *,
        operation: str = "change_number",
        platform: str = "ios",
        is_retry: bool = False
    ) -> Dict[str, Any]:
        """
        Send verification code to phone number.
        
        Typically used for changing phone number or identity verification.
        
        Args:
            phone (str): Phone number (E.164 format recommended, e.g. "+84987654321")
            operation (str): Operation type (default: "change_number")
            platform (str): Platform type (default: "ios")
            is_retry (bool): Whether this is a retry. Defaults to False
            
        Returns:
            dict: Response indicating if code was sent successfully
        """
        url = f"{self.BASE_API}/sendVerificationCode"
        payload = {
            "data": {
                "phone": phone,
                "operation": operation,
                "platform": platform,
                "is_retry": is_retry
            }
        }
        return self._post(url, payload)

    def send_chat_message_v2(
        self,
        receiver_uid: str,
        client_token: str,
        msg: str,
        *,
        moment_uid: Optional[str] = None,
        from_memory: bool = False
    ) -> Dict[str, Any]:
        """
        Send a chat message to another user.
        
        Can be associated with a moment or sent from memory.
        
        Args:
            receiver_uid (str): User ID of the message recipient
            client_token (str): Unique client token (UUID format recommended)
            msg (str): Message content
            moment_uid (str, optional): Associated moment UID
            from_memory (bool): Whether message is from memory. Defaults to False
            
        Returns:
            dict: Message delivery confirmation
        """
        url = f"{self.BASE_API}/sendChatMessageV2"
        payload = {
            "data": {
                "receiver_uid": receiver_uid,
                "client_token": client_token,
                "msg": msg,
                "moment_uid": moment_uid,
                "from_memory": from_memory
            }
        }
        # loại bỏ moment_uid nếu None
        if payload["data"]["moment_uid"] is None:
            del payload["data"]["moment_uid"]
        return self._post(url, payload)

    # (Giữ method cũ cho convenience, gọi qua change_profile_info)
    def set_badge(self, badge: str) -> Dict[str, Any]:
        return self.change_profile_info(badge=badge)

    def set_name(self, first_name: Optional[str] = None, last_name: Optional[str] = None) -> Dict[str, Any]:
        return self.change_profile_info(first_name=first_name, last_name=last_name)
