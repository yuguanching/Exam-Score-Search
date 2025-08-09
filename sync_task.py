import os
import Env
import time
import traceback
from pprint import pprint
from Crawler import crawler
from Service import parser, reader, writer

print("發起同步查詢任務")
start = time.time()
student_list = reader.read_student_data_from_excel()


# 先取得考選部發起api request所需的必要參數
MOE_manager = crawler.MOEManager()
MOE_manager.get_MOE_data()

# 透過輸入與考選部的必要參數，進行request 查詢
for idx, record in enumerate(student_list):
    try:
        result = MOE_manager.search_exam_result(record["姓名"], record["參加的考科"])
        result_dict = parser.parse_search_result(result, record["參加的考科"])
        record["查榜結果"] = result_dict
    except:
        print(traceback.format_exc())

writer.save_to_json(student_list, Env.temp_file)
time.sleep(2)

target_list = reader.read_json(Env.temp_file)
print("完成外部資料的儲存與載入")

# 取得以考科為主建的dict
dict_primary_as_exam_type = parser.turn_data_to_primary_as_exam_type(target_list)

# 針對高普考項目取得對應的dataframe dict
senior_junior_exam_df_dict = parser.data_handle_for_senior_and_junior_exam(dict_primary_as_exam_type)

# 針對非高普考項目取得對應的dataframe dict
other_exam_df_dict = parser.data_handle_for_other_exam(dict_primary_as_exam_type)

# 針對落榜的dataframe dict
failed_on_exam_df_dict = parser.data_handle_for_failed_on_exam(dict_primary_as_exam_type)

result_df_dict = parser.merge_two_dict(
                                    parser.merge_two_dict(senior_junior_exam_df_dict, other_exam_df_dict), 
                                    failed_on_exam_df_dict)

print("完成所有資料的資料結轉")

for sheet_name, exam_df in result_df_dict.items():
    if os.path.exists(Env.output_file):
        writer.pd_to_excel(des=Env.output_file, df=exam_df, mode='a', sheetName=sheet_name)
    else:
        writer.pd_to_excel(des=Env.output_file, df=exam_df, mode='w', sheetName=sheet_name)
    print(f"完成考科: {sheet_name}的資料寫入")
    time.sleep(1)

print("所有的資料落地完成")
end = time.time()

print(f"資料外部處理總共花了: {end - start}")