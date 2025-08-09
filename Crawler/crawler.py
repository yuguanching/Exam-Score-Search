import httpx
import asyncio
import httpx
from datetime import datetime
from Service import crawler, parser
from httpx import AsyncClient


class MOEManager():
    def __init__(self):
        self._viewstate_data = ""
        self._viewstate_generator = ""
        self._event_validation = ""
        self._exam_code_dict = {}

    def get_MOE_data(self):
        raw_page_data, feature_form_data_dict = crawler.get_raw_data_from_MOE()
        self._exam_code_dict = parser.parse_and_get_exam_code(raw_page_data)
        self._viewstate_data, self._viewstate_generator, self._event_validation = parser.parse_feature(feature_form_data_dict)
        print("完成特徵值解析")

    def search_exam_result(self, name: str, exam_type: str) -> str:
        year_ad = datetime.now().year  # 西元年
        request_parameters = {
            "exam_year": str(year_ad),
            "exam_code": self._exam_code_dict[exam_type],
            "name": name,
            "search_type": "1",
            "viewstate": self._viewstate_data,
            "viewstate_generator": self._viewstate_generator,
            "event_validation": self._event_validation,
            "async_post": "true",
            "btn_query2": "查詢",
            "viewstate_encrypted": "",
            "admission_code": ""
        }
        with httpx.Client() as client:
            result = crawler.get_exam_result_from_MOE(client, request_parameters)
        return result

    async def async_search_exam_result_batch(self, record_batch_list:list) -> list:
        all_searched_data_list = []
        for idx, batch in enumerate(record_batch_list):
            print(f"執行第{idx}個批次")
            task_list = []
            async with httpx.AsyncClient(timeout=10) as client:
                for record in batch:
                    task_list.append(self.unit_search_exam_result(record["姓名"], record["參加的考科"], client))
                results = await asyncio.gather(*task_list)
            for record, result in zip(batch, results):
                result_dict = parser.parse_search_result(result, record["參加的考科"])
                record["查榜結果"] = result_dict

        all_searched_data_list = sum(record_batch_list, [])
        return all_searched_data_list

    async def unit_search_exam_result(self, name: str, exam_type: str, client: AsyncClient):
        year_ad = datetime.now().year  # 西元年
        request_parameters = {
            "exam_year": str(year_ad),
            "exam_code": self._exam_code_dict[exam_type],
            "name": name,
            "search_type": "1",
            "viewstate": self._viewstate_data,
            "viewstate_generator": self._viewstate_generator,
            "event_validation": self._event_validation,
            "async_post": "true",
            "btn_query2": "查詢",
            "viewstate_encrypted": "",
            "admission_code": ""
        }
        result = await crawler.async_get_exam_result_from_MOE(client, request_parameters)
        return result
