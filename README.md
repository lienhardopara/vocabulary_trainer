# Vocabulary Trainer

This is my first Python project. 
The application is a simple vocabulary trainer that allows users to manage languages and vocabulary entries and practise translations.

## Features

- Add and remove languages
- Add and remove vocabulary entries
- Practise translations in both directions (German to foreign language and vice versa)
- Random selection of vocabulary during practice
- Optional mode with a maximum of three attempts per word
- Display the correct answer
- Skip individual vocabulary items
- Automatic creation and storage of the database

## Technologies

- Python
- PyQt5
- SQLite
- Qt Designer
- PyInstaller

## Project Structure

- `main.py` – Main application and program logic
- `vocabtrainer.ui` – User interface created with Qt Designer
- `Vokabeltrainer.spec` – PyInstaller configuration
- `requirements.txt` – Required Python packages

The SQLite database is created automatically when the application is started for the first time.

The application is functional and has been packaged as a Windows executable using PyInstaller. I have also tested the executable on another computer.

This is a small personal learning project. It is still a work in progress, and I plan to improve and extend it as I gain more experience with Python.
