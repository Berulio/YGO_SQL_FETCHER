from typing import NamedTuple
from pathlib import Path

# CONSTANTS
DATA_DIR = Path("data")
DB_NAME = "ygo.db"
RAW_DB_EN = "cardinfo.json"
RAW_DB_FR = "cardinfo_fr.json"
# RAW_DB_EN = "cardinfo_copy.json" # for testing purpose
# RAW_DB_FR = "cardinfo_fr_copy.json" # for testing purpose


# Definitions
class card_name(NamedTuple):
    """
        A named tuple to store a card's english and french names.
    """
    nom_en: str = ""
    nom_fr: str = nom_en # s'il n'y a pas de nom français

class card_common_attr(NamedTuple):
    """
        A named tuple to store a card's common attributes.
    """
    type: str = ""
    stype: str = ""
    description: str = ""
    uid: int = -999

class monster_attr(NamedTuple):
    """
        A named tuple to store a monster's card attributes
    """
    race: str = ""
    atk: int = -999
    dfs: int = -999
    niv: int = -999
    attribut: int = -999

# this class might be used on a further update.
class PokemonData(NamedTuple):
    """
        A named tuple to store a card's full data
    """
    name: card_name
    common: card_common_attr
    monster: monster_attr

