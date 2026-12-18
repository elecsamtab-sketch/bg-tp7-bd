
# app.py - TP7 PRAVAN : Mini-App CRUD-Persons avec Flask + MySQL (Exo 16)
# Les données sont stockées dans MySQL : base "db_persons", table "person".
# Rappel des slides : les numéros "slide N" renvoient au cours Flask (chapitre 6) ;
# les mentions "Exo N" renvoient aux exercices du TP7.


# Importation du module Flask (slide 98)
# render_template : retourne un document HTML du dossier "templates" (slide 113)
# request : donne accès aux champs d'un formulaire (slide 132)
# redirect : redirige vers une autre route (Exo 12, 13, 14)
from flask import Flask, render_template, request, redirect

# Connecteur Flask-MySQL (Exo 12, Step_1)
from flaskext.mysql import MySQL

# PyMySQL : installé avec Flask-MySQL ; utilisé ici pour créer la base au 1er lancement
# et pour intercepter les erreurs de connexion
import pymysql

# Module json de Python (liste de dictionnaires -> JSON : slide 33)
import json

# Instanciation de l'application Flask (slide 99 ; Exo 12)
app = Flask(__name__)


# Paramètres du serveur SGBD imposés par le TP (variables : slide 24)

DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = "nesrine"
DB_NAME = "db_persons"      # base créée à l'Exo 4 ; la table s'appelle "person" (Exo 6)

# Exo 12, Step_2 : création de l'objet connecteur MySQL
mysql = MySQL()

# Exo 12, Step_4 : configuration de la connexion
# app.config est un dictionnaire (slide 31) : on remplit ses clés
app.config["MYSQL_DATABASE_HOST"] = DB_HOST
app.config["MYSQL_DATABASE_PORT"] = DB_PORT
app.config["MYSQL_DATABASE_USER"] = DB_USER
app.config["MYSQL_DATABASE_PASSWORD"] = DB_PASSWORD
app.config["MYSQL_DATABASE_DB"] = DB_NAME

# Exo 12, Step_3 : association du connecteur à l'application
mysql.init_app(app)



# Initialisation de la base (facultatif) : reproduit les Exo 4 et 6 si le DBA ne l'a pas fait.
# Sans effet si la base et la table existent déjà.

def init_db():
    # Connexion SANS préciser la base (elle n'existe peut-être pas encore)
    conn = pymysql.connect(host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD)
    cursor = conn.cursor()
    # Exo 4 : création de la base
    cursor.execute("CREATE DATABASE IF NOT EXISTS " + DB_NAME)
    cursor.execute("USE " + DB_NAME)
    # Exo 6 : création de la table person
    cursor.execute("CREATE TABLE IF NOT EXISTS person (id INT PRIMARY KEY, "
                   "nom VARCHAR(20), prenom VARCHAR(20), points FLOAT)")
    conn.commit()
    cursor.close()
    conn.close()



# Fonctions utilitaires (fonctions : slide 41)


# Convertit un nombre décimal en entier s'il n'a pas de partie décimale (18.0 -> 18)
# car la colonne points est de type FLOAT (Exo 6)
def format_points(valeur):
    # Condition if (slides 35 et 36) et opérateur de comparaison (slide 34)
    if valeur is not None and float(valeur) == int(valeur):
        return int(valeur)
    return valeur


# Exo 15 : lit toutes les personnes dans la base et retourne une LISTE DE DICTIONNAIRES
# (liste de dictionnaires : slide 32)
def get_persons():
    conn = mysql.connect()          # Exo 13 : connexion à la base de données
    cursor = conn.cursor()          # Exo 12 : création d'un curseur
    # Exo 8 : requête SELECT, triée par id
    cursor.execute("SELECT id, nom, prenom, points FROM person ORDER BY id")
    lignes_sql = cursor.fetchall()  # fetchall : tuple de tuples (Exo 12)
    cursor.close()
    conn.close()

    persons = []
    # Boucle for sur les lignes retournées (slide 38)
    for ligne in lignes_sql:
        # Chaque ligne SQL (tuple) devient un dictionnaire (slide 31)
        persons.append({"id": ligne[0],
                        "nom": ligne[1],
                        "prenom": ligne[2],
                        "points": format_points(ligne[3])})
    return persons


# Calcule le résumé : nombre de lignes et total des points (variables : slide 24)
def get_summary(persons):
    lignes = len(persons)
    total_points = 0
    for person in persons:
        total_points += person["points"]      # opérateur += (slide 34)
    return lignes, total_points


# Vérifie si un id existe dans la table (retourne True ou False)
def id_exists(id_person):
    conn = mysql.connect()
    cursor = conn.cursor()
    # %s : paramètre de requête, protège contre l'injection SQL
    cursor.execute("SELECT COUNT(*) FROM person WHERE id = %s", (id_person,))
    existe = cursor.fetchall()[0][0] > 0
    cursor.close()
    conn.close()
    return existe



# Route "/" : page d'accueil - affiche les personnes (Exo 15)
# @app.route associe une route à une fonction (slides 102 à 108)
@app.route("/")
def index():
    persons = get_persons()
    lignes, total_points = get_summary(persons)
    # On passe les données au template Jinja (slides 126 et 133)
    return render_template("index.html", persons=persons, lignes=lignes, total_points=total_points)


# Route "/formAdd" : affiche le formulaire d'ajout (Exo 12)

@app.route("/formAdd")
def formAdd():
    return render_template("formAdd.html", erreur="")


# Route "/addPerson" : insertion (Exo 12) - envoi avec POST (slides 130 à 135)

@app.route("/addPerson", methods=["POST"])
def doAddPerson():
    # Récupération des données du formulaire avec request.form (slide 132)
    nom = request.form["valNom"].strip()
    prenom = request.form["valPrenom"].strip()
    points_texte = request.form["valPoints"].strip()

    # Saisie contrôlée (conditions et opérateurs logiques : slides 34 à 36)
    if nom == "" or prenom == "" or not points_texte.lstrip("-").isdigit():
        return render_template("formAdd.html", erreur="Formulaire incomplet ou points invalides !")

    # Le texte reçu est converti en entier (slide 132)
    points = int(points_texte)

    # Se connecter à la base de données
    conn = mysql.connect()
    # On crée un curseur
    cursor = conn.cursor()

    # Récupérer le max ID : max(id) donne la plus grande valeur de la colonne id (Exo 12)
    cursor.execute("SELECT MAX(id) FROM person")
    # fetchall() retourne un tuple de tuples ; le premier élément est [0][0] (Exo 12)
    max_ID = cursor.fetchall()[0][0]
    # Si la table est vide, MAX(id) vaut None : on repart de 0
    if max_ID is None:
        max_ID = 0
    # Le prochain id vaut le dernier id + 1 (Exo 12)
    new_ID = max_ID + 1

    # On exécute la requête SQL d'insertion (Exo 10)
    cursor.execute("INSERT INTO person (id, nom, prenom, points) VALUES (%s, %s, %s, %s)",
                   (new_ID, nom, prenom, points))
    # On confirme notre requête (Exo 12)
    conn.commit()
    cursor.close()
    conn.close()

    # Au lieu de retourner un template, on demande d'aller à la route "/" (Exo 12)
    return redirect("/")


# ---------------------------------------------------------------
# Route "/formUpdate" : affiche le formulaire de mise à jour (Exo 13)
# ---------------------------------------------------------------
@app.route("/formUpdate")
def formUpdate():
    return render_template("formUpdate.html", erreur="")


# ---------------------------------------------------------------
# Route "/updatePerson" : mise à jour (Exo 13) - POST
# ---------------------------------------------------------------
@app.route("/updatePerson", methods=["POST"])
def doUpdatePerson():
    # Récupération des champs du formulaire (slide 132)
    id_texte = request.form["valId"].strip()
    nom = request.form["valNom"].strip()
    prenom = request.form["valPrenom"].strip()
    points_texte = request.form["valPoints"].strip()

    # Contrôles de saisie (slides 34 à 36)
    if id_texte == "" or nom == "" or prenom == "" or not points_texte.lstrip("-").isdigit():
        return render_template("formUpdate.html", erreur="Formulaire incomplet ou points invalides !")
    if not id_texte.isdigit():
        return render_template("formUpdate.html", erreur="L'ID doit être un nombre entier !")

    id_person = int(id_texte)
    points = int(points_texte)

    # L'id doit exister dans la table
    if not id_exists(id_person):
        return render_template("formUpdate.html", erreur="Aucune personne n'a l'ID " + str(id_person) + " !")

    conn = mysql.connect()
    cursor = conn.cursor()
    # Exo 10 : requête UPDATE ... WHERE id = ...
    cursor.execute("UPDATE person SET nom = %s, prenom = %s, points = %s WHERE id = %s",
                   (nom, prenom, points, id_person))
    conn.commit()
    cursor.close()
    conn.close()

    # Retour à la page d'accueil (le TP6 revenait à l'index ; l'Exo 13 revenait au formulaire)
    return redirect("/")


# ---------------------------------------------------------------
# Route "/formDelete" : affiche le formulaire de suppression (Exo 14)
# ---------------------------------------------------------------
@app.route("/formDelete")
def formDelete():
    return render_template("formDelete.html", erreur="")


# ---------------------------------------------------------------
# Route "/deletePerson" : suppression (Exo 14) - POST
# ---------------------------------------------------------------
@app.route("/deletePerson", methods=["POST"])
def deletePerson():
    # Récupération du champ valId (slide 132)
    id_texte = request.form["valId"].strip()

    # Contrôles de saisie (slides 34 à 36)
    if not id_texte.isdigit():
        return render_template("formDelete.html", erreur="L'ID doit être un nombre entier !")
    id_person = int(id_texte)
    if not id_exists(id_person):
        return render_template("formDelete.html", erreur="Aucune personne n'a l'ID " + str(id_person) + " !")

    conn = mysql.connect()
    cursor = conn.cursor()
    # Exo 10 : requête DELETE ... WHERE id = ...
    cursor.execute("DELETE FROM person WHERE id = %s", (id_person,))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect("/")


# ---------------------------------------------------------------
# Route "/dataJson" : affiche en JSON les 3 variables persons, lignes et points
# ---------------------------------------------------------------
@app.route("/dataJson")
def dataJson():
    persons = get_persons()
    lignes, total_points = get_summary(persons)

    # Dictionnaire regroupant les 3 variables (slide 31)
    contenu = {"data": persons, "lignes": lignes, "points": total_points}

    # Transformation en JSON (slide 33)
    texte_json = json.dumps(contenu, indent=2, ensure_ascii=False)
    return render_template("dataJson.html", texte_json=texte_json)



# Gestion d'erreur : serveur MySQL arrêté, mauvais mot de passe, base absente...

@app.errorhandler(pymysql.err.OperationalError)
def db_error(erreur):
    message = ("Connexion à MySQL impossible. Vérifiez que le service MySQL est démarré (Exo 2) "
               "et que les paramètres sont corrects (localhost:3306, root). Détail : " + str(erreur))
    return render_template("dbError.html", message=message), 500



# Lancement du serveur de développement (slide 101)

if __name__ == "__main__":
    # Création de la base et de la table si besoin (Exo 4 et 6)
    init_db()
    app.run(debug=True)
