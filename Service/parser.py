import copy
import pandas as pd
from typing import Tuple
from urllib import parse
from bs4 import BeautifulSoup

# generator 
def partition(lst, size):
    for i in range(0, len(lst), size):
        yield lst[i : i+size]

def parse_feature(raw_data: dict) -> Tuple[str, str, str]:
    # urldecode_data = parse.unquote(raw_data)

    # data_map = {}
    # data_in_list = urldecode_data.split("&")
    # for data in data_in_list:
    #     if data == "":
    #         continue
    #     data_split = data.split("=", 1)
    #     data_map[data_split[0]] = data_split[1]
    return raw_data["__VIEWSTATE"], raw_data["__VIEWSTATEGENERATOR"], raw_data["__EVENTVALIDATION"]


# 舊版以網頁靜態元素取得特徵值
def parse_and_get_viewstate_data(raw_data: str) -> tuple[str, str, str]:
    soup = BeautifulSoup(raw_data, "html.parser")
    viewstate_data_element = soup.find("input", {"name": "__VIEWSTATE"})
    viewstate_generator_element = soup.find("input", {"name": "__VIEWSTATEGENERATOR"})
    event_validation_element = soup.find("input", {"name": "__EVENTVALIDATION"})
    viewstate_data = viewstate_data_element['value']
    viewstate_generator = viewstate_generator_element['value']
    event_validation = event_validation_element['value']

    return viewstate_data, viewstate_generator, event_validation


def parse_and_get_exam_code(raw_data: str) -> dict:
    exam_code_dict = {}
    soup = BeautifulSoup(raw_data, "html.parser")
    exam_code_select_box = soup.find("select", {"id": "ctl00_holderContent_wUctlExamListNameSearch_ddlExamCode"})
    option_list = exam_code_select_box.find_all("option")
    for option in option_list:
        text = option.text
        code = option['value']
        exam_code_dict[text] = code
    print("取得當前年份的考試類別對應表")
    return exam_code_dict

def parse_search_result(search_result:str, exam_type:str) -> dict:
    result_dict = dict()
    soup = BeautifulSoup(search_result, "html.parser")
    target_table = soup.find("table",{"id":"ctl00_holderContent_tblExamList"})
    # 查無資料，表示落榜
    if target_table is None:
        return {}
    else:
        all_tr = target_table.find_all("tr")
        block_group_list = list()
        count = 0
        temp = list()
        # 將查榜結果按4個row為一組的基本單位進行分割
        for tr in all_tr:
            temp.append(tr)
            count+=1
            if count%4==0:
                block_group_list.append(copy.deepcopy(temp))
                temp = list()
        for block in block_group_list:
            temp_dict = dict()
            for tr in block :
                head_title = tr.find("th").text
                content = tr.find("td").text
                temp_dict[head_title] = content
            if temp_dict["考試類科"] not in result_dict:
                number_list = list()
                number_list.append(temp_dict["座號"])
                result_dict[temp_dict["考試類科"]] = {
                    "exists":True,
                    "numbers": number_list
                }
            else:
                result_dict[temp_dict["考試類科"]]["numbers"].append(temp_dict["座號"])

        return result_dict



def merge_two_dict(dict1: dict, dict2: dict) -> dict:
    res = {**dict1, **dict2}
    return res


def data_handle_for_other_exam(target_dict: dict[str, list]) -> dict[str, pd.DataFrame]:
    dataframe_dict = {}
    for exam_type, student_value in target_dict.items():
        combine_df: pd.DataFrame
        combine_list = list()
        if "落榜" == exam_type:
            continue
        elif "普通考試" in exam_type or "高考三級" in exam_type:
            continue
        else:
            temp_df = pd.DataFrame(target_dict[exam_type])
            for idx, row in temp_df.iterrows():
                temp_dict: dict[str, str] = {
                    "身分證號": row["身分證號"],
                    "姓名": row["姓名"],
                    "學員編號": row["學員編號"],
                    "電話": row["電話"],
                    "參加的考科": row["參加的考科"],
                    f"{exam_type}": "v",
                    "座號": row["座號"]
                }
                combine_list.append(copy.deepcopy(temp_dict))
                del temp_dict
            combine_df = pd.DataFrame(combine_list)
            dataframe_dict[exam_type] = copy.deepcopy(combine_df)
            del combine_df
            del combine_list
            del temp_df
    return dataframe_dict


def data_handle_for_failed_on_exam(target_dict: dict[str, list]) -> dict[str, pd.DataFrame]:
    dataframe_dict = {}
    for exam_type, student_value in target_dict.items():
        combine_df: pd.DataFrame
        combine_list = list()
        if "落榜" == exam_type:
            temp_df = pd.DataFrame(target_dict[exam_type])
            for idx, row in temp_df.iterrows():
                temp_dict: dict[str, str] = {
                    "身分證號": row["身分證號"],
                    "姓名": row["姓名"],
                    "學員編號": row["學員編號"],
                    "電話": row["電話"],
                    "參加的考科": row["參加的考科"]
                }
                combine_list.append(copy.deepcopy(temp_dict))
                del temp_dict
            combine_df = pd.DataFrame(combine_list)
            dataframe_dict["落榜"] = copy.deepcopy(combine_df)
            del combine_df
            del combine_list
            del temp_df
            break
        else:
            continue
    return dataframe_dict


def data_handle_for_senior_and_junior_exam(target_dict: dict[str, list]) -> dict[str, pd.DataFrame]:
    new_key_word = "高普考"
    dataframe_dict = {}
    # 三種情況，有a有b、有a沒b、有b沒a
    for exam_type, student_value in target_dict.items():
        if "高考三級" in exam_type:
            common_exam_type = exam_type.replace("高考三級", "")
            combine_df: pd.DataFrame
            combine_list = list()
            # 有a有b
            if f"普通考試{common_exam_type}" in target_dict:
                senior_df = pd.DataFrame(target_dict[f"高考三級{common_exam_type}"])
                junior_df = pd.DataFrame(target_dict[f"普通考試{common_exam_type}"])
                for idx, row in senior_df.iterrows():
                    temp_dict: dict[str, str] = {
                        "身分證號": row["身分證號"],
                        "姓名": row["姓名"],
                        "學員編號": row["學員編號"],
                        "電話": row["電話"],
                        "參加的考科": row["參加的考科"],
                        f"高考{common_exam_type}": "v",
                        f"普考{common_exam_type}": "",
                        "高考座號": row["座號"],
                        "普考座號": ""
                    }
                    if row["身分證號"] in junior_df["身分證號"].values:
                        temp_dict[f"普考{common_exam_type}"] = "v"
                        temp_dict["普考座號"] = junior_df.loc[junior_df["身分證號"] == row["身分證號"], "座號"].values[0]
                    combine_list.append(copy.deepcopy(temp_dict))
                    del temp_dict
                # 在已遍歷高考資料的前提下，找有上普考但沒上高考的
                for idx, row in junior_df.iterrows():
                    if row["身分證號"] not in senior_df["身分證號"].values:
                        temp_dict: dict[str, str] = {
                            "身分證號": row["身分證號"],
                            "姓名": row["姓名"],
                            "學員編號": row["學員編號"],
                            "電話": row["電話"],
                            "參加的考科": row["參加的考科"],
                            f"高考{common_exam_type}": "",
                            f"普考{common_exam_type}": "v",
                            "高考座號": "",
                            "普考座號": row["座號"]
                        }
                        combine_list.append(copy.deepcopy(temp_dict))
                        del temp_dict
            # 有a沒b,也就是沒有找到對應的普考資料
            else:
                senior_df = pd.DataFrame(target_dict[f"高考三級{common_exam_type}"])
                for idx, row in senior_df.iterrows():
                    temp_dict: dict[str, str] = {
                        "身分證號": row["身分證號"],
                        "姓名": row["姓名"],
                        "學員編號": row["學員編號"],
                        "電話": row["電話"],
                        "參加的考科": row["參加的考科"],
                        f"高考{common_exam_type}": "v",
                        f"普考{common_exam_type}": "",
                        "高考座號": row["座號"],
                        "普考座號": ""
                    }
                    combine_list.append(copy.deepcopy(temp_dict))
                    del temp_dict
            combine_df = pd.DataFrame(combine_list)
            dataframe_dict[f"{new_key_word}{common_exam_type}"] = copy.deepcopy(combine_df)
            del combine_df
            del combine_list
            del senior_df
        # 有b沒a，只需檢查在有b的情況下沒有a的情境
        elif "普通考試" in exam_type:
            common_exam_type = exam_type.replace("普通考試", "")
            combine_df: pd.DataFrame
            combine_list = list()
            if f"高考三級{common_exam_type}" not in target_dict:
                junior_df = pd.DataFrame(target_dict[f"普通考試{common_exam_type}"])
                for idx, row in junior_df.iterrows():
                    temp_dict: dict[str, str] = {
                        "身分證號": row["身分證號"],
                        "姓名": row["姓名"],
                        "學員編號": row["學員編號"],
                        "電話": row["電話"],
                        "參加的考科": row["參加的考科"],
                        f"高考{common_exam_type}": "",
                        f"普考{common_exam_type}": "v",
                        "高考座號": "",
                        "普考座號": row["座號"]
                    }
                    combine_list.append(copy.deepcopy(temp_dict))
                    del temp_dict
                combine_df = pd.DataFrame(combine_list)
                dataframe_dict[f"{new_key_word}{common_exam_type}"] = copy.deepcopy(combine_df)
                del combine_df
                del combine_list
                del junior_df
            else:
                continue
    return dataframe_dict


def turn_data_to_primary_as_exam_type(target_list: list) -> dict:
    # 先取得所有考生參加的類科總表
    search_result_by_exam_type = dict()
    for record in target_list:
        for target_key, target_val in record["查榜結果"].items():
            if target_key not in search_result_by_exam_type:
                search_result_by_exam_type[target_key] = list()

    # 添加一個「落榜」的種類
    search_result_by_exam_type["落榜"] = list()

    for record in target_list:
        temp_dict = {
            "姓名": record["姓名"],
            "學員編號": record["學員編號"],
            "參加的考科": record["參加的考科"],
            "身分證號": record["身分證號"],
            "電話": record["電話"]
        }
        if len(record["查榜結果"]) <= 0:
            search_result_by_exam_type["落榜"].append(copy.deepcopy(temp_dict))
        else:
            for target_key, target_val in record["查榜結果"].items():
                temp_dict["座號"] = ",".join(target_val['numbers'])
                search_result_by_exam_type[target_key].append(copy.deepcopy(temp_dict))
    return search_result_by_exam_type