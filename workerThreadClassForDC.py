from PySide6.QtCore import QThread, Signal

class WorkerThreadDC(QThread):
    progress_updated = Signal(int)
    finished = Signal()
    message = Signal(str)

    def __init__(self, excel_path):
        super().__init__()
        self.excel_path = excel_path
        self.stop_flag = False

    def stop(self):
        self.stop_flag = True

    def run(self):
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.common.keys import Keys
        from selenium.common.exceptions import NoSuchElementException
        from selenium.webdriver.chrome.service import Service
        import pandas as pd
        import time, re, os, sys

        BASE_DIR = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
        driver_path = os.path.join(BASE_DIR, 'chromedriver.exe')
        service = Service(driver_path)
        driver = webdriver.Chrome(service=service)

        df = pd.read_excel(self.excel_path, dtype={'ISBN': str})

        if '등록번호' not in df.columns:
            df['등록번호'] = ""

        total = len(df)
        reg_column = df['등록번호'].tolist()

        # 시작 인덱스 설정
        start_index = 0
        for i, reg in enumerate(reg_column):
            if pd.isna(reg) or str(reg).strip() == "":
                start_index = i
                break
        else:
            self.message.emit("모든 항목이 이미 처리되었습니다.")
            self.finished.emit()
            return

        def clean_text(text):
            if not isinstance(text, str):
                return ""
            text = re.sub(r'[()\[\]{}\\/,:\-]', '', text)  # '-' 포함
            return re.sub(r'\s+', '', text).lower()

        def extract_base_title(title):
            if not isinstance(title, str):
                return ""
    
            # 괄호 제거
            title = re.sub(r'\s*[\(\[\{][^)\]\}]*[\)\]\}]\s*', ' ', title)

            # ":" 또는 "-" 로 시작하는 부제목 제거
            title = re.split(r'[:=\-\.]', title, maxsplit=1)[0]

            return title.strip()

        
        def normalize_author(author):
            if not isinstance(author, str):
                return ""
            author = re.sub(r'(지음|저|글|외|편저|역|편)', '', author)
            author = author.replace(" ", "")
            return clean_text(author)

        def is_author_match(author_input, author_candidate):
            norm_input = normalize_author(author_input)
            norm_candidate = normalize_author(author_candidate)

            # 공백 제거 후 부분 포함 여부 확인
            return (norm_input in norm_candidate or norm_candidate in norm_input)

        # 로그인
        driver.get('http://lib.shinhan.ac.kr:8085/liberty.shc/zmng/zmng_login_write.mir')
        driver.find_element(By.ID, "dropdownMenu1").click()
        driver.find_element(By.ID, "zmng_mloc_code_HBLIB").click()
        driver.find_element(By.ID, "zmng_login_id").send_keys("아이디")
        driver.find_element(By.ID, "zmng_login_password").send_keys("비밀번호")
        driver.find_element(By.ID, "zmng_login_password").send_keys(Keys.RETURN)
        time.sleep(2)
        driver.find_element(By.CSS_SELECTOR, ".fa.fa-book").click()
        time.sleep(4)

        try:
            for idx in range(start_index, total):
                if self.stop_flag:
                    self.message.emit("중단됨")
                    break

                row = df.iloc[idx]

                try:
                    title = row['책 제목'].strip()
                    author = row['저자'].strip()
                    material = row['자료유형'].strip()
                    location = row['소장처'].strip()
                    isbn = str(row['ISBN']).strip()

                    if location == "의정부캠퍼스":
                        reg_column[idx] = "의정부캠퍼스제외"
                        continue

                    # 검색
                    search_box = driver.find_element(By.ID, "search_keyword")
                    search_box.clear()
                    search_box.send_keys(title)
                    search_box.send_keys(Keys.RETURN)
                    time.sleep(13)

                    found = False
                    rows = driver.find_elements(By.CSS_SELECTOR, '#catalogue_search_variable_table tbody tr')

                    for r in rows:
                        cols = r.find_elements(By.TAG_NAME, 'td')
                        if len(cols) < 8:
                            continue

                        book_title = cols[4].text.strip()
                        book_author = cols[5].text.strip()
                        book_material = cols[2].text.strip()
                        book_location = cols[7].text.strip()
                        author_first = author.split()[0] if author else ""
                        print(extract_base_title(title))
                        print(extract_base_title(book_title))
                        print(clean_text(author_first))
                        print(normalize_author(book_author))

                        if (
                            (clean_text(extract_base_title(title)) in clean_text(extract_base_title(book_title)) or clean_text(extract_base_title(book_title)) in clean_text(extract_base_title(title)))
                            and (clean_text(material) in clean_text(book_material) or clean_text(book_material) in clean_text(material))
                            and is_author_match(author_first, book_author)
                            and (clean_text(location) in clean_text(book_location) or "의정부·동두천캠퍼스 공통" in book_location)
                        ):
                            cols[4].find_element(By.TAG_NAME, 'a').click()
                            found = True
                            break

                    # ISBN 검색 시도
                    if not found and isbn:
                        search_box = driver.find_element(By.ID, "search_keyword")
                        search_box.clear()
                        search_box.send_keys(isbn)
                        search_box.send_keys(Keys.RETURN)
                        time.sleep(10)

                        rows = driver.find_elements(By.CSS_SELECTOR, '#catalogue_search_variable_table tbody tr')
                        for r in rows:
                            cols = r.find_elements(By.TAG_NAME, 'td')
                            if len(cols) < 8:
                                continue

                            book_title = cols[4].text.strip()
                            book_author = cols[5].text.strip()
                            book_material = cols[2].text.strip()
                            book_location = cols[7].text.strip()
                            author_first = author.split()[0] if author else ""
                            print(extract_base_title(title))
                            print(extract_base_title(book_title))
                            print(clean_text(author_first))
                            print(normalize_author(book_author))

                            if (
                                (clean_text(extract_base_title(title)) in clean_text(extract_base_title(book_title)) or clean_text(extract_base_title(book_title)) in clean_text(extract_base_title(title)))
                                and (clean_text(material) in clean_text(book_material) or clean_text(book_material) in clean_text(material))
                                and is_author_match(author_first, book_author)
                                and (clean_text(location) in clean_text(book_location) or "의정부·동두천캠퍼스 공통" in book_location)
                            ):
                                cols[4].find_element(By.TAG_NAME, 'a').click()
                                found = True
                                break

                    if not found:
                        reg_column[idx] = "조건불일치"
                        continue

                    time.sleep(5)
                    regnos = []
                    for i in range(1, 10):
                        try:
                            val = driver.find_element(By.ID, f'regno_{i}').get_attribute("value")
                            if val:
                                regnos.append(val)
                        except NoSuchElementException:
                            break

                    reg_column[idx] = ', '.join(regnos) if regnos else "등록번호 없음"

                    try:
                        driver.find_element(By.CSS_SELECTOR, '.fa.fa-times').click()
                    except:
                        pass

                except Exception as e:
                    reg_column[idx] = "검색실패"
                    self.message.emit(f"예외 발생: {e}")

                self.progress_updated.emit(int((idx + 1) / total * 100))
                time.sleep(0.1)

        finally:
            driver.quit()
            try:
                df['등록번호'] = reg_column
                df.to_excel(self.excel_path, index=False)
                self.message.emit("엑셀 저장 완료")
            except Exception as e:
                self.message.emit(f"엑셀 저장 오류: {e}")
            self.finished.emit()
