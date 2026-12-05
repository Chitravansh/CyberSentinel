from abc import ABC, abstractmethod


class IHypertubeLogging(ABC):

    @abstractmethod
    def is_requested(self):
        pass

    @abstractmethod
    def on_log(self, level, message, properties, exception):
        pass
