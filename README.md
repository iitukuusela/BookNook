# BOOKNook
Sovelluksen keskeiset toiminnot:
- Käyttäjätunnuksen luominen, kirjautuminen ja uloskirjautuminen.
- Omien kirja-ilmoitusten lisääminen, muokkaaminen ja poistaminen.
- Kirjojen selaaminen ja etsiminen.
- Kirjojen luokittelu genren, kielen ja kunnon perusteella.
- Käyttäjäprofiilit, jotka sisältävät tilastoja ja käyttäjän omat kirja-ilmoitukset.
- Osto- ja vaihtotarjousten tekeminen ja hallinta.
- Tarjousten hyväksyminen ja hylkääminen.

# Käynnistyohjeet
git clone https://github.com/iitukuusela/BookNook.git
cd BookNook
- Luo ja aktivoi virtuaaliympäristö:
python3 -m venv venv
source venv/bin/activate
- Asenna tarvittavat riippuvuudet:
pip install -r requirements.txt
- Luo tietokanta SQL-tiedoston perusteella:
python init_db.py
- Lisää tietokantaan kuntoluokitukset:
python populate_db.py
- Käynnistä sovellus:
python app.py
- Avaa sovellus selaimessa:
http://127.0.0.1:5001

