# 04 · Load a repair order (Sequence)

How the side panel gets the car it's working on: the page is rendered from the DB, the
content script **scrapes** it, and the panel reads it back. The panel never asks the backend
"what RO is this?" — it reads the page (mirroring how the real extension reads a shop UI it
doesn't own).

```mermaid
sequenceDiagram
  autonumber
  actor U as Mechanic
  participant Site as Fake site (:5173)
  participant API as Backend (:8000)
  participant DB as Postgres
  participant CS as Content script
  participant Panel as Side panel

  U->>Site: open RO page (?ro=1)
  Site->>API: GET /repair-orders/1
  API->>DB: select RO + vehicle + inspection.items
  DB-->>API: rows
  API-->>Site: RepairOrderOut (JSON)
  Site->>Site: render DOM with data-field="..." attrs

  U->>Panel: open the side panel
  Panel->>API: GET /repair-orders  (car roster for the switcher)
  API-->>Panel: [RepairOrderSummary]
  Panel->>CS: chrome.tabs.sendMessage GET_RO
  CS->>Site: querySelector the data-field DOM
  Site-->>CS: scraped values
  CS-->>Panel: ScrapedRO { id, roNumber, vehicle, items }
  Panel->>Panel: show car + open the sound widget

  Note over Panel,Site: car switch → chrome.tabs.update(?ro=N)<br/>then re-scrape (panel follows the page)
```

### Why this shape
- **Scrape, not fetch, for "which RO is on screen"** — the real product runs on top of shop
  software it can't query for the active RO; only the page knows. The toy keeps that contract.
- **Roster from the API** — the switcher's labels come from `GET /repair-orders` (the list),
  but the *displayed* values come from the scrape.
- **Deep-link nav** — clicking a car in the panel points the tab at `?ro=N`; the page
  reloads, the content script re-injects, the panel polls `GET_RO` until it matches.
