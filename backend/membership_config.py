"""会员与 AI 总结试用额度配置。"""
import os

FREE_USER_TRIAL_LIMIT = int(os.getenv("FREE_USER_TRIAL_LIMIT") or "3")
GUEST_TRIAL_LIMIT = int(os.getenv("GUEST_TRIAL_LIMIT") or "1")
