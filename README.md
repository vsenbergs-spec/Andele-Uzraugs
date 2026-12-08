# AndeleMandele uzraugs 🔔

Ik pēc ~15 minūtēm pārbauda jaunākos AndeleMandele sludinājumus un atsūta Telegram ziņu ar bildi, cenu un saiti, ja parādās kaut kas no tava saraksta zem norādītās cenas.

Darbojas bez maksas uz **GitHub Actions**, tāpēc tavam datoram nav jābūt ieslēgtam.

Iestatīšana aizņem apmēram 20 minūtes. Programmēt nevajag, viss notiek pārlūkā un Telegram.

---

## 1. Izveido Telegram botu (5 min)

1. Telegram meklētājā atrodi **@BotFather** (ar zilo ķeksīti) un nospied **Start**.
2. Uzraksti `/newbot`.
3. Ievadi botam vārdu (piem. `Mans Andeles uzraugs`) un lietotājvārdu, kam jābeidzas ar `bot` (piem. `janis_andele_bot`).
4. BotFather atsūtīs **token**, kas izskatās apmēram šādi: `7123456789:AAH...xyz`. **Nokopē to un nevienam nerādi.**
5. Atver savu jauno botu (saite BotFather ziņā), nospied **Start** un uzraksti tam jebko, piem. `sveiks`.
6. Pārlūkā atver šo adresi, ielīmējot savu token vietā `TAVS_TOKEN`:
   `https://api.telegram.org/botTAVS_TOKEN/getUpdates`
7. Lapā atrodi `"chat":{"id":` un pieraksti skaitli aiz tā (piem. `123456789`). Tas ir tavs **chat ID**.
   *Ja lapā ir tikai `"result":[]`, uzraksti botam vēlreiz un pārlādē lapu.*

## 2. Izveido GitHub repozitoriju (10 min)

1. Reģistrējies vai pieslēdzies [github.com](https://github.com).
2. Augšā labajā stūrī spied **+ → New repository**.
3. Nosaukums: `andele-uzraugs`. Izvēlies **Public** (skaidrojums zemāk), atzīmē **Add a README file** un spied **Create repository**.
4. Repozitorijā spied **Add file → Upload files** un ievelc šos 4 failus no lejupielādētās mapes:
   - `uzraugs.py`
   - `iestatijumi.yaml`
   - `requirements.txt`
   - `README.md` (aizstās tukšo)

   Spied **Commit changes**.
5. Grafika failu pievieno atsevišķi, jo mape `.github` datorā bieži ir paslēpta:
   - Spied **Add file → Create new file**.
   - Faila nosaukuma laukā ieraksti precīzi: `.github/workflows/uzraugs.yml` (slīpsvītras pašas izveidos mapes).
   - Atver lejupielādēto failu `uzraugs.yml` ar Notepad vai TextEdit, nokopē visu saturu un ielīmē.
   - Spied **Commit changes**.

> **Public vai Private?** Publiskā repozitorijā GitHub Actions ir neierobežoti bez maksas. Citi var redzēt tavu meklējumu sarakstu, bet ne Telegram token, jo tas glabājas noslēpumos (3. solis). Privātā repozitorijā ir 2000 bezmaksas minūtes mēnesī. Tās nepietiek pārbaudei ik pēc 15 min, tāpēc failā `uzraugs.yml` nomaini `*/15` uz `*/30`.

## 3. Ievadi noslēpumus (2 min)

Repozitorijā atver **Settings → Secrets and variables → Actions → New repository secret** un izveido divus noslēpumus:

| Name | Secret |
|---|---|
| `TELEGRAM_TOKEN` | token no BotFather |
| `TELEGRAM_CHAT_ID` | skaitlis no 1. soļa 7. punkta |

## 4. Palaid (1 min)

1. Atver cilni **Actions**. Ja GitHub prasa, apstiprini, ka gribi ieslēgt workflows.
2. Kreisajā pusē izvēlies **AndeleMandele uzraugs → Run workflow → Run workflow**.
3. Pēc ~2 minūtēm Telegram saņemsi ziņu **„✅ AndeleMandele uzraugs ieslēgts!”** ar šobrīd atbilstošajiem sludinājumiem. Pēc tam tas darbosies pats, un ziņas nāks tikai par **jauniem** sludinājumiem.

**Ja kaut kas neizdodas:** cilnē Actions būs sarkans ❌. Uzklikšķini uz tā un nokopē kļūdas tekstu. Biežākās problēmas:
- *„Permission denied” / „403” pie saglabāšanas:* **Settings → Actions → General → Workflow permissions** izvēlies **Read and write permissions** un saglabā.
- *Nav Telegram ziņas, bet ir zaļš ✅:* pārbaudi abus noslēpumus, it īpaši to, vai chat ID ir tikai cipari, bez pēdiņām.

---

## Kā mainīt, ko meklēt

GitHub atver failu `iestatijumi.yaml`, spied zīmuļa ikonu ✏️, izlabo un spied **Commit changes**. Izmaiņas sāks darboties nākamajā pārbaudē.

- **`max_cena`** ir augstākā cena eiro.
- **`vardi`** ir tas, ko meklēt. Sludinājuma nosaukumā vai zīmolā jābūt vismaz vienam no šiem vārdiem.
- **`obligati`** ir vārdu gabali, no kuriem vismaz vienam jābūt nosaukumā (piem. `jak` atrod „virsjaka”). Šis lauks nav obligāts.
- **`izslegt`** satur vārdus, kuru dēļ sludinājumu ignorē (spēles, kontrolieri, noma utt.).
- Garumzīmes nav svarīgas.
- Atkāpes (atstarpes rindas sākumā) ir svarīgas, tāpēc kopē esošo bloku un labo to.

**Padoms:** ja nāk par daudz nevajadzīgu ziņu, pievieno vārdus pie `izslegt`. Ja kaut kas pazūd, piemēram, „PS4 ar 2 kontrolieriem” tiek ignorēts vārda „kontrol” dēļ, izņem to no saraksta.

## Labi zināt

- **Ātrums:** GitHub grafiks nav precīzs, reizēm pārbaude notiek ar 5–15 min kavēšanos. Ja gribi ātrāk, skriptu var darbināt uz sava datora vai Raspberry Pi.
- **Pieklājība pret vietni:** starp pieprasījumiem ir 3 sekunžu pauze, un tiek lasītas tikai publiskās meklēšanas lapas, ko AndeleMandele `robots.txt` atļauj. Biežāk par 15 min neiestati.
- **Ja AndeleMandele pamainīs lapu,** skripts var pārstāt atrast sludinājumus. Tad Actions būs sarkans ❌ un GitHub tev atsūtīs e-pastu.
- **60 dienu noteikums:** GitHub var apturēt grafiku publiskā repozitorijā, ja tajā ilgi nav aktivitātes. Ja saņem tādu e-pastu, atver Actions un spied **Enable workflow**.
- **Pārbaude uz sava datora** (ja kādreiz gribi): `pip install -r requirements.txt`, tad `python uzraugs.py --izmeginat`. Tas tikai izdrukā atbilstošos sludinājumus un neko nesūta.
