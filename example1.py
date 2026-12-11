import threading
from queue import Queue
from typing import Protocol

import httpx2 as httpx
from bluesky.plans import scan
from bluesky.plan_stubs import subscribe
from ophyd.sim import det, motor
from tiled.client import from_uri
from tiled.client.base import BaseClient
from bluesky_tiled_plugins import TiledWriter


class AnalysisServiceProtocol(Protocol):
    def result(self) -> float:
        pass

    def __call__(self, name, doc) -> None:
        pass


class SimAnalysisService:
    "Regurgitate a predefined result."
    def __init__(self, center: float):
        self._center = center

    def __call__(self, name, doc) -> None:
        # Drop this on the floor; this is a crude simulation.
        pass

    def result(self, timeout: float) -> float:
        return self._center


class AnalysisService:
    "Submit request to center-finder and retrieve result from Tiled."
    def __init__(
        self, analysis_client: httpx.Client, tiled_client: BaseClient, x: str, y: str
    ):
        self._analysis_client = analysis_client
        self._tiled_client = tiled_client
        self._x, self._y = x, y
        self._queue = Queue()

    def __call__(self, name, doc) -> None:
        print(name)
        if name != "start":
            return
        uid = doc["uid"]
        thread = threading.Thread(
            target=self._submit,
            args=(uid, self._x, self._y),
            name="analysis_service_request",
        )
        thread.start()

    def _submit(self, uid, x, y):
        params = {"x": x, "y": y}
        response = self._analysis_client.post(f"/{uid}", params=params).raise_for_status()
        print('Analysis request sent')
        data = response.json()
        result_uid = data["result_uid"]
        self._queue.put(result_uid)

    def result(self, timeout: float) -> float:
        result_uid = self._queue.get(timeout=timeout)
        center = self._tiled_client["processed", result_uid].read()
        return center


def plan(a: AnalysisServiceProtocol):
    "Scan and find the center."
    yield from subscribe("start", a)
    yield from scan([det], motor, -3, 3, 10)
    result = a.result(10)
    print(f"Do something with the center {result}")


def main():
    "Demo plan with simulated and real center-finding."
    from bluesky import RunEngine

    TILED = "http://localhost:8000"
    ANALYSIS_SERVICE = "http://localhost:8001"

    RE = RunEngine()
    client = from_uri(TILED, api_key="secret")
    tw = TiledWriter(client["raw"])
    RE.subscribe(tw)

    print("Simulated:")
    list(plan(SimAnalysisService(0)))

    print("Real:")
    a = AnalysisService(
        httpx.Client(base_url=ANALYSIS_SERVICE),
        client,
        x="motor",
        y="det",
    )
    RE(plan(a))


if __name__ == "__main__":
    main()
