# -*- coding: utf-8 -*-
"""Minimal Odoo JSON-RPC client for the demo19.odoobulut test env."""
import json
import time
import urllib.request

BASE = "https://demo19.odoobulut.com"
USER = "tugay"
PASSWORD = "12345"
UA = {"Content-Type": "application/json",
      "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}

_uid = None
_db = None


def _post(url, payload, _retry=3):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode())
    except Exception:
        if _retry > 0:
            time.sleep(2)
            return _post(url, payload, _retry - 1)
        raise
    if "error" in data:
        raise RuntimeError(json.dumps(data["error"], indent=2)[:3000])
    return data.get("result")


def db_name():
    global _db
    if _db:
        return _db
    _db = "demo19.odoobulut.com"
    return _db


def uid():
    global _uid
    if _uid:
        return _uid
    _uid = _post(BASE + "/jsonrpc", {
        "jsonrpc": "2.0", "method": "call",
        "params": {"service": "common", "method": "authenticate",
                   "args": [db_name(), USER, PASSWORD, {}]}})
    return _uid


def call(model, method, *args, **kw):
    return _post(BASE + "/jsonrpc", {
        "jsonrpc": "2.0", "method": "call",
        "params": {"service": "object", "method": "execute_kw",
                   "args": [db_name(), uid(), PASSWORD, model, method,
                            list(args), kw]}})


def search_read(model, domain, fields, **kw):
    kw["load"] = "_classic_write"
    return call(model, "search_read", domain, fields, **kw)


def read(model, ids, fields, **kw):
    kw["load"] = "_classic_write"
    return call(model, "read", ids, fields, **kw)


def search(model, domain, **kw):
    return call(model, "search", domain, **kw)


def create(model, vals):
    return call(model, "create", vals)


def write(model, ids, vals):
    return call(model, "write", ids, vals)
