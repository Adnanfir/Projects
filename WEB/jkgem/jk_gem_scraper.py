import sys
import subprocess
import threading
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject


class ScraperWorker(QObject):
    status_update = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, source, keyword):
        super().__init__()
        self.source = source
        self.keyword = keyword

    def run(self):
        try:
            self.status_update.emit(f"🔍 Running {self.source} scraper for keyword: {self.keyword}...")
            if self.source == "GeM":
                subprocess.run(["python", "gem_scraper.py", self.keyword])
            else:
                subprocess.run(["python", "jk_scraper.py", self.keyword])
            self.status_update.emit("✅ Scraping completed!")
        except Exception as e:
            self.status_update.emit(f"❌ Error: {str(e)}")
        finally:
            self.finished.emit()


class TenderScraperApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tender Scraper - Painting (J&K)")
        self.setGeometry(300, 300, 400, 200)

        layout = QVBoxLayout()

        self.label = QLabel("Choose Tender Source:")
        self.label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label)

        self.dropdown = QComboBox()
        self.dropdown.addItems(["GeM", "JK Tenders"])
        layout.addWidget(self.dropdown)

        self.keyword_input = QLineEdit()
        self.keyword_input.setPlaceholderText("Enter keyword (e.g., painting)")
        layout.addWidget(self.keyword_input)

        self.scrape_button = QPushButton("Start Scraping")
        self.scrape_button.clicked.connect(self.start_scraping)
        layout.addWidget(self.scrape_button)

        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        self.setLayout(layout)

    def start_scraping(self):
        source = self.dropdown.currentText()
        keyword = self.keyword_input.text().strip()

        if not keyword:
            QMessageBox.warning(self, "Input Error", "Please enter a keyword to search (e.g., painting)")
            return

        self.scrape_button.setEnabled(False)
        self.status_label.setText("⏳ Starting scraper...")

        # Start scraper in a thread using proper signal-slot
        self.worker = ScraperWorker(source, keyword)
        self.worker_thread = threading.Thread(target=self.worker.run)
        self.worker.status_update.connect(self.status_label.setText)
        self.worker.finished.connect(lambda: self.scrape_button.setEnabled(True))
        self.worker_thread.start()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TenderScraperApp()
    window.show()
    sys.exit(app.exec_())
