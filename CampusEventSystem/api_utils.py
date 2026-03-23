from flask import jsonify


def api_ok(data=None, msg="ok", code=200):
    return jsonify({"code": code, "msg": msg, "data": data})


def api_err(msg="error", code=400, http_status=None):
    payload = {"code": code, "msg": msg, "data": None}
    return (jsonify(payload), http_status if http_status is not None else code)
