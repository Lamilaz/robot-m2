# mBot2 Toolkit — simulation CoppeliaSim + contrôle robot réel

Boîte à outils pour développer des algorithmes **mBot2** (Makeblock / CyberPi) :
on écrit du **code `mbot2` natif**, on le **simule** dans CoppeliaSim, et on
l'**exécute sur le vrai robot** — le tout depuis Python, sans dépendre de mBlock.

## Principe

```
        code mbot2 natif
        ┌──────────────┐
        │  forward()…  │
        └──────┬───────┘
               │
   ┌───────────┴────────────┐
   ▼                        ▼
SIMULATION                ROBOT RÉEL
(émulation mbot2→legacy   (protocole série F3…F4
 → CoppeliaSim)            capturé → exec MicroPython)
```

- **Émulation** : `mbot2` / `cyberpi` / `mbuild` sont émulés et traduits vers le
  protocole legacy Orion que comprend le script Lua de la simu CoppeliaSim.
- **Robot réel** : le protocole propriétaire mBlock↔CyberPi a été **capturé et
  décodé** (voir [docs/PROTOCOL.md](docs/PROTOCOL.md)) ; on exécute du Python
  directement sur le robot.

## Composants

| Fichier | Rôle |
|---|---|
| `miniBlock.py` | **GUI** « mBlock-like » : éditeur, sélection COM, RUN simu, **▶ Robot (direct)**, logs. Contient l'émulation `mbot2/cyberpi/mbuild`. |
| `protocol.py` | Encodeur du protocole série mBot2 (F3…F4), `run_program()` (upload/exec natif, chunking base64). |
| `coppelia.py` | **Skills** API distante CoppeliaSim (connect, load_scene, start/stop, handle, position, vision_intensity). |
| `harness.py` | Banc de test : lance un algo, mesure la trajectoire/perf via l'API distante. |
| `run_compare.py` | Compare plusieurs algos sur une scène et les classe. |
| `linefollow.py` | Suivi de ligne (v1, WIP) : émulation `quad_rgb_sensor` analogique + correction proportionnelle. |
| `programme_portable.py`, `mbot2_starter.py` | Exemples de programmes mBot2. |
| `sim.py`, `simConst.py`, `remoteApi.dll` | Bindings remote API CoppeliaSim (redistribuables). |

## Pré-requis (hors repo, voir `.gitignore`)
- **CoppeliaSim 4.1** (lance un service remote API sur le port 19997).
- **com0com** : paire de ports série virtuels `COM5 ↔ COM6` pour la simu.
- mBot2 réel branché en USB (CH340) pour l'exécution directe.

## Usage rapide

**Simulation** : ouvrir une scène dans CoppeliaSim (COM port = COM6, Robot power
= true, Play), puis `python miniBlock.py` → port **COM5** → **RUN**.

**Robot réel** : dans miniBlock, bouton **▶ Robot (direct)** (port **COM3**).

**Banc de test** :
```python
import harness
cid = harness.connect()
print(harness.run_test(cid, "import mbot2\nmbot2.forward(80, 2)"))
```

## Labo suivi de ligne (`lf_*.py`)

Backend de simulation **direct** : `simrobot.py` pilote les joints des roues via
l'API distante (plus de pont série com0com→Lua, fragile). CoppeliaSim tourne en
**headless** (`coppeliaSim.exe -h "scene.ttt"`) → pas de dialogue GUI bloquant.

| Fichier | Rôle |
|---|---|
| `simrobot.py` | Émule `mbot2/mbuild` en commandant les joints (API distante). |
| `lf_harness.py` | Env **synchrone** (reproductible) + scoring suivi de ligne + contrôleurs P/PD/turbo. |
| `lf_sweep.py` / `lf_refine.py` | Sweep de ~170 configs + raffinage vitesse **et robustesse au bruit**. |
| `lf_run.py` | Run avec trace → carte ASCII de la piste (circuit en 8). |
| `lf_transpile.py` | Champion simu → `champion_mbot2.py` (loi normalisée, calibrable). |

**Méthode clé** : mode **synchrone** (`simxSynchronousTrigger`) → runs 100 %
reproductibles (le temps-réel donnait des résultats non-déterministes inexploitables).

🏆 **Champion** : `P kp=11 base=11` → **tour complet en 13.8 s, 100 % sur la ligne,
robuste au bruit capteur**. Transpilé dans `champion_mbot2.py` (uploadable via
`protocol.run_program`, 3 constantes à calibrer : `OFFSET_MAX`, `SIGN`, `BASE`).

Recherche exhaustive (~190 configs, 5 structures : P / PD / bang-bang / turbo /
adaptatif). Le **pur-P l'emporte** : sans terme dérivé, il est insensible au bruit
capteur (transfert robot réel optimal). L'adaptatif (vite sur droites) complète
plus vite mais coupe les virages (ratio < 95 %) ; le turbo et le PD agressif
s'effondrent sous bruit. base ≥ 12 = décrochage au premier virage serré.

## État (tâches)
- ✅ Transpilation mbot2 → simu (validée)
- ✅ Interface unifiée mbot2 + harness multi-environnements
- ✅ Uploader autonome via protocole capturé (validé sur le robot)
- ✅ Upload/run natif intégré à miniBlock + Skills CoppeliaSim
- ✅ **Backend simu direct-joints + harness synchrone reproductible**
- ✅ **Suivi de ligne : champion trouvé par sweep (tour 13.8 s, 100 %, robuste)**
- ✅ **Champion transpilé en code mbot2 prêt à uploader**
- ⏳ Validation moteurs sur robot réel (en attente du feu vert utilisateur)
- ⏳ Sortie de labyrinthe ; exploitation fine des capteurs (gris analogique)

## Note
Le code propriétaire mBlock extrait lors du reverse-engineering du protocole
n'est **pas** versionné (cf. `.gitignore`). Seuls nos octets capturés
(`sniff_dev3_*.bin`) et nos outils d'analyse le sont.
