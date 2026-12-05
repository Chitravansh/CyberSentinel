from abc import abstractmethod

from hypertube.utils.abstractions.IHypertubePipeline import IHypertubePipeline


class IHypertubeInvocation(IHypertubePipeline):

    @abstractmethod
    def on_execute(self, context, command, connection_data):
        pass

    @abstractmethod
    def on_response(self, context, response):
        pass

    @abstractmethod
    def on_invocation_error(self, context, exception):
        pass
