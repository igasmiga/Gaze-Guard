<div align="center">

# 👀 GazeGuard

**Ucz się przed kamerą. Odwróć wzrok na zbyt długo, a Twoja przyszła kariera zacznie się głośno walić.**

![Python](https://img.shields.io/badge/Python-3.11+-1b7446?logo=python&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face%20Landmarker-4b9be0)
![Offline](https://img.shields.io/badge/obraz%20z%20kamery-tylko%20lokalnie-d91f2b)

![Demo: skupienie, trzy poziomy alarmu i raport](docs/demo.gif)

[🎬 Zobacz film w lepszej jakości](docs/demo.mp4)

</div>

## Co to robi?

GazeGuard śledzi przez kamerę, gdzie patrzysz. Ekran i papierowe notatki liczą się jako nauka.
Telefon, ściana i puste krzesło już nie. Im dłużej nie patrzysz, tym gorzej dla Twojego CV:

| Poziom 1: ostrzeżenie | Poziom 2: CV się kurczy | Poziom 3: bezrobocie |
|:---:|:---:|:---:|
| ![Poziom 1](docs/level1.png) | ![Poziom 2](docs/level2.png) | ![Poziom 3](docs/level3.png) |
| Żółte tło i pierwsze memy | Szarość, kariera zamrożona | Syrena, pasek „BREAKING” i gołąb z Twoją posadą |

Wystarczy wrócić wzrokiem do nauki, a alarm ucichnie.

## Funkcje

- 🎯 **Kalibracja do Twojego wzroku**, około 20 sekund, także dla papierowych notatek
- ⏱️ **Trzy tryby cierpliwości**: Normal (5, 15, 30 s), Strict (3, 8, 15 s) i Demo (2, 5, 9 s)
- 📈 **Kariera**, która rośnie razem z czasem skupienia: od kandydata do noblisty
- 🖼️ **Własne memy** wczytywane z dysku
- 📊 **Raport** z osią czasu, listą alarmów i zapisem do CSV
- 🧪 **Test dokładności**, który sprawdza, jak często program ma rację

## Uruchomienie

Potrzebujesz Pythona 3.11 lub nowszego i kamery. Program był sprawdzany na Windows 11 z Pythonem 3.11.

```bash
cd app
python -m pip install -r requirements.txt
python main.py
```

Jeśli włączy się zła kamera, użyj `python main.py --camera 1`.

## Jak używać

| 1. Ustawienia | 2. Kalibracja |
|:---:|:---:|
| ![Ekran startowy](docs/start.png) | ![Kalibracja](docs/calibration.png) |
| Wpisz imię, wybierz tryb i głośność | Patrz na kropkę i wykonuj polecenia (Esc przerywa) |
| **3. Nauka** | **4. Raport** |
| ![Sesja](docs/focus.png) | ![Raport](docs/report.png) |
| Zegar liczy tylko czas skupienia | Zobacz, kiedy i na jak długo uciekał Ci wzrok |

## Jak to działa

1. **MediaPipe Face Landmarker** znajduje na twarzy 478 punktów, w tym tęczówki.
2. Z ułożenia głowy i tęczówek program liczy **kierunek wzroku w stopniach**.
3. Kalibracja wyznacza **strefę ekranu i strefę notatek**. Wszystko poza nimi to „away”.
4. Zmiana musi trwać co najmniej **0,6 s**, więc mrugnięcie nie włącza alarmu.

<details>
<summary><b>Pliki projektu</b></summary>

| Plik | Co robi |
|---|---|
| `app/main.py` | start programu |
| `app/app.py` | okno, kalibracja, sesja, raport, test dokładności |
| `app/gaze.py` | przelicza punkty twarzy na kierunek wzroku |
| `app/attention.py` | liczy czas skupienia i poziomy alarmu |
| `app/camera.py` | kamera i rozpoznawanie twarzy |
| `app/sound.py` | sygnały i syrena |
| `app/memes.py` | rysunki i teksty memów |
| `app/tests.py` | testy, uruchamiane w folderze `app` przez `python tests.py` |
| `app/face_landmarker.task` | model MediaPipe; gdy go brakuje, program pobierze go sam |

</details>

## Prywatność

Obraz z kamery jest przetwarzany tylko na Twoim komputerze. Program go nie nagrywa i nigdzie nie wysyła.
