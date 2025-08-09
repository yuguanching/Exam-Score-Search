import os
import Env
import time
import traceback
import asyncio
from pprint import pprint
from Crawler import crawler
from Service import reader, parser, writer

def task_with_fetch_outer_data():

    print("發起非同步查詢任務")
    start = time.time()

    # 取得輸入資料，並按環境設定將資料分成多個批次
    record_list = reader.read_student_data_from_excel()
    record_batch_list = list(parser.partition(record_list, Env.partition_per_number))

    # 先取得考選部發起api request所需的必要參數
    MOE_manager = crawler.MOEManager()
    MOE_manager.get_MOE_data()

    # 以非同步的形式向考選部發起請求，以每個批次作為請求任務的基本單位
    # 單個批次可以承受多少的請求量，需要被壓力測試
    final_data_list = asyncio.run(MOE_manager.async_search_exam_result_batch(record_batch_list))

    # 完成外部資料的儲存與載入
    writer.save_to_json(final_data_list, Env.temp_file)
    time.sleep(2)
    target_list = reader.read_json(Env.temp_file)
    print("完成外部資料的儲存與載入")

    # 取得以考科為主鍵的dict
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

    print(f"資料外部處理總共花了: {round(end - start, 0)} 秒")


def task_without_fetch_outer_data():
    start = time.time()
    target_list = reader.read_json(Env.temp_file)
    print("完成外部資料的儲存與載入")

    # 取得以考科為主鍵的dict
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
    print(f"資料外部處理總共花了: {round(end - start, 0)} 秒")


if __name__ == "__main__":
    mode = input("請選擇任務模式\n 1: 向考選部查詢結果並匯出\n 2: 直接讀取暫存檔的內容並匯出\n")
    if mode == "1":
        try:
            task_with_fetch_outer_data()
        except:
            writer.writeLogToFile(traceBack=traceback.format_exc(), isError=True)
    elif mode == "2" :
        if os.path.isfile(Env.temp_file):
            try:
                task_without_fetch_outer_data()
            except:
                writer.writeLogToFile(traceBack=traceback.format_exc(), isError=True)
        else:
            print("目前沒有已存在的暫存資料可供輸出，請先向考選部獲取查榜資料")
    else:
        print("輸入錯誤，請選擇正確的模式")
    os.system("pause")