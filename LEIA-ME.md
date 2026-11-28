# Robo de publicacao do Tem Encaixe

Publica sozinho pelo GitHub Actions (sem o Claude). Segredos (Settings > Secrets > Actions): IG_TOKEN, IG_USER_ID, IG_APP_SECRET.
Nunca coloque senhas ou tokens em arquivos do repositorio.
Filas: fila.json (carrosseis), fila_reels.json, fila_anuncios.json, fila_extras.json (1 video extra por dia). Estado: estado*.json (campo proximo).
Se o robo avisar erro de token: gere novo token na Meta e atualize o segredo IG_TOKEN (apague token.enc).
