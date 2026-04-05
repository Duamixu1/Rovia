import argparse
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"


def load_environment():
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE)


def build_client():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY")

    if not url or not key:
        raise RuntimeError(
            "缺少 SUPABASE_URL 或 SUPABASE_ANON_KEY / SUPABASE_SERVICE_ROLE_KEY。"
        )

    client = create_client(url, key)

    email = os.getenv("TEST_USER_EMAIL")
    password = os.getenv("TEST_USER_PASSWORD")

    if email and password:
        client.auth.sign_in_with_password(
            {
                "email": email,
                "password": password,
            }
        )

    return client


def get_user_id():
    user_id = os.getenv("TEST_USER_ID")
    if not user_id:
        raise RuntimeError("缺少 TEST_USER_ID。")
    return user_id


def telemetry_payload(user_id):
    return {
        "user_id": user_id,
        "hrv": 72.5,
        "stress_level": 35,
        "distance_meters": 0.8,
        "wearable_rssi": -58,
        "squeeze_pressure": 63.4,
        "squeeze_level": "firm",
        "source_device": "band+squeeze",
        "is_at_desk": True,
    }


def todo_payload(user_id):
    return {
        "user_id": user_id,
        "task_text": f"Backend test task {int(time.time())}",
        "is_completed": False,
        "priority": 1,
    }


def focus_session_payload(user_id):
    return {
        "user_id": user_id,
        "start_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "duration": 25,
        "status": "running",
    }


def insert_payload(client, table_name, payload):
    response = client.table(table_name).insert(payload).execute()
    return response.data


def build_parser():
    parser = argparse.ArgumentParser(
        description="Supabase backend smoke test for Rovia tables."
    )
    parser.add_argument(
        "--table",
        choices=["telemetry_data", "todos", "focus_sessions", "all"],
        default="telemetry_data",
        help="选择要测试的表，默认 telemetry_data。",
    )
    return parser


def run():
    load_environment()
    parser = build_parser()
    args = parser.parse_args()

    client = build_client()
    user_id = get_user_id()

    payload_map = {
        "telemetry_data": telemetry_payload(user_id),
        "todos": todo_payload(user_id),
        "focus_sessions": focus_session_payload(user_id),
    }

    tables = (
        ["telemetry_data", "todos", "focus_sessions"]
        if args.table == "all"
        else [args.table]
    )

    for table_name in tables:
        try:
            result = insert_payload(client, table_name, payload_map[table_name])
            print(f"[OK] {table_name} 写入成功，时间: {time.strftime('%H:%M:%S')}")
            print(f"返回数据: {result}")
        except Exception as error:
            print(f"[FAIL] {table_name} 写入失败: {error}")
            print("请检查：环境变量、RLS、表结构、登录态、网络连接。")
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(run())
