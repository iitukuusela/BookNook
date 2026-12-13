# BOOKNook

BOOKNook on Flaskilla ja SQLite-tietokannalla toteutettu kirjojen verkkomarkkinapaikka. Sovelluksessa käyttäjät voivat lisätä kirjoja myyntiin, selata muiden käyttäjien kirjoja sekä tehdä osto- ja vaihtotarjouksia.

## Ominaisuudet

- Käyttäjätilin luominen ja kirjautuminen
- Salasanojen turvallinen tallentaminen tiivisteinä
- Kirjojen lisääminen, muokkaaminen ja poistaminen
- Kirjojen selaaminen ja hakeminen nimen tai kirjailijan perusteella
- Kirjojen luokittelu genren, kielen, formaatin ja kunnon mukaan
- Ostotarjousten tekeminen ja käsitteleminen
- Kirjojen vaihtotarjousten tekeminen ja käsitteleminen
- Saapuvien ja lähetettyjen tarjousten tarkastelu
- Käyttäjäprofiilit ja käyttäjien kirjat
- Profiilisivujen tilastot kirjojen määrästä
- CSRF-suojaus lomakkeiden POST-pyynnöille

## Käytetyt teknologiat

- Python
- Flask
- SQLite
- HTML
- SQL
- CSS

## Asennus ja käynnistäminen

1. Kloonaa projektin GitHub-repositorio:

   ```bash
   git clone https://github.com/iitukuusela/BookNook.git
   ```

2. Siirry projektikansioon:

   ```bash
   cd BookNook
   ```

3. Luo virtuaaliympäristö:

   ```bash
   python3 -m venv venv
   ```

4. Aktivoi virtuaaliympäristö:

   macOS ja Linux:

   ```bash
   source venv/bin/activate
   ```

5. Asenna riippuvuudet:

   ```bash
   pip install -r requirements.txt
   ```

6. Luo tietokanta:

   ```bash
   python init_db.py
   ```

7. Lisää tietokannan valmiit luokitteluvaihtoehdot:

   ```bash
   python populate_db.py tai sqlite3 database.db < schema.sql
   ```

8. Käynnistä sovellus:

   ```bash
   python app.py
   ```

9. Avaa sovellus selaimessa:

   http://127.0.0.1:5001

## Tietokanta

Tietokanta käyttää SQLitea. Tietokannan rakenne määritellään `schema.sql`-tiedostossa, ja `init_db.py` luo tietokannan sen perusteella.

`populate_db.py` lisää tietokantaan valmiita vaihtoehtoja, kuten genrejä, kieliä, formaatteja ja kuntoluokituksia.

Tietokantatiedosto `database.db` luodaan paikallisesti eikä sitä tarvitse lisätä GitHub-repositorioon.

## Projektin rakenne

- app.py – Flask-reitit ja sovelluksen toiminnallisuus
- db.py – tietokantakyselyt ja tietokantatoiminnot
- schema.sql – tietokannan taulujen rakenteet
- init_db.py – tietokannan alustaminen
- populate_db.py – valmiiden luokitteluvaihtoehtojen lisääminen
- templates/ – sovelluksen HTML-sivut
- static/ – sovelluksen CSS-tyylit
- requirements.txt – sovelluksen Python-riippuvuudet

## Käyttö

Sovelluksessa käyttäjä voi rekisteröityä ja kirjautua sisään. Kirjautunut käyttäjä voi lisätä kirjoja myyntiin, muokata omia kirjojaan ja tarkastella profiilisivuja.

Muut käyttäjät voivat etsiä kirjoja ja tehdä niistä ostotarjouksia tai vaihtotarjouksia. Kirjan omistaja voi hyväksyä tai hylätä saamansa tarjoukset.Käyttäjäprofiileissa näkyvät käyttäjän kirjat ja niihin liittyviä tilastoja.

## Pylint raportti
(venv) iitukuusela@Iitu-MacBook-Air BOOKNook % python -m pylint db.py
************* Module db
db.py:211:0: R0913: Too many arguments (6/5) (too-many-arguments)
db.py:211:0: R0917: Too many positional arguments (6/5) (too-many-positional-arguments)
db.py:225:0: R0913: Too many arguments (9/5) (too-many-arguments)
db.py:225:0: R0917: Too many positional arguments (9/5) (too-many-positional-arguments)
db.py:352:0: R0913: Too many arguments (7/5) (too-many-arguments)
db.py:352:0: R0917: Too many positional arguments (7/5) (too-many-positional-arguments)
db.py:394:0: R0913: Too many arguments (10/5) (too-many-arguments)
db.py:394:0: R0917: Too many positional arguments (10/5) (too-many-positional-arguments)

-----------------------------------------------------------------------------------------------------
Your code has been rated at 9.47/10 (previous run: 7.94/10, +1.53) -- below fail-under threshold (10)
