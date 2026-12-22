# PinVeil routes for Flask. pip install ./pinveil (stdlib only). Secret key: env PINVEIL_SECRET_KEY.
import os
from flask import Blueprint, jsonify, request, session as login
from pinveil import PinVeil, PinVeilError

pv = PinVeil(os.environ["PINVEIL_SECRET_KEY"])
pinveil_bp = Blueprint("pinveil", __name__)  # app.register_blueprint(pinveil_bp, url_prefix="/api")


def current_user():
    # Who is entering a PIN comes from YOUR login session, never from the request body.
    return "u_%s" % login["user_id"] if login.get("user_id") else None


@pinveil_bp.post("/pinveil/session")
def create_session():
    user = current_user()
    if not user:
        return jsonify(error="Log in first."), 401
    try:
        s = pv.sessions.create(user=user, mode="shuffle")
    except PinVeilError as e:
        return jsonify(error=e.message), 423 if e.status == 423 else 502
    login["pinveil_session"] = s["session"]
    return jsonify(session=s["session"], token=s["token"], pairUrl=s.get("pair_url"))


@pinveil_bp.post("/pinveil/result")
def result():
    user, sid = current_user(), str((request.get_json(silent=True) or {}).get("session", ""))
    if not user or login.pop("pinveil_session", None) != sid:
        return jsonify(ok=False), 404
    v = pv.verify(sid)  # the only answer to trust
    ok = v["result"] == "match" and v["user"] == user
    return jsonify(ok=ok, result=v["result"])
