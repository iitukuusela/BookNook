# BOOKNook

## Sovelluksen kuvaus

BOOKNook on käytettyjen kirjojen osto-, myynti- ja vaihtopalvelu. Sovelluksen avulla käyttäjä voi lisätä omia kirjojaan myyntiin, selata muiden käyttäjien ilmoituksia tai tehdä kirjoista osto- ja vaihtotarjouksia.

## Toteutetut ominaisuudet

- Käyttäjätilin luominen, sisäänkirjautuminen ja uloskirjautuminen.
- Myynnissä olevien kirjojen selaaminen.
- Kirjojen hakeminen nimen tai kirjailijan perusteella.
- Omien kirjojen lisääminen, muokkaaminen ja poistaminen.
- Omien kirjojen tarkastelu.
- Muiden käyttäjien tekemien tarjousten tarkastelu.
- Osto- ja vaihtotarjousten tekeminen muiden käyttäjien kirjoista.
- Saapuvien tarjousten hyväksyminen ja hylkääminen.
- Hyväksytyn ostotarjouksen yhteydessä kirjan merkitseminen myydyksi ja muiden      odottavien tarjousten hylkääminen.
- Hyväksytyn vaihtotarjouksen yhteydessä kirjojen omistajien vaihtaminen.
- Tarjousten tilojen näyttäminen suomeksi.

## Sovelluksen asentaminen ja käynnistäminen

1. Kloonaa GitHub-repositorio:

   git clone https://github.com/iitukuusela/BookNook.git
   cd BookNook
  
2. Luo virtuaaliympäristö:

   python3 -m venv venv

3. Aktivoi virtuaaliympäristö:

   source venv/bin/activate

4. Asenna tarvittavat riippuvuudet:

   pip install -r requirements.txt


5. Alusta tietokanta:

   python init_db.py

6. Lisää tietokantaan alkuperäiset luokittelutiedot:

   python populate_db.py

7. Käynnistä sovellus:

   python app.py

8. Avaa sovellus selaimessa:

   http://127.0.0.1:5001

## Sovelluksen testaaminen

Sovelluksen testaamiseen kannattaa luoda kaksi käyttäjätiliä.

1. Rekisteröidy kahdella eri käyttäjätunnuksella.
2. Kirjaudu sisään ja lisää molemmilla käyttäjillä kirjoja myyntiin.
3. Selaa myynnissä olevia kirjoja ja testaa hakutoimintoa.
4. Testaa omien kirjojen muokkaamista ja poistamista.
5. Kirjaudu toisella käyttäjällä ja tee ostotarjous tai vaihtotarjous toisen käyttäjän kirjasta.
6. Kirjaudu kirjan myyjänä ja tarkastele saapuneita tarjouksia.
7. Hyväksy tai hylkää tarjous.
8. Tarkista, että tarjouksen tila päivittyy oikein.
9. Testaa hyväksyttyä vaihtotarjousta ja tarkista, että molempien kirjojen omistajat vaihtuvat.

