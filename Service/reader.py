import os
import Env
import json
import pandas as pd

def read_student_data_from_excel() -> list:
    input_file = Env.input_file
    input_df = pd.read_excel(
        input_file,
        sheet_name="考生資料表",
        usecols="A:E",
        converters={"姓名": str, "身分證號": str, "電話":str, "學員編號":str},
    )
    input_df.fillna('', inplace=True)
    record_list = input_df.to_dict("records")
    for record in record_list:
        record["查榜結果"] = dict()
    return record_list


def read_json(target_file) -> list:
    has_file = os.path.isfile(target_file)
    if has_file is True:
        with open(target_file, encoding='utf_8') as f:
            json_array_data = json.load(f)
            f.close()
    return json_array_data