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
