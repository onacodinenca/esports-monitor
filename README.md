# Marcador codinenc — Ona Codinenca

Versió pilot 0.1. Un únic registre de partits per alimentar la web, l'app i la redacció. La Lliga Tu Jugues no està integrada ni es modifica. Telegram només envia incidències, mai resultats, canvis d'horari, ajornaments oficials o resolucions.

## Arrencada local (Python 3.11+)

```sh
python3 -m unittest discover -s tests -v
python3 monitor.py --offline --no-alerts
python3 serve.py
```

- Redacció: http://127.0.0.1:8765/internal/
- Web pública: http://127.0.0.1:8765/public/
- Bloc de portada: http://127.0.0.1:8765/public/?compact=1
- API de lectura: http://127.0.0.1:8765/public/api/v1/matches.json

No hi ha resultats inventats al paquet. La versió inicial permet introduir partits manualment i exportar-los; totes les fonts remotes estan desactivades fins a obtenir accés autoritzat i comprovar el contracte de dades real. El servidor d'edició és exclusivament local (loopback): no és una aplicació multiusuari autenticada. No exposeu el port a Internet. Per publicar canvis locals, reviseu i versioneu `data/overrides.json`; després executeu el workflow remot. Per una redacció multiusuari, caldrà un backend autenticat.

## Repositori i publicació

1. Repositori creat: `onacodinenca/esports-monitor` (públic). Un repositori públic també exposa `data/state.json` i el codi; no hi deseu secrets, dades personals ni notes privades. GitHub Pages en repositoris privats depèn del pla.
2. Codi inicial incorporat al branch `main`, incloent `.github/workflows/sync.yml`.
3. A Settings → Pages, seleccionar **GitHub Actions**. Permetre que el workflow escrigui al repositori i al desplegament Pages (segons les polítiques de l'organització). La branca ha de permetre l'actualització del bot.
4. A Actions, executar manualment **Sincronització esportiva**. La tasca actualitza el JSON, conserva l'estat i publica exclusivament `public/`. El cron està preparat però comentat fins que es validin les fonts i Pages. Quan s’activi, usarà UTC i GitHub pot endarrerir execucions; hores i dates dels partits es mostren en Europe/Madrid. Les consultes estan desactivades per defecte.
5. Quan el desplegament sigui verificat, afegir el bloc a la web d'Ona (substituir l'URL per la que indiqui Pages):

```html
<iframe title="Marcador codinenc" src="https://onacodinenca.github.io/esports-monitor/?compact=1" width="100%" height="720" loading="lazy" style="border:0"></iframe>
```

Enllaç a la secció completa: URL Pages sense `?compact=1`. Cal validar el CMS, les seves restriccions d'iframe i el disseny mòbil abans de publicar a la portada. L'app pot llegir `api/v1/matches.json` (JSON GET; sense credencials). Verificar CORS si s'utilitza des d'un navegador en un altre domini.

## Fonts

- El Rebot: https://rebot.cat/club/208 — accés de servidor i permís de reutilització pendents.
- HoqueiHub: https://hoqueihub.cat/club/1-sant-feliu-codines-c-h-p — accés públic visualitzat; consulta d'API pendent de resposta de Marc.
- WanaFutbol: https://wanafutbol.com/equipo/cf-sant-feliu-de-codines-tercera-catalana-a — accés públic visualitzat; accés de servidor, llicència i API pendents.

`monitor.py` implementa un connector JSON genèric, no extractors HTML específics. Cada font requereix un endpoint autoritzat que compleixi el contracte següent, o un adaptador específic encara per implementar. No s'han verificat APIs reals. No habiliteu una font només posant-hi la URL HTML. Demaneu permís per recollir i republicar la informació amb atribució. `config/sources.json` conté els identificadors i enllaços; només activar una font després de provar-la.

## Contracte API d'entrada (exemple fictici, no inclòs en producció)

```json
{
  "matches": [{"id":"club-a:2026:partit-123","sport":"Futbol","club":"Club exemple","competition":"Sènior","home":"Local exemple","away":"Visitant exemple","local_side":"home","senior":true,"start_at":"2026-12-12T18:00:00+01:00","expected_end_at":"2026-12-12T20:00:00+01:00","status":"final","home_score":2,"away_score":1,"source_url":"https://example.org/partit-123"}],
  "standings": [{"id":"club-a:2026:lliga","sport":"Futbol","team":"Local exemple","competition":"Sènior","rank":4,"played":11,"points":18}]
}
```

- `id` canònic i estable, compartit entre fonts i correccions. Cal un mapa d'equivalències si cada font té els seus identificadors. No deduïm equivalències per noms aproximats.
- `status`: `scheduled`, `final`, `postponed`, `cancelled`. Un resultat 0–0 és vàlid si l'estat és final. Els altres estats tenen marcadors `null`.
- `empty_ok:true` només si la font confirma que no hi ha partits en el període; un HTML inesperat o JSON buit sense aquesta marca és una fallada.
- `standings` és opcional: si no es proporciona, es manté l'última classificació coneguda. Les classificacions només es publiquen quan existeixen dades de font.
- `data/manual.json`: llista de partits amb el mateix esquema. `data/overrides.json`: correccions prioritàries amb el mateix esquema. Una correcció manual no s'elimina automàticament; revisar-la si el partit torna a canviar.

## Alertes i estat

Configureu `TELEGRAM_BOT_TOKEN` i `TELEGRAM_CHAT_ID` com a secrets de GitHub Actions, mai dins del repositori. No cal un bot diferent si es decideix reutilitzar-ne un, però es recomana un canal/grup tècnic separat. Per defecte: tres consultes consecutives fallides, sis hores de marge des del final previst (si no hi ha final previst, inici + dues hores), i discrepàncies entre marcadors amb el mateix ID. Una incidència oberta només envia un avís; si Telegram falla es torna a intentar. Les incidències de marcador conflictiu no es publiquen fins a la correcció manual. Els resultats normals i la resolució no generen cap missatge. Els errors catastròfics del mateix workflow (p. ex. GitHub caigut) necessiten monitorització externa independent; de moment apareixeran a Actions.

## Limitacions i següent validació

- Proves unitàries amb dades sintètiques, no una jornada esportiva real.
- Cal implementar/mapejar els formats reals de les tres fonts i verificar permisos de publicació, disponibilitat, cobertura i dates.
- No hi ha autenticació multiusuari, encara. No hi ha integració amb la Lliga Tu Jugues.
- Pages és un servei estàtic. Les correccions es poden fer al portal local i versionar; una edició web compartida requeriria un backend (p. ex. Supabase amb RLS i autenticació).
