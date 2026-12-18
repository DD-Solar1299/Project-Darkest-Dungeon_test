"""Isolated V3 Alpha frontend review. Not the product bootstrap; no game/service access."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HTML = ROOT / "alpha.html"
MARKER = '<script type="application/json" id="alpha-data">'
END = '</script>'

def read_payload():
    html = HTML.read_text(encoding="utf-8")
    start = html.index(MARKER) + len(MARKER)
    end = html.index(END, start)
    data = json.loads(html[start:end])
    catalog_paths = sorted((ROOT / "Languages" / "Default").glob("*.json"))
    catalog_paths.append(ROOT / "Languages" / "User" / "ko2.json")
    catalogs = {}
    reference = None
    for path in catalog_paths:
        item = json.loads(path.read_text(encoding="utf-8"))
        keys = item["keys"]
        if item["schema_version"] != 1 or len(keys) != 1189 or item["language_id"] in catalogs:
            raise ValueError("Invalid alpha language catalog")
        if reference is None:
            reference = set(keys)
        if set(keys) != reference or not all(isinstance(v, str) for v in keys.values()):
            raise ValueError("Catalog key/type mismatch")
        catalogs[item["language_id"]] = {
            "name": item["native_name"],
            "keys": {key: keys[key] for key in data["keys"]},
        }
    if catalogs != data["locales"] or len(catalogs) != 14:
        raise ValueError("Catalog projection mismatch; rebuild and review HTML")
    data["locales"] = catalogs
    safe = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return html[:start] + safe + html[end:], data

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Validate catalog and route data without Qt")
    parser.add_argument("--smoke", action="store_true", help="Render the isolated Qt review window, check 55 routes, then exit")
    args = parser.parse_args()
    html, data = read_payload()
    if len(data["routes"]) != 55 or len({r["id"] for r in data["routes"]}) != 55 or len(data["groups"]) != 10:
        raise ValueError("Route inventory mismatch")
    if args.check:
        print("Catalogs: 14; routes: 55; groups: 10; projected keys:", len(data["keys"]))
        return 0
    from PySide6.QtCore import QTimer, QUrl
    from PySide6.QtWidgets import QApplication, QMainWindow
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings, QWebEngineUrlRequestInterceptor
    from PySide6.QtWebEngineWidgets import QWebEngineView

    class BlockExternal(QWebEngineUrlRequestInterceptor):
        def interceptRequest(self, info):
            if info.requestUrl().scheme() not in ("about", "data"):
                info.block(True)

    app = QApplication([sys.argv[0]])
    win = QMainWindow()
    win.setWindowTitle("DD Viewer — V3 Alpha (frontend review)")
    win.setMinimumSize(800, 600)
    win.resize(1280, 800)
    profile = QWebEngineProfile(win)  # off-the-record
    interceptor = BlockExternal(profile)
    profile.setUrlRequestInterceptor(interceptor)
    class ReviewPage(QWebEnginePage):
        def javaScriptAlert(self, security_origin, message):
            if message == "DD1_ALPHA_CLOSE_WINDOW":
                QTimer.singleShot(0, win.close)
            else:
                super().javaScriptAlert(security_origin, message)

    page = ReviewPage(profile, win)
    page.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
    page.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, False)
    view = QWebEngineView(win)
    view.setPage(page)
    win.setCentralWidget(view)
    page.windowCloseRequested.connect(win.close)
    def ready(ok):
        if not ok:
            app.exit(2)
            return
        page.runJavaScript("window.qtAlphaClose = () => alert(\"DD1_ALPHA_CLOSE_WINDOW\");")
        if args.smoke:
            code = """(() => {try {let n=0;for(const r of D.routes){navigate(r.id);if(s.route!==r.id||!document.querySelector('#content h1'))return false;n++}for(const id of Object.keys(D.locales)){s={...s,locale:id};render();if(document.documentElement.lang!==id)return false}return n===55}catch(e){return false}})()"""
            page.runJavaScript(code, lambda success: app.exit(0 if success is True else 3))
    view.loadFinished.connect(ready)
    if args.smoke:
        QTimer.singleShot(30000, lambda: app.exit(4))
    win.show()
    view.setHtml(html, QUrl("about:blank"))
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
