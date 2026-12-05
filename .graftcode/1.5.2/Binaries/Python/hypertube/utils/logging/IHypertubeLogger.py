from abc import ABC, abstractmethod


class IHypertubeLogger(ABC):

    @abstractmethod
    def log(self, level, message_template=None, *args):
        pass

    @abstractmethod
    def log_exception(self, exception, message_template=None, *args):
        pass

    def is_enabled(self, level):
        return True
