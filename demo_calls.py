from locket_unofficial import Auth
from locket_unofficial.client import LocketClient
from locket_unofficial.config import Config

# 1) Đăng nhập lấy idToken (sử dụng credentials từ .env hoặc Config)
config = Config()
auth = Auth(config.email or "your_email@example.com", config.password or "your_password", config=config)
token = auth.get_token()
client = LocketClient(token)

# 2) getLatestMomentV2 (không cần App Check)
print("getLatestMomentV2:",
      client.get_latest_moment_v2(
          excluded_users=[],
          sync_token="5oImx73nFjTb1FTRkBC2",
          fetch_streak=False,
          should_count_missed_moments=True
      ))

# 3) changeProfileInfo (CẦN App Check → thêm X_FIREBASE_APPCHECK vào .env)
# print(client.change_profile_info(badge="locket_gold"))
# print(client.change_profile_info(first_name="Anh", last_name="Nguyen"))

# 4) updateEmailAddress
# print(client.update_email_address("example@gmail.com"))

# 5) sendVerificationCode
# print(client.send_verification_code("+84987654321", operation="change_number", platform="ios", is_retry=False))

# 6) sendChatMessageV2
# print(client.send_chat_message_v2(
#     receiver_uid="bmLzyn7UQTPtN7budBYirrWdDUb2",
#     client_token="72652F96-0C4D-4CFE-9D59-B3251029B897",
#     msg="Ê bro",
#     moment_uid=None,
#     from_memory=False
# ))
