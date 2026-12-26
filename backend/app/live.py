
import asyncio
import json
from collections import defaultdict

from fastapi import WebSocket


class LiveHub:
    def __init__(self):
        self.clients = defaultdict(set)

        # Connections currently receiving historical replay.
        # New live events are buffered until replay finishes.
        self.replaying = {}

        # Prevent concurrent writes to the same WebSocket.
        self.send_locks = {}

        self.lock = asyncio.Lock()

    async def connect(self, match_id: str, ws: WebSocket):
        """
        Normal connection.

        Retained for compatibility with existing callers.
        """
        await ws.accept()

        async with self.lock:
            self.clients[match_id].add(ws)
            self.send_locks[ws] = asyncio.Lock()

    async def connect_for_replay(
        self,
        match_id: str,
        ws: WebSocket,
    ):
        """
        Register a connection in replay mode.

        Live events are buffered until finish_replay() completes.
        """
        await ws.accept()

        async with self.lock:
            self.clients[match_id].add(ws)
            self.replaying[ws] = []
            self.send_locks[ws] = asyncio.Lock()

    async def disconnect(self, match_id: str, ws: WebSocket):
        async with self.lock:
            self.clients[match_id].discard(ws)

            if not self.clients[match_id]:
                self.clients.pop(match_id, None)

            self.replaying.pop(ws, None)
            self.send_locks.pop(ws, None)

    async def finish_replay(
        self,
        match_id: str,
        ws: WebSocket,
        historical_events: list,
    ):
        """
        Send historical deliveries first, then buffered live events.

        The connection remains in replay mode while history is sent.
        Events arriving during replay are queued.

        Overlapping historical/live ball events are deduplicated by seq.
        """
        async with self.lock:
            send_lock = self.send_locks.get(ws)

            if send_lock is None:
                return

        last_seq = 0

        async with send_lock:
            try:
                # Send the database replay in ascending sequence order.
                for event in historical_events:
                    await ws.send_json(event)

                    if event.get("type") == "ball":
                        last_seq = max(
                            last_seq,
                            int(event.get("seq", 0)),
                        )

                # Drain events accumulated while replay was running.
                while True:
                    async with self.lock:
                        if ws not in self.clients.get(match_id, set()):
                            return

                        pending = self.replaying.get(ws)

                        if pending is None:
                            return

                        if not pending:
                            # Switching to live mode while holding the
                            # same lock used by broadcast() prevents a
                            # gap between the final drain and live mode.
                            self.replaying.pop(ws, None)
                            return

                        events = list(pending)
                        pending.clear()

                    # Preserve arrival order for non-ball events.
                    for event in events:
                        if event.get("type") == "ball":
                            seq = int(event.get("seq", 0))

                            # Skip any ball already included in history
                            # or in an earlier buffered batch.
                            if seq <= last_seq:
                                continue

                            await ws.send_json(event)
                            last_seq = seq
                        else:
                            await ws.send_json(event)

            except Exception:
                await self.disconnect(match_id, ws)

    async def broadcast(self, match_id: str, payload: dict):
        """
        Broadcast an event to every connected client.

        Replay-mode connections buffer the event instead of receiving
        it immediately.
        """
        async with self.lock:
            clients = list(self.clients.get(match_id, set()))

            active_clients = []

            for ws in clients:
                pending = self.replaying.get(ws)

                if pending is not None:
                    pending.append(dict(payload))
                else:
                    send_lock = self.send_locks.get(ws)

                    if send_lock is not None:
                        active_clients.append((ws, send_lock))

        dead = []

        for ws, send_lock in active_clients:
            try:
                async with send_lock:
                    await ws.send_json(payload)
            except Exception:
                dead.append(ws)

        for ws in dead:
            await self.disconnect(match_id, ws)

    async def broadcast_ball(self, match_id: str, ball: dict):
        """
        Broadcast a ball using the existing frontend event format.
        """
        await self.broadcast(
            match_id,
            {
                "type": "ball",
                **ball,
            },
        )

    async def broadcast_commentary(
        self,
        match_id: str,
        seq: int,
        commentary: str,
    ):
        """
        Broadcast commentary independently from the ball event.
        """
        await self.broadcast(
            match_id,
            {
                "type": "commentary",
                "seq": seq,
                "commentary": commentary,
            },
        )


hub = LiveHub()
