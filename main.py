import os
import sqlite3
import sys

from PyQt5.QtCore import QTimer,Qt
from PyQt5.QtWidgets import (
    QApplication,
    QHeaderView,
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
)
from PyQt5.uic import loadUi


class Ui_MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        if getattr(sys, "frozen", False):
            self.app_dir = os.path.dirname(sys.executable)
        else:
            self.app_dir = os.path.dirname(os.path.abspath(__file__))

        self.db_path = os.path.join(self.app_dir, "vocabulary.db")
        ui_path = os.path.join(self.app_dir, "vocabtrainer.ui")

        loadUi(ui_path, self)

        self.current_vocab = None
        self.selected_language_id = None
        self.training_direction = None
        self.correct_answers = 0
        self.wrong_attempts = 0
        self.three_tries_enabled = False
        self.max_wrong_attempts = None

        self.create_database()
        self.load_languages()
        self.button_setup()
        self.load_language_table()

    def button_setup(self):
        self.startbutton.clicked.connect(self.go_to_home)
        self.backtostartbutton.clicked.connect(self.go_to_home)
        self.backtomenubutton.clicked.connect(self.go_to_home)
        self.backtomenubutton_2.clicked.connect(self.go_to_home)

        self.backbutton.clicked.connect(lambda: self.go_to_page(5))
        self.backbutton_2.clicked.connect(lambda: self.go_to_page(5))
        self.backbutton_4.clicked.connect(lambda: self.go_to_page(5))
        self.backbutton_3.clicked.connect(lambda: self.go_to_page(2))

        self.addorremovevocab.clicked.connect(lambda: self.go_to_page(2))
        self.addorremovelanguage.clicked.connect(lambda: self.go_to_page(3))

        self.confirmbutton_2.clicked.connect(self.confirm_language)
        self.confirmlanguageaddbutton.clicked.connect(self.add_language)
        self.deletebutton.clicked.connect(self.remove_language)

        self.submitbutton.clicked.connect(self.confirm_vocab_language)
        self.confirmbutton.clicked.connect(self.add_vocabulary)
        self.deletebutton_2.clicked.connect(self.remove_vocabulary)

        self.german_otherlang_button.clicked.connect(
            lambda: self.start_training("german_to_foreign")
        )
        self.otherlang_german_button.clicked.connect(
            lambda: self.start_training("foreign_to_german")
        )
        self.confirmbutton_3.clicked.connect(self.check_translation)

        self.solution_button.clicked.connect(self.show_solution)
        self.go_next_button.clicked.connect(self.skip_vocab)

    def go_to_home(self):
        self.go_to_page(5)

    def go_to_page(self, index):
        self.stackedWidget.setCurrentIndex(index)

    def create_database(self):
        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS languages (
                    language_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    language_name TEXT UNIQUE NOT NULL
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS vocabulary (
                    vocab_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    language_id INTEGER NOT NULL,
                    german_word TEXT NOT NULL,
                    foreign_word TEXT NOT NULL,
                    FOREIGN KEY (language_id)
                        REFERENCES languages(language_id)
                )
            """)

            initial_languages = ["Griechisch", "Französisch", "Englisch"]

            for language in initial_languages:
                cursor.execute("""
                    INSERT OR IGNORE INTO languages (language_name)
                    VALUES (?)
                """, (language,))

            initial_vocabulary = {
                "Griechisch": [
                    ("Haus", "Σπίτι"),
                    ("Baum", "Δέντρο"),
                    ("Hund", "Σκύλος"),
                ],
                "Französisch": [
                    ("Haus", "maison"),
                    ("Baum", "arbre"),
                    ("Hund", "chien"),
                ],
                "Englisch": [
                    ("Haus", "house"),
                    ("Baum", "tree"),
                    ("Hund", "dog"),
                ],
            }

            for language, words in initial_vocabulary.items():
                cursor.execute("""
                    SELECT language_id
                    FROM languages
                    WHERE language_name = ?
                """, (language,))

                result = cursor.fetchone()
                if result is None:
                    continue

                language_id = result[0]

                for german_word, foreign_word in words:
                    cursor.execute("""
                        SELECT 1
                        FROM vocabulary
                        WHERE language_id = ?
                          AND german_word = ?
                          AND foreign_word = ?
                    """, (language_id, german_word, foreign_word))

                    if cursor.fetchone() is None:
                        cursor.execute("""
                            INSERT INTO vocabulary (
                                language_id,
                                german_word,
                                foreign_word
                            )
                            VALUES (?, ?, ?)
                        """, (language_id, german_word, foreign_word))

            connection.commit()
        finally:
            connection.close()

    def load_languages(self):
        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT language_id, language_name
                FROM languages
                ORDER BY language_name
            """)
            languages = cursor.fetchall()
        finally:
            connection.close()

        self.languageselection.clear()
        self.languageselectionbox.clear()

        for language_id, language_name in languages:
            self.languageselection.addItem(language_name, language_id)
            self.languageselectionbox.addItem(language_name, language_id)

    def confirm_language(self):
        self.selected_language_id = self.languageselection.currentData()

        if self.selected_language_id is None:
            QMessageBox.warning(
                self,
                "Keine Sprache ausgewählt",
                "Bitte wähle zuerst eine Sprache aus!",
            )
            return

        self.selected_language = self.languageselection.currentText()
        self.go_to_page(6)

    def add_language(self):
        language_to_add = self.languageuserinput.text().strip()

        if not language_to_add:
            self.languageuserinput.setPlaceholderText(
                "Bitte eine Sprache eingeben!"
            )
            return

        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()
            cursor.execute("""
                INSERT INTO languages (language_name)
                VALUES (?)
            """, (language_to_add,))
            connection.commit()

        except sqlite3.IntegrityError:
            QMessageBox.warning(
                self,
                "Sprache bereits vorhanden",
                "Diese Sprache existiert bereits!",
            )
            return

        except sqlite3.Error as error:
            QMessageBox.critical(
                self,
                "Datenbankfehler",
                f"Die Sprache konnte nicht gespeichert werden:\n{error}",
            )
            return

        finally:
            connection.close()

        self.languageuserinput.clear()
        self.load_languages()
        self.load_language_table()

        message = QMessageBox(self)
        message.setIcon(QMessageBox.NoIcon)
        message.setWindowTitle("Erfolgreich")
        message.setText(
            f"Die Sprache '{language_to_add}' wurde erfolgreich hinzugefügt!"
        )
        message.setStandardButtons(QMessageBox.Ok)
        message.exec_()

    def load_language_table(self):
        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT language_id, language_name
                FROM languages
                ORDER BY language_name
            """)
            languages = cursor.fetchall()
        finally:
            connection.close()

        self.languagetable.setColumnCount(2)
        self.languagetable.setHorizontalHeaderLabels(["ID", "Sprache"])
        self.languagetable.setRowCount(len(languages))

        for row, (language_id, language_name) in enumerate(languages):
            self.languagetable.setItem(
                row, 0, QTableWidgetItem(str(language_id))
            )
            self.languagetable.setItem(
                row, 1, QTableWidgetItem(language_name)
            )

        self.languagetable.setColumnHidden(0, True)
        self.languagetable.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.Stretch
        )

    def remove_language(self):
        selected_row = self.languagetable.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self,
                "Keine Auswahl",
                "Bitte wähle zuerst eine Sprache aus.",
            )
            return

        language_id = int(self.languagetable.item(selected_row, 0).text())
        language_name = self.languagetable.item(selected_row, 1).text()

        answer = QMessageBox.question(
            self,
            "Sprache entfernen",
            f"Möchtest du '{language_name}' wirklich löschen?\n"
            "Dabei werden auch alle zugehörigen Vokabeln gelöscht.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM vocabulary WHERE language_id = ?",
                (language_id,),
            )
            cursor.execute(
                "DELETE FROM languages WHERE language_id = ?",
                (language_id,),
            )
            connection.commit()

        except sqlite3.Error as error:
            connection.rollback()
            QMessageBox.critical(
                self,
                "Datenbankfehler",
                f"Die Sprache konnte nicht gelöscht werden:\n{error}",
            )
            return

        finally:
            connection.close()

        self.load_language_table()
        self.load_languages()

    def confirm_vocab_language(self):
        selected_language_id = self.languageselectionbox.currentData()
        selected_language_name = self.languageselectionbox.currentText()

        if selected_language_id is None:
            QMessageBox.warning(
                self,
                "Keine Sprache ausgewählt",
                "Bitte wähle zuerst eine Sprache aus!",
            )
            return

        self.selected_language_id = selected_language_id
        self.selected_language_name = selected_language_name

        self.load_vocabulary_table()
        self.go_to_page(4)

    def add_vocabulary(self):
        german_word = self.germanuserinput.text().strip()
        foreign_word = self.vocabuserinput.text().strip()

        if not german_word or not foreign_word:
            QMessageBox.warning(
                self,
                "Fehlende Eingabe",
                "Bitte fülle beide Vokabelfelder aus!",
            )
            return

        if self.selected_language_id is None:
            QMessageBox.warning(
                self,
                "Keine Sprache ausgewählt",
                "Bitte wähle zuerst eine Sprache aus!",
            )
            return

        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()
            cursor.execute("""
                INSERT INTO vocabulary (
                    language_id,
                    german_word,
                    foreign_word
                )
                VALUES (?, ?, ?)
            """, (
                self.selected_language_id,
                german_word,
                foreign_word,
            ))
            connection.commit()

            self.germanuserinput.clear()
            self.vocabuserinput.clear()
            self.load_vocabulary_table()

            self.statuslabel.setText(
                "Vokabel wurde erfolgreich hinzugefügt!"
            )
            QTimer.singleShot(3000, self.statuslabel.clear)

        except sqlite3.Error as error:
            self.statuslabel.setText(f"Fehler beim Speichern: {error}")
            QTimer.singleShot(3000, self.statuslabel.clear)

        finally:
            connection.close()

    def remove_vocabulary(self):
        selected_row = self.vocabtable.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self,
                "Keine Auswahl",
                "Bitte wähle zuerst eine Vokabel aus!",
            )
            return

        vocab_id = int(self.vocabtable.item(selected_row, 0).text())
        german_word = self.vocabtable.item(selected_row, 1).text()

        answer = QMessageBox.question(
            self,
            "Vokabel entfernen",
            f"Möchtest du die Vokabel '{german_word}' wirklich löschen?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()
            cursor.execute("""
                DELETE FROM vocabulary
                WHERE vocab_id = ? AND language_id = ?
            """, (vocab_id, self.selected_language_id))
            connection.commit()

        except sqlite3.Error as error:
            connection.rollback()
            QMessageBox.critical(
                self,
                "Datenbankfehler",
                f"Die Vokabel konnte nicht gelöscht werden:\n{error}",
            )
            return

        finally:
            connection.close()

        self.load_vocabulary_table()
        self.statuslabel.setText("Vokabel wurde erfolgreich entfernt!")
        QTimer.singleShot(3000, self.statuslabel.clear)

    def load_vocabulary_table(self):
        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT vocab_id, german_word, foreign_word
                FROM vocabulary
                WHERE language_id = ?
                ORDER BY german_word
            """, (self.selected_language_id,))
            vocabulary = cursor.fetchall()
        finally:
            connection.close()

        self.vocabtable.setColumnCount(3)
        self.vocabtable.setHorizontalHeaderLabels(
            ["ID", "Deutsch", "Zielsprache"]
        )
        self.vocabtable.setRowCount(len(vocabulary))

        for row, (vocab_id, german_word, foreign_word) in enumerate(vocabulary):
            self.vocabtable.setItem(
                row, 0, QTableWidgetItem(str(vocab_id))
            )
            self.vocabtable.setItem(
                row, 1, QTableWidgetItem(german_word)
            )
            self.vocabtable.setItem(
                row, 2, QTableWidgetItem(foreign_word)
            )

        self.vocabtable.setColumnHidden(0, True)

        header = self.vocabtable.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)

    def start_training(self, direction):
        self.training_direction = direction
        self.correct_answers = 0
        self.wrong_attempts = 0
        self.current_vocab = None
        self.three_tries_enabled = self.enablethreetries.isChecked()

        if self.three_tries_enabled:
            self.max_wrong_attempts = 3
            self.remainingtries.setText("Versuche: 3")
            self.remainingtries.show()
        else:
            self.max_wrong_attempts = None
            self.remainingtries.clear()
            self.remainingtries.hide()

        self.translationuserinput.clear()
        self.resultlabel.clear()
        self.vocabdisplay.clear()
        self.translationuserinput.setEnabled(True)
        self.confirmbutton_3.setEnabled(True)

        self.go_to_page(7)
        self.load_next_vocab()

    def load_next_vocab(self):
        if self.selected_language_id is None:
            self.current_vocab = None
            self.resultlabel.setText("Es wurde keine Sprache ausgewählt!")
            self.translationuserinput.setEnabled(False)
            self.confirmbutton_3.setEnabled(False)
            return

        connection = sqlite3.connect(self.db_path)

        try:
            cursor = connection.cursor()

            if self.current_vocab is not None:
                cursor.execute("""
                    SELECT vocab_id, german_word, foreign_word
                    FROM vocabulary
                    WHERE language_id = ?
                    AND vocab_id != ?
                    ORDER BY RANDOM()
                    LIMIT 1
                """, (self.selected_language_id, self.current_vocab["vocab_id"]))
                result = cursor.fetchone()

            else:
                result = None

            if result is None:
                cursor.execute("""
                         SELECT vocab_id, german_word, foreign_word
                         FROM vocabulary
                         WHERE language_id = ?
                         ORDER BY RANDOM()
                         LIMIT 1
                     """, (self.selected_language_id,))

                result = cursor.fetchone()

            if result is None:
                self.current_vocab = None
                self.vocabdisplay.setText("Keine Vokabeln vorhanden!")
                self.translationuserinput.clear()
                self.translationuserinput.setEnabled(False)
                self.confirmbutton_3.setEnabled(False)
                return

            self.current_vocab = {
                "vocab_id": result[0],
                "german_word": result[1],
                "foreign_word": result[2],
            }

            if self.training_direction == "german_to_foreign":
                self.vocabdisplay.setText(self.current_vocab["german_word"])
            else:
                self.vocabdisplay.setText(self.current_vocab["foreign_word"])

            self.translationuserinput.clear()
            self.translationuserinput.setEnabled(True)
            self.confirmbutton_3.setEnabled(True)

        except sqlite3.Error as error:
            self.current_vocab = None
            self.resultlabel.setText(f"Datenbankfehler: {error}")
            self.translationuserinput.setEnabled(False)
            self.confirmbutton_3.setEnabled(False)

        finally:
            connection.close()

    def check_translation(self):
        if self.current_vocab is None:
            return

        user_answer = self.translationuserinput.text().strip()

        if not user_answer:
            self.resultlabel.setText("Bitte gib eine Übersetzung ein!")
            QTimer.singleShot(1000, self.resultlabel.clear)
            return

        if self.training_direction == "german_to_foreign":
            correct_answer = self.current_vocab["foreign_word"]
        else:
            correct_answer = self.current_vocab["german_word"]

        if user_answer.casefold() == correct_answer.casefold():
            self.correct_answers += 1
            self.resultlabel.setText("Richtig! Sehr gut!")
            QTimer.singleShot(1000, self.resultlabel.clear)
            self.translationuserinput.clear()
            self.load_next_vocab()
            return

        self.resultlabel.setText("Leider falsch! Versuch es erneut.")
        QTimer.singleShot(1000, self.resultlabel.clear)

        if self.three_tries_enabled:
            self.wrong_attempts += 1
            remaining = self.max_wrong_attempts - self.wrong_attempts
            self.remainingtries.setText(f"Versuche: {remaining}")

            if self.wrong_attempts >= self.max_wrong_attempts:
                self.finish_training()

    def finish_training(self):
        self.endpagelabel2.setText(
            f"Du hast {self.correct_answers} Vokabeln richtig übersetzt!"
        )
        self.go_to_page(1)

    def show_solution(self):

        if self.training_direction == "german_to_foreign":
            self.translationuserinput.setText(self.current_vocab["foreign_word"])
        else:
            self.translationuserinput.setText(self.current_vocab["german_word"])


    def skip_vocab(self):
        self.load_next_vocab()


if __name__ == "__main__":

    QApplication.setAttribute(
        Qt.AA_EnableHighDpiScaling, True
    )

    QApplication.setAttribute(
        Qt.AA_UseHighDpiPixmaps, True
    )

    app = QApplication(sys.argv)

    window = Ui_MainWindow()
    window.show()

    sys.exit(app.exec_())
