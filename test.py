import os
import Env
import time
import asyncio
import traceback
from pprint import pprint
from Crawler import crawler
from Service import reader, parser, writer
from playwright.sync_api import sync_playwright
from playwright._impl._network import Request as p_request

def inspectReq(req:p_request, request_payload_list:list):
    if req.url == Env.MOE_ROC_SEARCH_URL and req.method == "POST":
        request_payload_list.append(req.post_data_json)

with sync_playwright() as p:
    request_payload_list = list()
    browser = p.chromium.launch(headless=False) 
    context = browser.new_context()
    page = context.new_page() 
    page.on("request", lambda request: inspectReq(request, request_payload_list))
    page.goto("https://wwwc.moex.gov.tw/main/Exam/wfrmExamList.aspx?menu_id=157") # 前往google
    time.sleep(3)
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
    browser.close() #關閉瀏覽器
