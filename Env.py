import json

MOE_ROC_SEARCH_URL = "https://wwwc.moex.gov.tw/main/Exam/wfrmExamList.aspx?menu_id=157"
config_file = "./Config/config.json"
with open(config_file, encoding='utf_8') as f:
    config_data = json.load(f)
    f.close()

input_file = config_data["input_file"]
temp_file = config_data["temp_file"]
output_file = config_data["output_file"]
need_headless = False

request_timeout = 20
partition_per_number = config_data["partition_per_number"]

#打包指令: Pyinstaller -F async_task.py -i exe.ico -n "榜單查詢系統" --collect-datas=fake_useragent --distpath "Export"
