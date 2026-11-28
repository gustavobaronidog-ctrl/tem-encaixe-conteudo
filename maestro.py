"""Maestro: a cada execucao confere o que ja devia ter saido hoje e publica no maximo 1 de cada tipo.
Horarios em Brasilia. Nunca publica fora de 7h-22h. Estado gravado no GitHub na hora."""
import json, os, subprocess, sys, datetime as dt
import ig

BRT = dt.timezone(dt.timedelta(hours=-3))
# tipo: (arquivo da fila, arquivo de estado, horarios)
TIPOS = {
    "carrossel": ("fila.json", "estado.json", ["08:00", "12:00", "15:00"]),
    "reel": ("fila_reels.json", "estado_reels.json", ["10:00", "14:00", "17:00"]),
    "anuncio": ("fila_anuncios.json", "estado_anuncios.json", ["09:00", "12:30", "16:00"]),
    "extra": ("fila_extras.json", "estado_extras.json", ["11:30"]),
}


def ler(p, padrao):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else padrao


def gravar_no_github(arquivos, msg):
    subprocess.run(["git", "add", *arquivos], check=True)
    subprocess.run(["git", "commit", "-m", msg], check=True)
    for _ in range(3):
        if subprocess.run(["git", "pull", "--rebase", "-q"]).returncode == 0 and \
           subprocess.run(["git", "push", "-q"]).returncode == 0:
            return
    raise SystemExit("nao consegui gravar o estado no GitHub")


def rodada():
    if not os.environ.get("IG_TOKEN") or not os.environ.get("IG_USER_ID"):
        print("Segredos do Instagram ainda nao configurados (IG_TOKEN, IG_USER_ID). Nada publicado.")
        return []
    agora = dt.datetime.now(BRT)
    hoje = agora.strftime("%Y-%m-%d")
    if not (7 <= agora.hour < 22):
        print("fora da janela 7h-22h")
        return []
    hm = agora.strftime("%H:%M")
    erros = []
    for tipo, (ff, fe, horarios) in TIPOS.items():
        fila = ler(ff, [])
        est = ler(fe, {"proximo": 0, "dias": {}})
        devia = sum(1 for h in horarios if h <= hm)
        feitos = est["dias"].get(hoje, 0)
        if feitos >= devia:
            continue
        if est["proximo"] >= len(fila):
            erros.append(f"{tipo}: fila acabou. SOLUCAO: pedir ao Claude para abastecer {ff}, ou subir itens novos no fim do arquivo.")
            continue
        item = fila[est["proximo"]]
        try:
            if tipo == "carrossel":
                pid = ig.publicar_carrossel(item["slides"], item["legenda"])
            else:
                pid = ig.publicar_reel(item["video"], item["legenda"])
        except ig.IGErro as e:
            erros.append(f"{tipo} #{est['proximo']}: {e}")
            continue
        est["proximo"] += 1
        est["dias"] = {hoje: feitos + 1}
        est["ultimo_id"] = pid
        json.dump(est, open(fe, "w"), indent=1)
        gravar_no_github([fe], f"publicado {tipo} {est['proximo']}")
        print("publicado", tipo, pid)
    return erros


def main():
    import time
    fim = time.time() + 50 * 60
    ultimos = []
    while True:
        ultimos = rodada()
        for e in ultimos:
            print(e)
        agora = dt.datetime.now(BRT)
        if time.time() + 300 > fim or not (7 <= agora.hour < 22):
            break
        time.sleep(300)
    graves = [e for e in ultimos if "fila acabou" not in e]
    if graves:
        print("SOLUCAO GERAL: abra o Instagram e veja se o post saiu. Se o erro fala de token, gere um novo (veja LEIA-ME.md).")
        sys.exit(1)


if __name__ == "__main__":
    main()
