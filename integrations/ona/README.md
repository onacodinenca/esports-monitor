# Integració nativa al web d'Ona

Objectiu: la web existent mana. No cal una marca nova, capçalera duplicada, iframe ni full de tema independent.

## Referències visuals reals

- Portada: https://onacodinenca.cat/ — blocs Escolta el directe, Balcó del Vallès, Meteo a Codines, Notícies més llegides.
- Esports: https://onacodinenca.cat/etiquetes/esports — llistat editorial, titulars, dates i etiquetes.
- Tu Jugues: https://onacodinenca.cat/programa/tu-jugues — fitxa de programa, darrer podcast i taules.
- La Lliga Tu Jugues queda intacta.

El web accessible en text confirma estructura i contingut, però no els valors CSS originals. El workflow manual **Auditoria visual web d'Ona** captura aquestes tres pàgines a 1440 i 390 px i exporta PNG i JSON amb estils calculats, tipografies, classes i dimensions. No cal GPU ni tocar el web real. No s'ha executat encara.

## Component de prova

`marcador.js` i `marcador.css` són un prototip natiu que Techora pot carregar des del tema del CMS. El contenidor, títol i estil de bloc els aporta el web existent. El JS usa DOM i textContent, llegeix l'API pública i no conté dades de mostra.

Exemple de bloc (les classes de contenidor i títol les ha de proporcionar el tema real):

```html
<h2>Marcador codinenc</h2>
<div data-oc-marcador data-mode="compact"
     data-api="https://onacodinenca.github.io/esports-monitor/api/v1/matches.json"
     data-more="/esports"></div>
```

Per a la pàgina completa, canviar data-mode a full. La ruta /esports és una proposta, no una ruta creada. Techora pot configurar un proxy/cau same-origin i substituir data-api. Carregar JS/CSS des del web d'Ona; ajustar la variable --ocm-divider al separador del tema existent. No usar la CSS de la demo standalone.

## Abans d'implantar

1. Executar auditoria i comparar amb captures desktop/mòbil.
2. Identificar classes reals del bloc de serveis, títols, enllaços, llistes, taules i controls; adaptar el component sense sobreescriure el tema general.
3. Provar a staging en una columna real, en una pàgina de contingut i en mòbil, amb dades fictícies només privades.
4. Validar errors de xarxa, API buida i accessibilitat; evitar dependència de la càrrega de l'API per renderitzar la portada.
5. Acordar amb Robert/Techora la ruta, el bloc, el cau i el desplegament.

No s'ha modificat la web pública ni s'ha publicat el prototip. Les fonts esportives segueixen pendents d'autorització.


## Disseny verificat amb captures del 12/12/2026

Les captures del navegador normal (portada, etiqueta esports i notícia) substitueixen l'auditoria anti-bot que no va permetre recuperar el CSS real. Colors mesurats en píxels interiors uniformes: verd corporatiu #728F41, text #212529, fons blanc #FFFFFF, columna lateral #F2F2F2, vores #DFDFDF, avís WhatsApp #F4EEC1, etiqueta Nou #E6F2BA. Tipografia editorial serif, família exacta pendent de confirmar al CSS del tema. Georgia només com a aproximació en la demo. Amplada de contingut aproximada 1266/1527 de la captura, amb columna principal ~74% i lateral ~25%, i separació d'uns 10 px a l'escala mostrada. En producció heretar les mides del CMS, no codificar-les segons la captura.

**Canvi de proposta:** la portada ja té una franja verda "Resultats de la jornada" sota el bàner. Reutilitzar aquest bloc en lloc d'afegir un segon marcador lateral. El component admet data-mode="ticker" per alimentar la franja existent amb resultats sèniors confirmats; l'enllaç data-more porta a la secció Esports (ruta definitiva a acordar amb Techora). Si no hi ha resultats de la setmana, mostra un missatge neutre; no inventa marcadors. La pàgina d'esports reutilitza la capçalera i columna lateral reals, amb pestanyes Actualitat, Resultats, Agenda i Classificacions. La Lliga Tu Jugues segueix manual i independent.

Exemple per al bloc existent, conservant classes i estil del tema:
```html
<div data-oc-marcador data-mode="ticker"
     data-api="https://onacodinenca.github.io/esports-monitor/api/v1/matches.json"
     data-more="/esports"></div>
```

La demo local mostra dades fictícies, no es desplega al web públic. No s'han pujat les captures originals al repositori (contenen la sessió d'administració i elements del navegador).
