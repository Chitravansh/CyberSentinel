import os
import platform
import sys


class RuntimeLogger(object):

    not_logged_yet = True

    @staticmethod
    def get_runtime_info():
        try:
            return (
                "Python Managed Runtime Info:\n"
                "Python Version: {0}\n"
                "Python executable path: {1}\n"
                "Python Path: {2}\n"
                "Python Implementation: {3}\n"
                "OS Version: {4} {5}\n"
                "Process Architecture: {6}\n"
                "Current Working Directory: {7}\n"
            ).format(
                platform.python_version(),
                sys.executable,
                sys.path,
                platform.python_implementation(),
                platform.system(),
                platform.version(),
                platform.machine(),
                os.getcwd(),
            )
        except Exception:
            return "Python Managed Runtime Info: Error while fetching runtime info"

    @staticmethod
    def print_runtime_info():
        if RuntimeLogger.not_logged_yet:
            print(RuntimeLogger.get_runtime_info())
            RuntimeLogger.not_logged_yet = False
