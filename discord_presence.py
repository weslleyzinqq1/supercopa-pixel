import threading
import queue
import time

APPLICATION_ID = "1578180953866506280"


class DiscordPresence:
    """Discord Rich Presence local. Não usa token de bot nem chave pública."""

    def __init__(self, application_id=APPLICATION_ID):
        self.application_id = str(application_id)
        self.pending = queue.Queue(maxsize=1)
        self.stop_event = threading.Event()
        self.rpc = None
        self.thread = threading.Thread(target=self._run, daemon=True, name="DiscordRichPresence")

    def start(self):
        if not self.thread.is_alive():
            self.thread.start()

    def set_activity(self, details, state):
        item = (str(details)[:128], str(state)[:128])
        try:
            while True:
                self.pending.get_nowait()
        except queue.Empty:
            pass
        try:
            self.pending.put_nowait(item)
        except queue.Full:
            pass

    def _run(self):
        try:
            from pypresence import Presence
        except Exception as exc:
            print("Discord Rich Presence: instale pypresence:", exc)
            return

        current = None
        while not self.stop_event.is_set():
            try:
                if self.rpc is None:
                    self.rpc = Presence(self.application_id)
                    self.rpc.connect()
                    print("Discord Rich Presence conectado.")
                    if current:
                        self.rpc.update(details=current[0], state=current[1])
                try:
                    item = self.pending.get(timeout=10)
                except queue.Empty:
                    continue
                if item != current:
                    self.rpc.update(details=item[0], state=item[1])
                    current = item
            except Exception as exc:
                print("Discord Rich Presence reconectando:", exc)
                try:
                    if self.rpc:
                        self.rpc.close()
                except Exception:
                    pass
                self.rpc = None
                self.stop_event.wait(5)

        try:
            if self.rpc:
                self.rpc.clear()
                self.rpc.close()
        except Exception:
            pass

    def close(self):
        self.stop_event.set()
