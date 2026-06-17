# Protocole série mBot2 / CyberPi (décodé)

Reconstruit empiriquement par capture USBPcap d'un téléversement mBlock → robot,
puis validé en réécrivant les trames à la main (le robot exécute nos commandes).

Firmware observé : CyberPi `44.01.013` (ESP32, MicroPython).

## Format de trame

```
F3 │ A │ B │ DATA │ CHK │ F4
```

| Champ | Valeur |
|-------|--------|
| `F3` / `F4` | délimiteurs début / fin |
| `B`   | `(len(DATA) - 1) & 0xFF` — longueur des données |
| `A`   | `(B - 0x0D) & 0xFF` — dérivé de B |
| `CHK` | `somme(DATA) & 0xFF` — checksum |

> Limite : `B` est sur 1 octet ⇒ `DATA` ≤ 256 octets par trame
> (les gros programmes sont donc chunkés, cf. `protocol.run_program`).

## Commande exec (exécuter du Python)

`DATA = 00 28 04 00 00 │ <len:2 LE> │ <code utf-8>`

Le robot répond par une trame contenant `{"ret":None}` (accusé).
La **sortie `print()`** du code revient en **texte brut** (hors trame),
entre l'accusé heartbeat et l'accusé `ret` — c'est ainsi qu'on lit les capteurs :

```python
send_exec(ser, "import mbuild; print(mbuild.quad_rgb_sensor.get_gray(1))")
# -> "….<valeur>…." en texte brut dans la réponse
```

## Heartbeat

`DATA = 00 0D 00 00` (envoyé avant chaque commande).

## Séquence d'upload de fichier (observée, non ré-implémentée)

mBlock écrit un fichier persistant puis reboote :
1. exec `try: import config / except: pass`
2. exec `config.write_config("repl_enable", False)`  ← désactive le REPL
3. ouvre `/flash/_xx_main.py`  (commande `5e 01`)
4. écrit le code            (commande `5e 02`)
5. reboot → le programme tourne au démarrage

Pour **exécuter** un programme (cas d'usage tests/algorithmes), la commande
**exec** suffit (cf. `protocol.run_program`, chunking base64). Le file-write
(programme *persistant* après débranchement) reste à ré-implémenter si besoin.

## Fichiers de référence
- `sniff_dev3_OUT.bin` / `sniff_dev3_IN.bin` : octets capturés (host↔robot)
- `analyze_checksum.py`, `analyze2.py`, `frame_decode.py` : outils de décodage
- `protocol.py` : encodeur/uploader validé
