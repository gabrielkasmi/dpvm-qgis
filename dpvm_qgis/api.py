"""Supabase RPC client (read-only). Uses QGIS network stack (proxy/auth aware)."""
import json

from qgis.core import QgsBlockingNetworkRequest
from qgis.PyQt.QtCore import QByteArray, QUrl
from qgis.PyQt.QtNetwork import QNetworkRequest

from . import config


class ApiError(Exception):
    pass


def _call(payload):
    base = str(config.get("supabase_url")).rstrip("/")
    key = str(config.get("anon_key"))
    req = QNetworkRequest(QUrl(base + "/rest/v1/rpc/get_detections_in_polygon"))
    req.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
    req.setRawHeader(b"apikey", key.encode())
    req.setRawHeader(b"Authorization", ("Bearer " + key).encode())
    req.setRawHeader(b"User-Agent", b"dpvm-qgis/0.1")
    blocking = QgsBlockingNetworkRequest()
    err = blocking.post(req, QByteArray(json.dumps(payload).encode()))
    body = bytes(blocking.reply().content()).decode("utf-8", "replace")
    if err != QgsBlockingNetworkRequest.NoError:
        if "statement timeout" in body:
            raise ApiError("The server took too long: the area is too large or too dense. "
                           "Narrow the area or add filters.")
        raise ApiError("%s\n%s" % (blocking.errorMessage(), body[:500]))
    try:
        return json.loads(body)
    except ValueError:
        raise ApiError("Invalid JSON from server: " + body[:200])


def get_detections(area, filters, progress=None):
    """Load a whole area page by page (keyset pagination on array_id), up to
    config.MAX_TOTAL objects. progress(n_loaded) -> False cancels.
    Returns a FeatureCollection dict with 'truncated' (cap reached or cancelled)."""
    features, after, truncated = [], None, False
    while True:
        payload = dict(area)
        payload.update({k: v for k, v in filters.items() if v is not None})
        payload["p_max_count"] = min(config.PAGE_SIZE, config.MAX_TOTAL - len(features))
        if after:
            payload["p_after"] = after
        page = _call(payload)
        features.extend(page["features"])
        after = page.get("next_after")
        more = bool(page.get("truncated"))
        if progress is not None and progress(len(features)) is False:
            truncated = more or True
            break
        if not more:
            break
        if len(features) >= config.MAX_TOTAL:
            truncated = True
            break
    return {"type": "FeatureCollection", "features": features, "truncated": truncated}


GEOCODER = "https://data.geopf.fr/geocodage"   # IGN Géoplateforme, public


def _get_json(url):
    blocking = QgsBlockingNetworkRequest()
    req = QNetworkRequest(QUrl(url))
    req.setRawHeader(b"User-Agent", b"dpvm-qgis/0.1")
    if blocking.get(req) != QgsBlockingNetworkRequest.NoError:
        raise ApiError("Lookup failed: " + blocking.errorMessage())
    return json.loads(bytes(blocking.reply().content()).decode("utf-8", "replace"))


def _norm(x):
    import re
    import unicodedata
    x = "".join(c for c in unicodedata.normalize("NFD", x.casefold())
                if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", x).strip()


def _match_departement(name):
    """Local fuzzy match on the 101 départements (typos, missing hyphens/accents)."""
    from difflib import SequenceMatcher
    from .departements import DEPARTEMENTS
    n = _norm(name)
    best, score = None, 0.0
    for code, nom in DEPARTEMENTS:
        r = 1.0 if _norm(nom) == n else SequenceMatcher(None, n, _norm(nom)).ratio()
        if r > score:
            best, score = (code, nom), r
    if best is None:
        return None
    # short names (Ain, Var, Nord...) must match exactly: too many false positives otherwise
    if score == 1.0 or (len(n) > 5 and score >= 0.85):
        return best
    return None


def lookup_name(name):
    """Département (fuzzy, local) else commune (IGN geocoder, typo tolerant; add a
    département number to disambiguate, e.g. 'saint denis 93').
    Returns ('insee'|'dpt', code, label) or None."""
    dep = _match_departement(name)
    if dep:
        return "dpt", dep[0], "%s (dpt %s)" % (dep[1], dep[0])
    q = bytes(QUrl.toPercentEncoding(name)).decode()
    res = _get_json("%s/search?q=%s&type=municipality&limit=1" % (GEOCODER, q))
    feats = res.get("features") or []
    if feats and feats[0]["properties"].get("score", 0) >= 0.5:
        p = feats[0]["properties"]
        return "insee", p["citycode"], "%s (%s, %s)" % (p["city"], p["citycode"],
                                                      (p.get("context") or "").split(",")[1].strip()
                                                      if "," in (p.get("context") or "") else "")
    return None
