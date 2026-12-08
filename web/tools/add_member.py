# -*- coding: utf-8 -*-
"""
Cấp / thu hồi quyền dùng web app cho một tài khoản (ghi members/<uid> = true).
Chạy ở máy có firebase-key.json + firebase_config.json (Pi hoặc máy tính):

  .venv/bin/python tools/add_member.py --email ban@gmail.com --create   # tạo tài khoản mới + cấp quyền
  .venv/bin/python tools/add_member.py --email ban@gmail.com            # tài khoản đã có: chỉ cấp quyền
  .venv/bin/python tools/add_member.py --email ban@gmail.com --remove   # thu hồi
  .venv/bin/python tools/add_member.py --emulator --email demo@fireturret.test --create
"""

import argparse
import getpass
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", required=True)
    ap.add_argument("--create", action="store_true", help="Tạo tài khoản nếu chưa có")
    ap.add_argument("--password", help="Mật khẩu khi --create (bỏ trống sẽ hỏi)")
    ap.add_argument("--remove", action="store_true", help="Thu hồi quyền")
    ap.add_argument("--config", default=os.path.join(ROOT, "firebase_config.json"))
    ap.add_argument("--emulator", action="store_true", help="Dùng Firebase Emulator trên máy này")
    a = ap.parse_args()

    import firebase_admin
    from firebase_admin import auth, credentials, db

    if a.emulator:
        os.environ.setdefault("FIREBASE_DATABASE_EMULATOR_HOST", "127.0.0.1:9000")
        os.environ.setdefault("FIREBASE_AUTH_EMULATOR_HOST", "127.0.0.1:9099")
        app = firebase_admin.initialize_app(None, {
            "projectId": "demo-fireturret",
            "databaseURL": "https://demo-fireturret-default-rtdb.firebaseio.com"})
    else:
        with open(a.config, encoding="utf-8") as f:
            cfg = json.load(f)
        key = cfg.get("credentials", "firebase-key.json")
        if not os.path.isabs(key):
            key = os.path.join(os.path.dirname(os.path.abspath(a.config)), key)
        app = firebase_admin.initialize_app(credentials.Certificate(key), {
            "databaseURL": cfg["database_url"], "projectId": cfg.get("project_id") or None})

    try:
        u = auth.get_user_by_email(a.email, app=app)
    except auth.UserNotFoundError:
        if not a.create:
            sys.exit(f"Chưa có tài khoản {a.email}. Thêm --create để tạo mới.")
        pw = a.password or getpass.getpass("Mật khẩu mới (>= 6 ký tự): ")
        u = auth.create_user(email=a.email, password=pw, app=app)
        print("Đã tạo tài khoản", u.uid)
    db.reference(f"/members/{u.uid}", app=app).set(False if a.remove else True)
    print(("Đã THU HỒI" if a.remove else "Đã cấp") + f" quyền cho {a.email} (uid {u.uid})")


if __name__ == "__main__":
    main()
