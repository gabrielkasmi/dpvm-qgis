from qgis.PyQt.QtCore import QSettings

PREFIX = "dpvm_qgis/"
DEFAULTS = {
    "supabase_url": "https://zelhliylrlktnasircwp.supabase.co",  # public
    "anon_key": "sb_publishable_rKz4rtTA3hpRxPgN3C3yAg_bbT5iTBi",  # pragma: allowlist secret  (public publishable key, also shipped in deeppvmapper.fr JS; read-only access via RLS)
}
RELEASE = "2027.01"
PAGE_SIZE = 5000      # objects per API call
MAX_TOTAL = 50000     # objects per load (largest département = 41k)


def get(key):
    v = QSettings().value(PREFIX + key, DEFAULTS[key])
    return v if v not in (None, "") else DEFAULTS[key]


def put(key, value):
    QSettings().setValue(PREFIX + key, value)
