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

Per aggiungere un'opera: metti l'immagine con lo stesso nome in `img/t/` (texture leggera) e `img/f/` (alta risoluzione), aggiungi il rapporto larghezza/altezza in `ASPECT` e una riga in `ART`. Su GitHub i nomi dei file distinguono maiuscole e minuscole.
