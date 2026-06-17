"""
Skills CoppeliaSim : wrapper propre de l'API distante (legacy remote API).

Necessite sim.py, simConst.py, remoteApi.dll dans le meme dossier, et un
service remote API actif (port 19997, demarre automatiquement par CoppeliaSim).

Exemple :
    from coppelia import Coppelia
    cop = Coppelia().connect()
    cop.load_scene(r"...\\Line follower.ttt")
    cop.start()
    mbot = cop.handle("mBot")
    print(cop.position(mbot))
    cop.stop(); cop.close()
"""
import time

import sim


class Coppelia:
    def __init__(self, host="127.0.0.1", port=19997):
        self.host = host
        self.port = port
        self.cid = -1
        self._streamed = set()

    # --- connexion ---
    def connect(self, timeout_ms=5000):
        sim.simxFinish(-1)
        self.cid = sim.simxStart(self.host, self.port, True, True, timeout_ms, 5)
        if self.cid == -1:
            raise RuntimeError("Connexion CoppeliaSim echouee (port 19997 actif ?)")
        return self

    def close(self):
        sim.simxFinish(self.cid)

    def __enter__(self):
        return self.connect()

    def __exit__(self, *a):
        self.close()

    # --- scenes / simulation ---
    def load_scene(self, path, server_side=True):
        """Charge une scene .ttt (server_side=True : chemin sur la machine CoppeliaSim)."""
        self.stop()
        time.sleep(0.4)
        opt = 0 if server_side else 0xFF
        r = sim.simxLoadScene(self.cid, path, opt, sim.simx_opmode_blocking)
        time.sleep(1.0)
        self._streamed.clear()
        return r == 0

    def start(self, settle=1.5):
        sim.simxStartSimulation(self.cid, sim.simx_opmode_blocking)
        time.sleep(settle)

    def stop(self):
        sim.simxStopSimulation(self.cid, sim.simx_opmode_blocking)

    # --- objets ---
    def handle(self, name):
        r, h = sim.simxGetObjectHandle(self.cid, name, sim.simx_opmode_blocking)
        if r != 0:
            raise KeyError(f"objet introuvable: {name}")
        return h

    def list_objects(self):
        """Renvoie {nom: handle} de tous les objets de la scene."""
        r, handles, _i, _f, names = sim.simxGetObjectGroupData(
            self.cid, sim.sim_appobj_object_type, 0, sim.simx_opmode_blocking)
        return dict(zip(names, handles))

    # --- lectures (auto-streaming pour des lectures rapides repetees) ---
    def _stream(self, key, fn):
        if key not in self._streamed:
            fn(sim.simx_opmode_streaming)
            self._streamed.add(key)
            time.sleep(0.05)
        return fn(sim.simx_opmode_buffer)

    def position(self, handle, relative=-1):
        r, p = self._stream(
            ("pos", handle, relative),
            lambda mode: sim.simxGetObjectPosition(self.cid, handle, relative, mode))
        return p

    def orientation(self, handle, relative=-1):
        r, o = self._stream(
            ("ori", handle, relative),
            lambda mode: sim.simxGetObjectOrientation(self.cid, handle, relative, mode))
        return o

    def vision_intensity(self, handle):
        """Intensite moyenne d'un vision sensor (0=noir, 1=blanc). None si pas de donnee."""
        res = self._stream(
            ("vis", handle),
            lambda mode: sim.simxReadVisionSensor(self.cid, handle, mode))
        # res = (returnCode, detectionState, auxPackets)
        aux = res[2] if len(res) > 2 else None
        if aux and aux[0] and len(aux[0]) > 10:
            return aux[0][10]
        return None


if __name__ == "__main__":
    cop = Coppelia().connect()
    print("Connecte. Objets de la scene :")
    objs = cop.list_objects()
    for n in list(objs)[:20]:
        print(f"  {objs[n]:4d}  {n}")
    cop.close()
