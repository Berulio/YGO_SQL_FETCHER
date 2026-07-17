# pokemon database building using python 3

import sqlite3 as sql
import json
import sys
from pathlib import Path
import definitions as df

def db_init() -> sql.Connection: # it returns the db connected.
    """
        Connects to database and creates database if it doesn't exist yet.
        Returns the database object.
    """
    # Creates the ./data directory if it doesn't exist, else does nothing.
    df.DATA_DIR.mkdir(parents=False, exist_ok=True)

    db = sql.connect(df.DATA_DIR/df.DB_NAME)

    # On crée une table de correspondance INTEGER <---> TEXT pour les attributs des cartes monstres
    cursor = db.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS table_attributs (
            id_attribut INTEGER PRIMARY KEY AUTOINCREMENT,
            nom_attribut TEXT UNIQUE
        )'''
    )

    # On fait "un genre d'enum", on fixe les valeurs de la table de correspondance
    cursor.execute('''
        INSERT OR IGNORE INTO table_attributs (id_attribut, nom_attribut) VALUES
        (1, 'FIRE'),
        (2, 'WATER'),
        (3, 'WIND'),
        (4, 'EARTH'),
        (5, 'LIGHT'),
        (6, 'DARK'),
        (7, 'DIVINE')
    ''')

    # on fait de même avec la limitation d'exemplaires de cartes dans un deck quand on joue en match TCG officiel
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS table_limitation (
            id_limit INTEGER PRIMARY KEY AUTOINCREMENT, -- also serves as max card allowed
            nom_limit TEXT UNIQUE
        )'''
    )

    cursor.execute('''
        INSERT OR IGNORE INTO table_limitation (id_limit, nom_limit) VALUES
        (0, 'Forbidden'),
        (1, 'Limited'),
        (2, 'Semi-Limited'),
        (3, 'Ok')
    ''')
    
    return pattern_table_maker(db, "ygo_table")

def pattern_table_maker(_db: sql.Connection, _tableName: str) -> sql.Connection:
    """
        Creates table if it doesn't exist yet, and name it depending of the string passed in argument.
        La quantité des cartes ne sera pas gérée ici.
        Ici il s'agit d'un tableau de référence, sans variables utilisateur comme la quantité possédée.
    """
    
    cursor = _db.cursor()
    cursor.execute(f'''
        CREATE TABLE IF NOT EXISTS {_tableName}
        (
            nom_fr TEXT,
            nom_en TEXT NOT NULL,
            type TEXT NOT NULL, -- magie? piege? monstre normal? pendule? lien? effet? etc.
            stype TEXT NOT NULL, -- it's the humanReadableCardType
            description TEXT NOT NULL,
            race TEXT,
            atk INTEGER, -- monstres
            def INTEGER, -- monstres
            niv INTEGER, -- monstres
            attribut INTEGER, -- Feu = 1, Eau = 2, Vent = 3, Terre = 4, Lumiere = 5, Tenebres = 6, Divin = 7. Aussi pour les cartes monstres
            langue INTEGER DEFAULT 0, -- 0 = anglais, 1 = français, si une carte existe en français, elle existe aussi en anglais
            limite INTEGER DEFAULT 3,
            uid INTEGER PRIMARY KEY -- 8-number unique id for a card
        )'''
    )
    return _db

def main():

    print("Connexion à la base de données...")
    db = db_init() # on crée les tables de correspondances auxiliaires et la table principale
    db = pattern_table_maker(db, "table_en") # Création d'une table temporaire en anglais pour merge avec la table française
    db = pattern_table_maker(db, "table_fr") # Table française temporaire, moins complète que la table anglaise
    cursor = db.cursor()

    # on ouvre le json avec les données des cartes anglaises
    with open(df.RAW_DB_EN, 'r', encoding='utf-8') as fichier:
        data_en = json.load(fichier)['data']

    # On prépare les données pour le SQL (on extrait juste les colonnes qu'on veut)
    liste_en = [(c["name"], c["frameType"], c["humanReadableCardType"], c["desc"], c.get("race"), c.get("atk"), c.get("def"), c.get("level"), c.get("attribute"), c.get("banlist_info", {}).get("ban_tcg", "Ok"), c["id"]) for c in data_en]
    # On remplit la table SQL avec la liste qu'on a faite
    cursor.executemany("INSERT INTO table_en(nom_en, type, stype, description, race, atk, def, niv, attribut, limite, uid, langue) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)", liste_en)

    # on refait tout ce process pour la trad française qui est moins complète (donc moins de cartes)
    with open(df.RAW_DB_FR, 'r', encoding='utf-8') as fichier:
        data_fr = json.load(fichier)['data']

    liste_fr = [(c["name"], c["frameType"], c["humanReadableCardType"], c["desc"], c.get("race"), c.get("atk"), c.get("def"), c.get("level"), c.get("attribute"), c.get("banlist_info", {}).get("ban_tcg", "Ok"), c["id"], c["name_en"]) for c in data_fr]
    cursor.executemany("INSERT INTO table_fr(nom_fr, type, stype, description, race, atk, def, niv, attribut, limite, uid, nom_en, langue) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)", liste_fr)

    # Merge des deux tables anglaise et française, avec compensation par la table anglaise pour les cartes
    # encore non traduites en français.
    cursor.execute('''
        INSERT INTO ygo_table
        SELECT
            fr.nom_fr AS nom_fr,
            en.nom_en AS nom_en,      
            en.type AS type,
            en.stype AS stype, 
            COALESCE(fr.description, en.description) AS description,
            COALESCE(fr.race, en.race) AS race,
            en.atk AS atk,
            en.def AS def,
            en.niv AS niv,
            attr.id_attribut AS attribut,
            COALESCE(fr.langue, en.langue) AS langue,
            lim.id_limit AS limite,
            en.uid AS uid
        FROM table_en AS en
        LEFT JOIN table_fr AS fr ON en.uid = fr.uid
        LEFT JOIN table_attributs AS attr ON en.attribut = attr.nom_attribut -- permet d'avoir les attr sous format numérique
        LEFT JOIN table_limitation AS lim ON en.limite = lim.nom_limit; -- permet d'avoir les limites sous format numérique
    ''')

    # cleaning temp tables
    cursor.execute("DROP TABLE table_en")
    cursor.execute("DROP TABLE table_fr")

    db.commit()
    db.close()
    print("Base de données finale générée avec succès ! 🎉")

    return 0

if __name__ == "__main__":
    sys.exit(main())



