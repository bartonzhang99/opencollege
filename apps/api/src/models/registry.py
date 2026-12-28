import importlib
import importlib.util
import pkgutil

import src.modules


def load_models() -> None:
    """Import every ORM model, so that `Base.metadata` holds every table."""
    importlib.import_module("src.models.orm")
    for module in pkgutil.iter_modules(src.modules.__path__):
        name = f"src.modules.{module.name}.models"
        if module.ispkg and importlib.util.find_spec(name) is not None:
            importlib.import_module(name)
