# Galleria 3D

Sito statico: `index.html` (three.js 0.170 da CDN jsdelivr via importmap) + `img/` (t = texture, f = alta risoluzione) + `fonts/` (Titillium Web). Nessuna build: i file si pubblicano così come sono.

## Avvio in locale

Serve un server statico: aprendo `index.html` con doppio clic (`file://`) il browser blocca le texture e le opere non compaiono.

    python3 -m http.server 8000     # poi apri http://localhost:8000
    # oppure: npx serve .

## Pubblicazione su GitHub Pages

1. Carica il contenuto di questa cartella nella radice del repository (branch `main`).
2. Su GitHub: **Settings → Pages → Build and deployment → Source: Deploy from a branch**, branch `main`, cartella `/ (root)`.
3. Dopo un paio di minuti il sito è online su `https://giacomoflaim.github.io/brunoflaim/`.

Il file `.nojekyll` dice a GitHub di pubblicare i file senza elaborarli.

## Dominio personalizzato

1. Il file `CNAME` nella radice contiene il dominio `brunoflaim.it`
   (in alternativa, inseriscilo in **Settings → Pages → Custom domain**: GitHub crea il file da solo).
2. Dal pannello DNS del registrar:
   - per `www.brunoflaim.it`: record **CNAME** `www` → `giacomoflaim.github.io`
   - per il dominio nudo `brunoflaim.it`: quattro record **A** verso
     `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
     (e, se vuoi IPv6, record **AAAA** verso `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`)
3. Quando il DNS si è propagato, attiva **Enforce HTTPS** in Settings → Pages.

Consigliato: verificare il dominio in **Settings (del profilo) → Pages → Add a domain**, così nessun altro può usarlo su GitHub.

## Struttura di `index.html`

1 geometria piano terra · 2 catalogo opere (ART) · 3 renderer · 4 texture · 5 architettura · 5b piano interrato · 7 collisioni · 8 interazione · 9 modale · 10 loop. Il piano interrato è spostato di OX = 40 m sull'asse x.

La sezione 6b carica il realismo descritto qui sotto.

## Realismo: piano terra e interrato

Pareti, volta, soffitti, pavimento e zoccolino usano luce e ombre cotte in Blender; il rilievo dell'intonaco è ricavato dalle foto, le piastrelle sono disegnate nello shader. `?realismo=0` mostra la scena di prima. Se i file non si caricano, resta quella.

**Piano interrato:** stessa tecnica, con texture colore ricavate dalle foto (pietra, cemento, ghiaia), linoleum disegnato dal codice e pannelli, travi, plinto e scala con luce cotta. Si carica dopo il piano terra. Non sposta nulla: opere, cavalletti, ringhiere e binari sono gli stessi di prima.

**La luce cotta contiene le ombre delle cornici:** dopo aver spostato o aggiunto un'opera, rifai il bake. `bake.py` legge posizioni e misure da `ART` e `ASPECT` (una riga per opera, con `wall`, `a`, `y`, `h` in quest'ordine). Pedane, Pietre, bancone e muri sono invece scritti in `bake.py`: se cambia l'architettura vanno aggiornati lì.

Per l'interrato, `textures_b.py` ritaglia IMG_8733 (pietra), IMG_8736 (cemento) e IMG_8739 (ghiaia); `bake_b.py` legge pannelli e opere da `index.html`, mentre muri, archi, pilastro e scala sono scritti nello script.

### Palette (stimata dalle foto)

| Materiale | Colore |
|---|---|
| Intonaco | `#ECEAE5` |
| Pavimento | `#4D4D4B` |
| Interrato: pietra / cemento (media) | `#786F63` / `#928C82` |
| Interrato: pannelli / travi | `#C6BBA8` / `#E4E2DC` |
| Zoccolino, piastrella / fuga | `#57544E` / `#827D74` |
| Luce faretti | circa RGB (1, 0.89, 0.76) lineare |

### Pipeline foto → texture

`plaster.py`: ritaglio di solo intonaco (IMG_8710, IMG_8711) → divisione per la versione sfocata (toglie la luce) → passa-banda → resa ripetibile → rilievo grigio 512 px = 2 m. Lo shader ne ricava l'ombreggiatura (intensità in `loadRealism`, `index.html`).

Le foto originali stanno **fuori dal repo** (contengono persone e recapiti, e il repo è pubblico). Anche `confronto/` è ignorata da git.

### Comandi

Dalla radice del repo, con Blender 5.3:

    B=/Applications/Blender.app/Contents/MacOS/Blender
    $B --background --factory-startup --python tools/realism/plaster.py -- "<cartella foto primo piano>"
    $B --background --factory-startup --python tools/realism/bake.py -- 512     # 128 per una prova veloce
    $B --background --factory-startup --python tools/realism/textures_b.py -- "<cartella foto piano interrato>"
    $B --background --factory-startup --python tools/realism/bake_b.py -- 512

Cosa controllare: in `assets/realism/lightmap.webp` aloni morbidi e ombre senza grana; nel sito nessuna fessura sugli spigoli e intonaco non a chiazze.

Render prima/dopo e misure (Node 22+ e Google Chrome), con il server locale acceso sulla porta 8000:

    node tools/realism/measure.mjs /tmp/realismo
    FLOOR=b node tools/realism/measure.mjs /tmp/interrato

Se dopo una modifica il browser mostra ancora la versione vecchia, ricarica senza cache (Cmd+Shift+R).

### Budget

Asset totali sotto 5–8 MB · draw call sotto 100 (**ancora superate: circa 270 all'ingresso**) · 60 fps desktop, almeno 30 su telefono medio · texture fino a 2k sulle superfici grandi, 1k sul resto.

Ancora da fare: texture in KTX2 (oggi WebP), compressione del GLB con gltf-transform, prova su un telefono vero.

Per aggiungere un'opera: metti l'immagine con lo stesso nome in `img/t/` (texture leggera) e `img/f/` (alta risoluzione), aggiungi il rapporto larghezza/altezza in `ASPECT` e una riga in `ART`. Su GitHub i nomi dei file distinguono maiuscole e minuscole.
