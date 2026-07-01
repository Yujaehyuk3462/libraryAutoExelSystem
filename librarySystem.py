from PySide6.QtWidgets import QApplication, QWidget, QMessageBox
from librarySystem_ui import Ui_Form
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException
import pandas as pd
import time
import re
import threading
import os
import sys

BASE_DIR = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
driver_path = os.path.join(BASE_DIR, 'chromedriver.exe')

stop_flag = False

# 로그인 정보
id = "아이디"
password = "비밀번호"

class MainClass(QWidget, Ui_Form):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        self.pushButton.clicked.connect(self.start)
        self.pushButton_2.clicked.connect(self.stop)
        self.pushButton_3.clicked.connect(self.check)

    def check(self):
        self.excel_path = os.path.abspath(self.textEdit.toPlainText().strip())
        # 파일 경로 유효성 검사
        if not os.path.isfile(self.excel_path):
            QMessageBox.critical(self, "오류", "입력한 경로에 파일이 존재하지 않습니다.")
            return

        # 엑셀 확장자 확인
        if not self.excel_path.lower().endswith(('.xlsx', '.xls')):
            QMessageBox.warning(self, "경고", "엑셀 파일(.xlsx 또는 .xls)을 선택하세요.")
            return

        # 유효한 경우 다음 작업 진행
        print("파일 확인 완료:", self.excel_path)

    def stop(self):
        global stop_flag
        stop_flag = True
        

    def start(self):
        global stop_flag
        stop_flag = False
        # 크롬 드라이버 실행
        self.driver = webdriver.Chrome()

        self.excel_path = os.path.abspath(self.textEdit.toPlainText().strip())
        #'C:/Users/user/Desktop/libraryAutoExelSystem/testExel.xlsx'

        df = pd.read_excel(self.excel_path, dtype={'ISBN':str})
        total = len(df)
        self.progressBar.setValue(0) #초기화
        reg_numbers = []  # 등록번호 저장 리스트




        # 도서관 시스템 로그인

        self.driver.get('http://lib.shinhan.ac.kr:8085/liberty.shc/zmng/zmng_login_write.mir')
        self.driver.find_element(By.ID, "dropdownMenu1").click()
        self.driver.find_element(By.ID, "zmng_mloc_code_SHC").click()
        self.driver.find_element(By.ID, "zmng_login_id").send_keys(id)
        self.driver.find_element(By.ID, "zmng_login_password").send_keys(password)
        self.driver.find_element(By.ID, "zmng_login_password").send_keys(Keys.RETURN)
        time.sleep(1)
        self.driver.find_element(By.CSS_SELECTOR, ".fa.fa-book").click()
        time.sleep(3)

        # 텍스트 정리 함수 (괄호, 쉼표 등 제거 후 소문자로 변환)
        def clean_text(text):
            if not isinstance(text, str):
                return ""
            text = re.sub(r'[()\[\]{}\\/,:]', '', text)
            return re.sub(r'\s+', '', text).lower()

        def extract_base_title(title):
            cleaned = re.sub(r'\s*[\(\[\{][^)\]\}]*[\)\]\}]\s*', ' ', title)
            return cleaned.strip()

        # 각 도서에 대해 검색 및 등록번호 추출
        for idx, row in df.iterrows():
            # stop감시 부분
            if stop_flag:
                print("프로그램 종료")
                break
            
            title = row['서명'].strip()
            author = row['저자'].strip()
            material = row['자료유형'].strip()
            location = row['소장처'].strip()
            isbn = str(row['ISBN']).strip() if 'ISBN' in row else ''

            # 동두천캠퍼스 소장 도서는 검색 제외
            if location == "동두천캠퍼스":
                print(f"[{title}] 동두천캠퍼스 도서 - 검색 생략")
                reg_numbers.append("동두천캠퍼스제외")
                continue

            # 책 제목으로 검색
            search_box = self.driver.find_element(By.ID, "search_keyword")
            search_box.clear()
            search_box.send_keys(title)
            search_box.send_keys(Keys.RETURN)
            time.sleep(13)

            try:
                rows = self.driver.find_elements(By.CSS_SELECTOR, '#catalogue_search_variable_table tbody tr')
                found = False

                for row in rows:
                    try:
                        cols = row.find_elements(By.TAG_NAME, 'td')
                        if len(cols) < 8:
                            continue

                        book_title = cols[4].text.strip().replace('\xa0', ' ')
                        book_author = cols[5].text.strip().replace('\xa0', ' ')
                        book_material = cols[2].text.strip().replace('\xa0', ' ')
                        book_location = cols[7].text.strip().replace('\xa0', ' ')
                        author_first = author.split()[0] if author.strip() else ""

                        # 제목, 자료유형, 저자(첫 단어), 소장처 비교
                        if (
                            (clean_text(extract_base_title(title)) in clean_text(extract_base_title(book_title)) or clean_text(extract_base_title(book_title)) in clean_text(extract_base_title(title))) and
                            (clean_text(material) in clean_text(book_material) or clean_text(book_material) in clean_text(material)) and
                            clean_text(author_first) in clean_text(book_author) and
                            (clean_text(location) in clean_text(book_location) or clean_text(book_location) in clean_text(location) or location == "의정부·동두천캠퍼스 공통")
                        ):
                            print(f"일치 도서 발견: {book_title}")
                            cols[4].find_element(By.TAG_NAME, 'a').click()
                            found = True
                            break
                    except Exception as e:
                        print("행 처리 중 오류:", e)

                # 제목 검색 실패 시 ISBN으로 재검색
                if not found:
                    if not isbn:
                        reg_numbers.append("조건불일치")
                        continue

                    search_box = self.driver.find_element(By.ID, "search_keyword")
                    search_box.clear()
                    search_box.send_keys(isbn)
                    search_box.send_keys(Keys.RETURN)
                    time.sleep(13)

                    rows = self.driver.find_elements(By.CSS_SELECTOR, '#catalogue_search_variable_table tbody tr')
                    for row in rows:
                        cols = row.find_elements(By.TAG_NAME, 'td')
                        if len(cols) < 8:
                            continue

                        book_title = cols[4].text.strip().replace('\xa0', ' ')
                        book_author = cols[5].text.strip().replace('\xa0', ' ')
                        book_material = cols[2].text.strip().replace('\xa0', ' ')
                        book_location = cols[7].text.strip().replace('\xa0', ' ')
                        author_first = author.split()[0] if author.strip() else ""

                        if (
                            (clean_text(extract_base_title(title)) in clean_text(extract_base_title(book_title)) or clean_text(extract_base_title(book_title)) in clean_text(extract_base_title(title))) and
                            (clean_text(material) in clean_text(book_material) or clean_text(book_material) in clean_text(material)) and
                            clean_text(author_first) in clean_text(book_author) and
                            (clean_text(location) in clean_text(book_location) or location == "의정부·동두천캠퍼스 공통")
                        ):
                            print(f"일치 도서 발견 (ISBN): {book_title}")
                            cols[4].find_element(By.TAG_NAME, 'a').click()
                            found = True
                            break

                if not found:
                    print(f"[{title}] 조건에 맞는 책을 찾지 못함")
                    reg_numbers.append("조건불일치")
                    continue

                # 등록번호 수집
                time.sleep(5)
                regnos = []
                for i in range(1, 10):
                    try:
                        reg_input = self.driver.find_element(By.ID, f'regno_{i}')
                        reg_value = reg_input.get_attribute('value')
                        if reg_value:
                            regnos.append(reg_value)
                    except NoSuchElementException:
                        break

                if regnos:
                    reg_numbers.append(', '.join(regnos))
                else:
                    reg_numbers.append("등록번호 없음")

                # 상세 정보 창 닫기
                try:
                    self.driver.find_element(By.CSS_SELECTOR, '.fa.fa-times').click()
                except:
                    print("닫기버튼 찾을 수 없음")
                    self.driver.quit()
                    exit()

            except Exception as e:
                print("전체 예외 발생:", e)
                reg_numbers.append("검색실패")
        
            progress = int(((idx + 1) / total) * 100)
            self.progressBar.setValue(progress)
            QApplication.processEvents()
            time.sleep(0.1)

        self.driver.quit()

        # 결과 저장  
        df = df.head(len(reg_numbers))
        df['등록번호'] = reg_numbers
        df.to_excel(self.excel_path, index=False)

        




if __name__ == '__main__':
    app = QApplication(sys.argv)
    main = MainClass()
    main.show()
    sys.exit(app.exec())


