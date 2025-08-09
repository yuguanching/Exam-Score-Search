import time
import Env
import traceback
from Service import writer
from httpx import Client
from sys import platform
from urllib import parse
from typing import Dict, Tuple
from fake_useragent import UserAgent
from seleniumwire import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from httpx import AsyncClient
from playwright.sync_api import sync_playwright
from playwright._impl._network import Request as p_request

def create_headers() -> dict:
    ua = UserAgent(os="macos") if platform != "win32" else UserAgent(os="windows")
    headers = {
        "Accept": "*/*",
        "User-Agent": f"{ua.chrome}",
        "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
        "Origin": "https://wwwc.moex.gov.tw",
        "Host": "wwwc.moex.gov.tw",
        "Referer": Env.MOE_ROC_SEARCH_URL,
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin"
    }
    return headers

def build_chrome_options() -> Options:
    chrome_options = Options()
    chrome_options.add_argument("--incognito")
    chrome_options.add_argument("--window-size=1920,1080")
    # 設定運行時的語系
    chrome_options.add_argument("--lang=zh-tw")
    # options.add_experimental_option('prefs', {'intl.accept_languages': 'en,en_US'})
    # 屏蔽部分警告型log
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.add_experimental_option("excludeSwitches", ['enable-logging', 'enable-automation'])
    # docker原本的分享記憶體在 /dev/shm 是 64MB，會造成chrome crash，所以要改成寫入到 /tmp
    chrome_options.add_argument("--disable-dev-shm-usage")
    # 以最高權限運行
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-setuid-sandbox")
    chrome_options.add_argument("--log-level=3")
    # google document 提到需要加上這個屬性來規避 bug
    chrome_options.add_argument("--disable-gpu")
    if Env.need_headless:
        chrome_options.add_argument("--headless=new")
    return chrome_options



def inspectReq(req:p_request, request_payload_list:list):
    if req.url == Env.MOE_ROC_SEARCH_URL and req.method == "POST":
        request_payload_list.append(req.post_data_json)


def get_raw_data_from_MOE() -> Tuple[str, Dict]:

    with sync_playwright() as p:
        request_payload_list = list()
        browser = p.chromium.launch(headless=Env.need_headless, args=[
            '--no-sandbox',
            '--disable-setuid-sandbox',
        ]) 

        while True:
            try:
                page = browser.new_page() 
                page.on("request", lambda request: inspectReq(request, request_payload_list))
                page.goto(Env.MOE_ROC_SEARCH_URL, timeout=15) # 前往google
                time.sleep(3)
                check_element = page.locator("xpath=//div[@id='divSubject']")
                if check_element is not None:
                    break
                else:
                    raise Exception
            except Exception as e:
                print("頁面載入異常，重新整理後再試一次")
                time.sleep(3)
                continue
        try:
            select_element = page.locator("xpath=//select[@id='ctl00_holderContent_ddlSearchType']")
            select_element.select_option("1")
            time.sleep(3)
            name_block_element = page.locator("//input[@id='ctl00_holderContent_txtName']")   
            name_block_element.fill("策視猿")
            time.sleep(3)
            submit_element = page.locator("xpath=//input[@id='ctl00_holderContent_btnQuery2']")
            submit_element.click()
            time.sleep(7)
        except Exception as e:
            writer.writeLogToFile(traceBack=traceback.format_exc(), isError=True)
            print(f"向考選部取得viewstate資料時意外出錯：{e}")
        page_source = page.content()
        browser.close() #關閉瀏覽器
    return page_source, request_payload_list[-1]

    # url = Env.MOE_ROC_SEARCH_URL
    # raw_input_encoded = ""
    # chrome_options = build_chrome_options()
    # print("開啟模擬頁面")
    # driver = webdriver.Chrome(chrome_options=chrome_options)
    # driver.get(url)
    # time.sleep(5)
    # # 透過selenium-wire 動態載入考選部，並在模擬操作查詢後，擷取發起的POST request，嘗試取得__viewstate等資料
    # try:
    #     print("開始模擬查詢行為")
    #     select_element = Select(driver.find_element(By.XPATH, "//select[@id='ctl00_holderContent_ddlSearchType']"))
    #     select_element.select_by_value("1")
    #     time.sleep(7)
    #     WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.XPATH, "//input[@id='ctl00_holderContent_txtName']")))
    #     name_block_element = driver.find_element(By.XPATH, "//input[@id='ctl00_holderContent_txtName']")
    #     name_block_element.send_keys("策視猿")
    #     time.sleep(5)
    #     submit_element = driver.find_element(By.XPATH, "//input[@id='ctl00_holderContent_btnQuery2']")
    #     submit_element.click()
    #     time.sleep(7)
    #     # 捕捉發起查詢的request流量，以最後一個request資料為主(經觀察，不同的查詢之間，viewstate可能不互通)
    #     for request in driver.requests:
    #         if request.url == Env.MOE_ROC_SEARCH_URL and request.method == "POST":
    #             body = request.body
    #             raw_input_encoded = body.decode("utf-8")
    #     page_source = driver.page_source
    #     return page_source, raw_input_encoded
    # except Exception as e:
    #     writer.writeLogToFile(traceBack=traceback.format_exc(), isError=True)
    #     print(f"向考選部取得viewstate資料時意外出錯：{e}")
    # finally:
    #     if driver is not None:
    #         driver.close()
    #         driver.quit()
    #         driver = None
    #         time.sleep(4)
    #     print("完成特徵值的抓取")


def get_exam_result_from_MOE(client: Client, request_parameters: Dict[str, str]) -> str:
    headers = create_headers()
    data = {
        "ctl00$holderContent$ScriptManager1": "ctl00$holderContent$UpdatePanel1|ctl00$holderContent$btnQuery2",
        "ctl00$txtSearch": "",
        "ctl00$holderContent$ddlSearchType": request_parameters["search_type"],
        "ctl00$holderContent$ddlExamListYear": request_parameters["exam_year"],
        "ctl00$holderContent$wUctlExamListNameSearch$ddlExamCode": request_parameters["exam_code"],
        "ctl00$holderContent$txtAdmissionCode": request_parameters["admission_code"],
        "ctl00$holderContent$txtName": request_parameters["name"],
        "__LASTFOCUS": "",
        "__EVENTTARGET": "",
        "__EVENTARGUMENT": "",
        "__VIEWSTATE": request_parameters["viewstate"],
        "__VIEWSTATEGENERATOR": request_parameters["viewstate_generator"],
        "__EVENTVALIDATION": request_parameters["event_validation"],
        "__SCROLLPOSITIONX": "0",
        "__SCROLLPOSITIONY": "0",
        "__VIEWSTATEENCRYPTED": request_parameters["viewstate_encrypted"],
        "__ASYNCPOST": request_parameters["async_post"],
        "ctl00$holderContent$btnQuery2": request_parameters["btn_query2"]
    }
    encode_data = parse.urlencode(data)
    while True:
        try:
            print(f"考生查詢:{request_parameters['name']}", end=" ")
            resp = client.post(url=Env.MOE_ROC_SEARCH_URL, headers=headers, content=encode_data, timeout=Env.request_timeout)
            if resp is not None:
                print("成功")
                # time.sleep(2)
                break
        except Exception as e:
            print("失敗")
            print(f"向考選部取得查榜資料時意外出錯：{e}, 查詢出錯的考生:{request_parameters['name']}, 準備重試")
            time.sleep(2)
            continue
    return resp.text


async def async_get_exam_result_from_MOE(client: AsyncClient, request_parameters: Dict[str, str]) -> str:
    headers = create_headers()
    data = {
        "ctl00$holderContent$ScriptManager1": "ctl00$holderContent$UpdatePanel1|ctl00$holderContent$btnQuery2",
        "ctl00$txtSearch": "",
        "ctl00$holderContent$ddlSearchType": request_parameters["search_type"],
        "ctl00$holderContent$ddlExamListYear": request_parameters["exam_year"],
        "ctl00$holderContent$wUctlExamListNameSearch$ddlExamCode": request_parameters["exam_code"],
        "ctl00$holderContent$txtAdmissionCode": request_parameters["admission_code"],
        "ctl00$holderContent$txtName": request_parameters["name"],
        "__LASTFOCUS": "",
        "__EVENTTARGET": "",
        "__EVENTARGUMENT": "",
        "__VIEWSTATE": request_parameters["viewstate"],
        "__VIEWSTATEGENERATOR": request_parameters["viewstate_generator"],
        "__EVENTVALIDATION": request_parameters["event_validation"],
        "__SCROLLPOSITIONX": "0",
        "__SCROLLPOSITIONY": "0",
        "__VIEWSTATEENCRYPTED": request_parameters["viewstate_encrypted"],
        "__ASYNCPOST": request_parameters["async_post"],
        "ctl00$holderContent$btnQuery2": request_parameters["btn_query2"]
    }
    encode_data = parse.urlencode(data)
    while True:
        try:
            resp = await client.post(url=Env.MOE_ROC_SEARCH_URL, headers=headers, content=encode_data, timeout=Env.request_timeout)
            if resp is not None:
                print(f"考生查詢:{request_parameters['name']}: 成功")
                # time.sleep(2)
                break
        except Exception as e:
            print(f"考生查詢:{request_parameters['name']}: 失敗")
            print(f"向考選部取得查榜資料時意外出錯：{e}, 查詢出錯的考生:{request_parameters['name']}, 準備重試")
            time.sleep(2)
            continue
    return resp.text