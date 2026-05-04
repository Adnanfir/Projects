# 📄 main_ui.py — PyQt5 GUI to run both scrapers with user input

import sys
import subprocess
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QTextEdit, QMessageBox
)

class TenderScraperApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tender Scraper for Painting - GeM & JK")
        self.setGeometry(100, 100, 600, 400)

        self.layout = QVBoxLayout()

        self.label = QLabel("Enter Keyword (e.g., painting or professional painting):")
        self.layout.addWidget(self.label)

        self.keyword_input = QLineEdit()
        self.keyword_input.setText("painting")
        self.layout.addWidget(self.keyword_input)

        self.run_button = QPushButton("Run GeM & JK Tenders Scrapers")
        self.run_button.clicked.connect(self.run_scrapers)
        self.layout.addWidget(self.run_button)

        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.layout.addWidget(self.output_text)

        self.setLayout(self.layout)

    def run_scrapers(self):
        keyword = self.keyword_input.text().strip()
        if not keyword:
            QMessageBox.warning(self, "Input Required", "Please enter a keyword to search tenders.")
            return

        try:
            self.output_text.append("\nRunning GeM scraper...")
            subprocess.run(["python", "gem_scraper.py", keyword], check=True)
            self.output_text.append("✅ GeM scraper finished.")
        except subprocess.CalledProcessError:
            self.output_text.append("❌ GeM scraper failed.")

        try:
            self.output_text.append("\nRunning JK Tenders scraper...")
            subprocess.run(["python", "jk_scraper.py", keyword], check=True)
            self.output_text.append("✅ JK scraper finished.")
        except subprocess.CalledProcessError:
            self.output_text.append("❌ JK scraper failed.")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = TenderScraperApp()
    window.show()
    sys.exit(app.exec_())
