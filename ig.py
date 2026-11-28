"""Publicacao no Instagram (API oficial, login do Instagram). Sem dependencias alem de requests/cryptography."""
import os, time, json, base64, hashlib, requests

GRAPH = "https://graph.facebook.com/v21.0"
REPO = os.environ.get("GITHUB_REPOSITORY", "gustavobaronidog-ctrl/tem-encaixe-conteudo")
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"


class IGErro(Exception):
    pass


def _fernet():
    from cryptography.fernet import Fernet
    chave = hashlib.sha256(os.environ["IG_APP_SECRET"].encode()).digest()
    return Fernet(base64.urlsafe_b64encode(chave))


def token():
    """token.enc (renovado pelo robo) tem prioridade sobre o segredo IG_TOKEN."""
    if os.path.exists("token.enc") and os.environ.get("IG_APP_SECRET"):
        try:
            return _fernet().decrypt(open("token.enc", "rb").read()).decode()
        except Exception:
            pass
    return "".join(os.environ["IG_TOKEN"].split())


def user_id():
    return "".join(os.environ["IG_USER_ID"].split())


def _post(path, **dados):
    dados["access_token"] = token()
    r = requests.post(f"{GRAPH}/{path}", data=dados, timeout=60)
    j = r.json()
    if r.status_code >= 400 or "error" in j:
        raise IGErro(f"{path}: {j.get('error', j)}")
    return j


def _get(path, **p):
    p["access_token"] = token()
    r = requests.get(f"{GRAPH}/{path}", params=p, timeout=60)
    j = r.json()
    if r.status_code >= 400 or "error" in j:
        raise IGErro(f"{path}: {j.get('error', j)}")
    return j


def arquivo_no_ar(caminho):
    r = requests.head(RAW + caminho, timeout=30, allow_redirects=True)
    return r.status_code == 200


def esperar(cid, tentativas=40):
    for _ in range(tentativas):
        s = _get(cid, fields="status_code").get("status_code")
        if s == "FINISHED":
            return
        if s in ("ERROR", "EXPIRED"):
            raise IGErro(f"midia {cid} com status {s}")
        time.sleep(15)
    raise IGErro(f"midia {cid} nao ficou pronta a tempo")


def publicar_carrossel(slides, legenda):
    for s in slides:
        if not arquivo_no_ar("imagens/" + s):
            raise IGErro(f"imagem ainda nao esta no ar: imagens/{s}")
    filhos = []
    for s in slides:
        j = _post(f"{user_id()}/media", image_url=RAW + "imagens/" + s, is_carousel_item="true")
        filhos.append(j["id"])
    for f in filhos:
        esperar(f)
    c = _post(f"{user_id()}/media", media_type="CAROUSEL", children=",".join(filhos), caption=legenda)
    esperar(c["id"])
    return _post(f"{user_id()}/media_publish", creation_id=c["id"])["id"]


def publicar_reel(video, legenda):
    if not arquivo_no_ar("reels/" + video):
        raise IGErro(f"video ainda nao esta no ar: reels/{video}")
    c = _post(f"{user_id()}/media", media_type="REELS", video_url=RAW + "reels/" + video,
              caption=legenda, share_to_feed="true")
    esperar(c["id"])
    return _post(f"{user_id()}/media_publish", creation_id=c["id"])["id"]


def renovar_token():
    j = requests.get(GRAPH + "/oauth/access_token", params={"grant_type": "fb_exchange_token", "client_id": "970085075765951", "client_secret": os.environ["IG_APP_SECRET"].strip(), "fb_exchange_token": token()}, timeout=60).json()
    if "access_token" not in j:
        raise IGErro(f"renovar token: {j}")
    open("token.enc", "wb").write(_fernet().encrypt(j["access_token"].encode()))
    return j.get("expires_in")
