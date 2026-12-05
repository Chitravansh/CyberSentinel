class RequestContextScope:
    """Puts back the headers RequestContext.current() had before a call."""

    def __init__(self, restore_action):
        self._restore_action = restore_action
        self._restored = False

    def restore(self):
        if self._restored:
            return
        self._restored = True
        self._restore_action()
