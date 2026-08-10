"""Import helpers for Rainbow HAT's system dependencies."""
import importlib
from sys import version_info


def require(module_name, python2_package, python3_package):
    """Import a required system module, or raise a helpful ImportError.

    :param module_name: Name of the module to import
    :param python2_package: Debian package providing the module on Python 2
    :param python3_package: Debian package providing the module on Python 3

    """
    try:
        return importlib.import_module(module_name)
    except ImportError:
        package = python2_package if version_info[0] < 3 else python3_package
        raise ImportError("This library requires {}\nInstall with: sudo apt-get install {}".format(
            module_name, package))
