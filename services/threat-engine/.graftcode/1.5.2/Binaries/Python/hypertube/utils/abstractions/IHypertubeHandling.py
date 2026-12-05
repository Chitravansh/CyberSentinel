from abc import abstractmethod

from hypertube.utils.abstractions.IHypertubePipeline import IHypertubePipeline


class IHypertubeHandling(IHypertubePipeline):

    @abstractmethod
    def on_process(self, context, command):
        pass

    @abstractmethod
    def on_processed(self, context, response):
        pass

    @abstractmethod
    def on_handling_error(self, context, exception):
        pass
