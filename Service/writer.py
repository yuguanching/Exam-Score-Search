import json
import pandas as pd
import win32com.client as win32
import os
import traceback
import xlwings as xw
from xlwings import Sheet
from datetime import datetime

def save_to_json(data:list, output_file:str):
    json_obj = json.dumps(data, indent=4, ensure_ascii=False)
    with open(output_file, "w", encoding="utf-8") as outfile:
        outfile.write(json_obj)

def pd_to_excel(des, df: pd.DataFrame, sheetName, mode="w", autoFitIsNeed=True, indexIsNeed=False) -> None:

    file_dir = os.path.dirname(os.path.realpath("__file__"))
    filename = os.path.join(file_dir, des)

    # product csv file
    # filename_csv = filename.replace(".xlsx", "_" + sheetName + ".csv")
    # df.to_csv(filename_csv, index=False, encoding='utf_8_sig')

    if indexIsNeed is True:
        if mode == "w":
            with pd.ExcelWriter(filename, mode=mode, engine="openpyxl") as writer:
                df.to_excel(writer, index_label="id", sheet_name=sheetName)
        else:
            with pd.ExcelWriter(filename, mode=mode, engine="openpyxl", if_sheet_exists="replace") as writer:
                df.to_excel(writer, index_label="id", sheet_name=sheetName)
    else:
        if mode == "w":
            with pd.ExcelWriter(filename, mode=mode, engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name=sheetName)
        else:
            with pd.ExcelWriter(filename, mode=mode, engine="openpyxl", if_sheet_exists="replace") as writer:
                df.to_excel(writer, index=False, sheet_name=sheetName)

    if autoFitIsNeed is True:
        try:
            excel = win32.DispatchEx("Excel.Application")
            wb = excel.Workbooks.Open(filename)
            ws = wb.Worksheets(sheetName)
            ws.Columns.AutoFit()
            wb.Save()
            excel.Application.Quit()
        except:
            print(traceback.format_exc())
            print(f"Some error were founded, failed to formated the excel file : {des}")


def writeLogToFile(traceBack, isError:bool=False) -> None:
    now = datetime.now()
    now_for_filename = now.strftime("%Y-%m-%d")
    now_for_log = now.strftime("%Y-%m-%d, %H:%M:%S")
    if isError:
        filename = f"./log/" + now_for_filename + "-error.log"
    else:
        filename = f"./log/" + now_for_filename + "-access.log"
    sourceFile = open(filename, "a", encoding="utf_8_sig")
    print(f"[{now_for_log}] : {traceBack}", file=sourceFile)
    sourceFile.close()