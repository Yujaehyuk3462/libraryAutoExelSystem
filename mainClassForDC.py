from PySide6.QtWidgets import QApplication, QWidget, QMessageBox
from librarySystem_ui import Ui_Form
import os
from workerThreadClassForDC import WorkerThreadDC  # 위에 정의한 WorkerThread 클래스가 저장된 파일

class MainClass(QWidget, Ui_Form):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        self.worker = None

        self.pushButton.clicked.connect(self.start)
        self.pushButton_2.clicked.connect(self.stop)
        self.pushButton_3.clicked.connect(self.check)

    def check(self):
        path = self.textEdit.toPlainText().strip()
        self.excel_path = os.path.abspath(path)
        if not os.path.isfile(self.excel_path):
            QMessageBox.critical(self, "오류", "파일이 존재하지 않습니다.")
            return False
        if not self.excel_path.lower().endswith(('.xlsx', '.xls')):
            QMessageBox.warning(self, "경고", "엑셀 파일이 아닙니다.")
            return False
        QMessageBox.information(self, "파일 확인", f"파일 확인 완료: {self.excel_path}")
        return True

    def stop(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
            self.worker = None
            self.pushButton.setEnabled(True)

    def start(self):
        if self.worker is not None:
            print("self.worker.isRunning():", self.worker.isRunning())
            if self.worker.isRunning():
                QMessageBox.warning(self, "경고", "작업이 이미 실행중입니다.")
                return
            else:
                self.worker = None

        
        self.pushButton.setEnabled(False)  # 시작 버튼 비활성화
        self.worker = WorkerThreadDC(self.excel_path)
        self.worker.progress_updated.connect(self.progressBar.setValue)
        self.worker.message.connect(lambda msg: print("[INFO]", msg))
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def on_finished(self):
        QMessageBox.information(self, "완료", "작업이 완료되었습니다.")
        self.pushButton.setEnabled(True)
        self.worker = None

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
        event.accept()


if __name__ == '__main__':
    import sys
    app = QApplication(sys.argv)
    window = MainClass()
    window.show()
    sys.exit(app.exec())