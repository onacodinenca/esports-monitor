# Validació de fonts — 11/12/2026

**Cap font activada.** La lectura web pública no implica una API accessible ni autorització de reutilització.

| Font | Evidència | Pendent |
|---|---|---|
| El Rebot | Fitxa club 208, categories i agenda setmanal. | Permís, format d'integració, comprovació HTTP i resultats actualitzats. |
| HoqueiHub | Fitxa de club i fitxes de partit amb ID estable, classificació i estat d'actualització de la font. | Resposta del Marc (contactat), endpoint i identificadors de tots els equips de la temporada. |
| WanaFutbol | Fitxa del primer equip, agenda, marcadors, classificació orientativa i enllaços a actes FCF. | Autorització expressa abans d'extracció sistemàtica; identificadors i cobertura de la base. |
| Calendaris.cat | Subscripcions ICS de FCBQ i FCF; potencial font d'agenda. | Identificar els feeds exactes dels clubs codinencs i acordar ús públic. No assumir que incloguin resultats. |

## Fonts verificades mitjançant lectura web
- https://rebot.cat/club/208
- https://hoqueihub.cat/club/1-chp-sant-feliu-c
- https://hoqueihub.cat/match/92820-chp-sant-feliu-vs-hoquei-club-ripoll
- https://hoqueihub.cat/legal
- https://wanafutbol.com/equipo/cf-sant-feliu-de-codines-tercera-catalana-a
- https://wanafutbol.com/pagina/aviso-legal
- https://wanafutbol.com/pagina/contacto — info@wanafutbol.com
- https://calendaris.cat/ — contacte@calendaris.cat

L'entorn de prova local no resol els dominis externs (curl 6); això no demostra cap bloqueig dels proveïdors. La prova manual de GitHub Actions només comprova la resposta HTTP HEAD d'una pàgina pública per font, no recull ni publica contingut i no envia Telegram. Un 405 indica HEAD no suportat, no que la pàgina sigui inaccessible. No s'ha d'interpretar cap 2xx com a permís d'extracció o API funcional.

## Criteris abans d'activar
- Autorització/condicions acordades, atribució, límits de freqüència.
- ID persistent, local/visitant, data/hora Europe/Madrid, estat explícit, marcador, competició i club.
- Diferenciar absència de resultat, zero, ajornament i fallada de font.
- Comparar calendari i resultats amb actes o font federativa durant una jornada.
- Validar frescor i cobertura, executar en sec sense publicació; activar només després.
- Telegram només per errors; no s'intervé en la Lliga Tu Jugues.
